---
name: ios-simulator-axe
description: Tap, swipe, type and read the screen of an iOS Simulator from the shell with AXe, without moving the Mac's mouse or keyboard. Use when checking a screen on an iOS Simulator by script, when idb is missing, or when the Mac is shared with a person who keeps working on it. Works for any app (native, Flutter, React Native); for a Flutter debug app, flutter-vm-drive is the other option.
---

# Drive an iOS Simulator with AXe

AXe (`cameroncooke/axe`) is one CLI built on Meta's simulator frameworks (the ones idb uses). It sends touches straight to the simulator, so the Mac's own pointer and keys stay free. idb does the same, but needs `idb-companion` from brew plus `fb-idb` from pip.

Checked with AXe 2.2.0, Xcode for iOS 27, an iPhone simulator, a Flutter debug app (2026-11-30).

## Install

```bash
brew install cameroncooke/axe/axe
axe --version
```

## Use

```bash
U=<simulator udid>        # xcrun simctl list devices booted
axe describe-ui --udid $U | rg -o '"AXLabel" : "[^"]+"'   # what is on screen
axe tap --label "<label>" --udid $U                       # tap by accessibility label
axe tap -x <x> -y <y> --udid $U                           # tap by point (points, not pixels)
axe swipe --start-x 200 --start-y 700 --end-x 200 --end-y 250 --udid $U
xcrun simctl io $U screenshot <out>.png                   # capture; shrink with sips -Z 800
xcrun simctl openurl $U "<scheme>://<path>"               # deep link
```

## Gotchas

- A row with a subtitle has one label with both lines: `--label $'<title>\n<subtitle>'` (Flutter's `ListTile` merges them).
- An element under the keyboard reports a `0x0` frame and `tap --label` fails with "invalid frame size". Tap an empty area to close the keyboard, or read the element's `AXFrame` from `describe-ui` and tap its center by point.
- `describe-ui` returns only the accessibility tree: a snackbar that has gone, or a spinner that lasted less than the capture delay, may not show. Take a screenshot right after the tap to catch short states.
- The first `simctl openurl` to an app shows "Open in <app>?": tap `Open` before the app gets the link.
- Not verified: `swipe` was refused once ("The input was refused") while the keyboard was open; closing the keyboard first worked.
