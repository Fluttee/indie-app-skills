"""Drive a running Flutter debug app through its VM service, for repeatable
store captures. Nothing to install in the app, no UI test target.

Start the app with:
  flutter run -d <device> --vmservice-out-file=<dir>/vm.txt
then:
  python3 flutter_vm_drive.py <command> [args]

Commands:
  eval '<dart expr>'          evaluate in the root library, print the result
  tap '<text>' [nth]          tap the nth widget whose text equals <text>
  tapc '<text>' [nth]         same, text contains <text>
  taptip '<label>' [nth]      same for a Tooltip message or Semantics label
  tapkey '<value>'            tap the widget with ValueKey<String>(value)
  xy X Y                      tap logical coordinates
  drag X Y DY                 drag vertically by DY logical px, no fling
  jump PIXELS [nth]           jump the nth scrollable to an offset
  type '<text>'               replace the text of the first text field
  texts                       list visible Text strings
  shot <file.png>             simulator or emulator screenshot

Env: VM_WS_FILE (default ./vm.txt, the file flutter run wrote),
SIM_UDID (default "booted"), ANDROID=1 to use adb for shot. shot covers the
iOS simulator and Android; on desktop use the OS screenshot tool.
Needs: pip install websocket-client
"""
import json
import os
import pathlib
import subprocess
import sys
import time

import websocket

WS_FILE = pathlib.Path(os.environ.get("VM_WS_FILE", "vm.txt"))
UDID = os.environ.get("SIM_UDID", "booted")

def dq(text):
    """A Dart string literal: JSON escapes plus `$`, which Dart interpolates."""
    return json.dumps(text, ensure_ascii=False).replace("$", "\\$")


_ws = None
_id = 0
_iso = None
_root = None


def call(method, **params):
    global _id
    _id += 1
    _ws.send(json.dumps({"jsonrpc": "2.0", "id": _id, "method": method, "params": params}))
    while True:
        msg = json.loads(_ws.recv())
        if msg.get("id") == _id:
            if "error" in msg:
                sys.exit(json.dumps(msg["error"])[:1500])
            return msg["result"]


def connect():
    global _ws, _iso, _root
    url = WS_FILE.read_text().strip()
    # --vmservice-out-file holds the ws:// URL. An http URL copied from the
    # flutter run output also works: the WebSocket lives at <url>/ws.
    if url.startswith("http"):
        url = "ws" + url[4:].rstrip("/") + "/ws"
    _ws = websocket.create_connection(url, timeout=60)
    isolates = call("getVM")["isolates"]
    if not isolates:
        sys.exit("no isolate yet (app restarting?), try again")
    _iso = next((i for i in isolates if i["name"] == "main"), isolates[0])["id"]
    _root = call("getIsolate", isolateId=_iso)["rootLib"]["id"]


def ev(expr):
    r = call("evaluate", isolateId=_iso, targetId=_root, expression=expr, disableBreakpoints=True)
    if r.get("type") == "@Error" or r.get("kind") == "Error":
        sys.exit("ERR " + str(r.get("message"))[:1500])
    # valueAsString is cut at 128 chars; fetch the whole string.
    if r.get("valueAsStringIsTruncated") and r.get("kind") == "String":
        return call("getObject", isolateId=_iso, objectId=r["id"]).get("valueAsString")
    return r.get("valueAsString")


# Centers of hit-testable widgets showing a text, in tree order.
FIND = r"""(() {
  final hits = <String>[];
  void v(Element e) {
    final w = e.widget;
    String? s;
    if (w is Text) s = w.data ?? w.textSpan?.toPlainText();
    if (w is RichText) s = w.text.toPlainText();
    if (w is Tooltip) s = w.message;
    if (w is Semantics) s = w.properties.label;
    if (s != null && %(match)s) {
      final ro = e.renderObject;
      if (ro is RenderBox && ro.attached && ro.hasSize) {
        final c = ro.localToGlobal(ro.size.center(Offset.zero));
        if (c.dy > 0 && c.dy < 5000) hits.add('${c.dx.toStringAsFixed(1)},${c.dy.toStringAsFixed(1)}');
      }
    }
    e.visitChildren(v);
  }
  WidgetsBinding.instance.rootElement!.visitChildren(v);
  return hits.join(';');
})()"""


def find(text, contains=False):
    t = dq(text)
    match = f"s.contains({t})" if contains else f"s == {t}"
    out = ev(FIND % {"match": match}) or ""
    # A Text builds a RichText with the same string at the same spot: keep
    # each position once so nth counts what is on screen.
    hits = []
    for p in out.split(";"):
        if p and (pos := tuple(map(float, p.split(",")))) not in hits:
            hits.append(pos)
    return hits


def tap(x, y):
    # Sent later so the evaluate call returns before the tap handler runs
    # (a handler that awaits would otherwise block the call). Future, not
    # Timer: dart:async may not be imported by main.dart.
    ev(
        "(() { Future.delayed(Duration.zero, () { final b = WidgetsBinding.instance; "
        f"b.handlePointerEvent(PointerDownEvent(pointer: 900, position: Offset({x}, {y}))); "
        f"b.handlePointerEvent(PointerUpEvent(pointer: 900, position: Offset({x}, {y}))); "
        "}); return 'ok'; })()"
    )


