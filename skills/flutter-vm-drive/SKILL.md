---
name: flutter-vm-drive
description: Drive a running Flutter debug app on a simulator, emulator or desktop by script through the Dart VM service, with nothing added to the app and no UI test target. Tap by visible text, tooltip or key, drag without a fling, jump a list, type into a field, read the visible texts, evaluate any Dart expression, and take screenshots. Use when the user asks to click through the app, reproduce a flow, check a screen on a device, take captures for store screenshots or docs, or when computer use and tools like AXe or idb are not available.
---

# Drive a Flutter app through the VM service

A debug or profile build started with `flutter run` exposes the Dart VM service. Its `evaluate` call runs any Dart expression inside the app, so pointer events, scroll positions and text fields can be driven from a small script. Nothing is added to the app. The script needs only the `websocket-client` Python package.

Checked with Flutter 3.47 on an iOS 26 simulator, an Android emulator and macOS desktop (2026-10 to 2026-11).

## 1. Start the app with a known VM service address

```bash
flutter run -d <device id> --vmservice-out-file=<work dir>/vm.txt
```

- The file holds the URL of the Dart development service (DDS). Use the URL from this file or the one `flutter run` / `flutter attach` prints. The app's own VM service (found in the device log) refuses expression evaluation with "No compilation service available".
- The address changes on every `flutter run`. Re-read the file after a restart.
- Hot reload: `kill -USR1 <flutter run pid>`. Hot restart: `kill -USR2 <pid>`. A hot restart is a quick way to leave a screen whose exit would show something unwanted (for example an interstitial ad).

## 2. Drive it

[scripts/flutter_vm_drive.py](scripts/flutter_vm_drive.py) (needs `pip install websocket-client`):

```bash
export VM_WS_FILE=<work dir>/vm.txt SIM_UDID=<udid or booted>
python3 flutter_vm_drive.py texts                  # what is on screen
python3 flutter_vm_drive.py tap "<button text>"    # first match
python3 flutter_vm_drive.py tap "<text>" 1         # second match
python3 flutter_vm_drive.py tapkey "<ValueKey string>"
python3 flutter_vm_drive.py type "<text>"          # first text field
python3 flutter_vm_drive.py drag 200 600 -300      # scroll a list up by 300
python3 flutter_vm_drive.py jump 1200 0            # first scrollable to 1200 px
python3 flutter_vm_drive.py shot <file>.png
python3 flutter_vm_drive.py eval "<dart expression>"
```

- Coordinates are logical pixels (a 6.3-inch iPhone is 402x874 at 3x).
- Tap targets are found by text in the element tree, in tree order, one hit per position. The same text often appears at two places (a title and a button, or an offstage page). When the first match does nothing, try `tap "<text>" 1` or `texts` to see what is there.
- Expressions run in the root library (`main.dart`). Names it does not import are out of scope. `PointerDownEvent`, `PointerMoveEvent` and `PointerUpEvent` are in scope through `WidgetsBinding`, `PointerScrollEvent` is not.
- `valueAsString` is cut at 128 characters. The script fetches the whole string, but keep returned values short.

### Reach app objects that main.dart does not import

Objects created in `main()` (a router, a service) are not names in scope. Walk the element tree and read the field with `dynamic`, catching widgets that do not have it (verified 2026-11-18, go_router):

```bash
# Open a deep screen through the router instead of tapping through the app
python3 flutter_vm_drive.py eval '(() { dynamic r; void v(Element e) { if (r != null) return; try { final c = (e.widget as dynamic).routerConfig; if (c != null) r = c; } catch (_) {} e.visitChildren(v); } WidgetsBinding.instance.rootElement!.visitChildren(v); if (r == null) return "none"; r.push("<route path>"); return "pushed"; })()'
```

The same pattern reaches a service passed to widgets (for example `.<serviceField>.policy.update(...)` to turn ads off for captures). Use the app's own switch, and never turn a paid tier on to change what the screen shows.

## 3. Gotchas (verified)

- **Fling:** a drag that lifts while moving flings the list. The script holds still about 300 ms before the pointer up.
- **iPad and some lists ignore synthetic drags.** Use `jump` (it calls `position.jumpTo` on a `ScrollableState`).
- **The end of a lazy list:** a `ListView` only estimates `maxScrollExtent` until its last children are built, so one `jumpTo(maxScrollExtent)` can stop short of the end. Repeat the jump until the pixels equal the extent (verified 2026-11-18, Flutter 3.47, iOS simulator).
- **Stuck button:** a tap whose pointer up never arrives (the command was interrupted) leaves that button's recognizer waiting. Later taps on it do nothing until the page is rebuilt.
- **Taps that await:** the script sends taps from a `Timer` so the evaluate call returns before the handler runs.
- **Native UI cannot be closed from Dart:** consent forms, ATT, interstitial ads, share sheets, system permission dialogs. Ask the user to tap them. An in-app Safari view closes with url_launcher `closeInAppWebView()`.
- **Rotation on the iOS simulator:** send Cmd+Left or Cmd+Right to Simulator (`osascript`, key codes 123 and 124). `SystemChrome.setPreferredOrientations` is ignored on iPad.
- Do not install AXe, idb or similar to tap the simulator when this works.

## 4. Screenshots

- iOS simulator: `xcrun simctl io <udid> screenshot <file>.png`. The capture has no Dynamic Island and no rounded corners.
- Clean status bar for captures: `xcrun simctl status_bar <udid> override --time 09:41 --batteryState charged --batteryLevel 100 --cellularBars 4 --wifiBars 3`. Clear it after with `xcrun simctl status_bar <udid> clear`.
- Android: `adb exec-out screencap -p > <file>.png` (set `ANDROID=1` for `shot`).
- For store images with captions, see the store-listing-aso skill.

## Do not

- Create a new simulator or emulator to run this. Use one that is already booted or a connected device.
- Leave the status bar override or a hot-reloaded capture config in place when done.