def drag(x, y, dy, steps=12):
    ev(f"(() {{ WidgetsBinding.instance.handlePointerEvent(PointerDownEvent(pointer: 901, position: Offset({x}, {y}))); return 'd'; }})()")
    for i in range(1, steps + 1):
        yy = y + dy * i / steps
        ev(f"(() {{ WidgetsBinding.instance.handlePointerEvent(PointerMoveEvent(pointer: 901, position: Offset({x}, {yy}), delta: Offset(0, {dy / steps}))); return 'm'; }})()")
        time.sleep(0.02)
    # Hold still before lifting so the list does not fling.
    time.sleep(0.3)
    ev(f"(() {{ WidgetsBinding.instance.handlePointerEvent(PointerUpEvent(pointer: 901, position: Offset({x}, {y + dy}))); return 'u'; }})()")


def nth_arg(args, i):
    return int(args[i]) if len(args) > i else 0


NEEDS = {"eval": 1, "tap": 1, "tapc": 1, "taptip": 1, "tapkey": 1, "xy": 2,
         "drag": 3, "jump": 1, "type": 1, "texts": 0, "shot": 1}


def main():
    if len(sys.argv) < 2 or sys.argv[1] in ("-h", "--help"):
        sys.exit(__doc__)
    cmd, args = sys.argv[1], sys.argv[2:]
    if cmd not in NEEDS or len(args) < NEEDS[cmd]:
        sys.exit(f"bad command or missing argument: {cmd}\n{__doc__}")
    if cmd == "shot":
        out = pathlib.Path(args[0]).resolve()
        out.parent.mkdir(parents=True, exist_ok=True)
        if os.environ.get("ANDROID") in ("1", "true"):
            out.write_bytes(subprocess.run(["adb", "exec-out", "screencap", "-p"],
                                           check=True, capture_output=True).stdout)
        else:
            subprocess.run(["xcrun", "simctl", "io", UDID, "screenshot", str(out)],
                           check=True, capture_output=True)
        print("saved", out)
        return
    connect()
    if cmd == "eval":
        print(ev(args[0]))
    elif cmd in ("tap", "tapc", "taptip"):
        hits = find(args[0], contains=cmd == "tapc")
        nth = nth_arg(args, 1)
        if len(hits) <= nth:
            sys.exit(f"not found: {args[0]} hits={hits}")
        tap(*hits[nth])
        print("tapped", args[0], hits[nth], "of", len(hits))
    elif cmd == "tapkey":
        expr = (r"""(() { String? hit; void v(Element e) { if (hit == null && e.widget.key == const ValueKey<String>(%s)) { final ro = e.renderObject; if (ro is RenderBox && ro.hasSize) { final c = ro.localToGlobal(ro.size.center(Offset.zero)); hit = '${c.dx},${c.dy}'; } } e.visitChildren(v); } WidgetsBinding.instance.rootElement!.visitChildren(v); return hit ?? ''; })()"""
                % dq(args[0]))
        out = ev(expr)
        if not out:
            sys.exit(f"key not found: {args[0]}")
        tap(*map(float, out.split(",")))
        print("tapped key", args[0], out)
    elif cmd == "xy":
        tap(float(args[0]), float(args[1]))
    elif cmd == "drag":
        drag(float(args[0]), float(args[1]), float(args[2]))
    elif cmd == "jump":
        expr = (r"""(() { final s = <ScrollableState>[]; void v(Element e) { if (e is StatefulElement && e.state is ScrollableState) s.add(e.state as ScrollableState); e.visitChildren(v); } WidgetsBinding.instance.rootElement!.visitChildren(v); if (s.length <= %d) return 'only ${s.length} scrollables'; s[%d].position.jumpTo(%s); return 'ok of ${s.length}'; })()"""
                % (nth_arg(args, 1), nth_arg(args, 1), float(args[0])))
        print(ev(expr))
    elif cmd == "type":
        text = dq(args[0])
        expr = (r"""(() { EditableTextState? s; void v(Element e) { if (s == null && e is StatefulElement && e.state is EditableTextState) s = e.state as EditableTextState; e.visitChildren(v); } WidgetsBinding.instance.rootElement!.visitChildren(v); if (s == null) return 'no text field'; final t = %s; s!.userUpdateTextEditingValue(TextEditingValue(text: t, selection: TextSelection.collapsed(offset: t.length)), SelectionChangedCause.keyboard); return 'ok'; })()"""
                % text)
        print(ev(expr))
    elif cmd == "texts":
        print(ev(r"""(() { final r = <String>[]; void v(Element e) { final w = e.widget; if (w is Text && w.data != null) r.add(w.data!); e.visitChildren(v); } WidgetsBinding.instance.rootElement!.visitChildren(v); return r.take(80).join(' | '); })()"""))


if __name__ == "__main__":
    main()
