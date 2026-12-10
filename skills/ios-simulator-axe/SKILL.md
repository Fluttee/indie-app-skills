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
- The Share sheet and a third-party keyboard are drawn by other processes: they are not in `describe-ui`. Take a screenshot and tap by point (screenshot pixels times screen points over image width) (2026-12-08, iOS 27)
- The app's own Share Extension sheet is not in `describe-ui` either, only "dismiss popup". To check a countdown or a closing message in it, take a screenshot about every 0.8 s right after the tap and join them with `magick montage *.png -resize 160x -tile 9x2 -geometry +3+3 sheet.png`. For timing, `xcrun simctl spawn $U log show --predicate 'process == "<Extension>"'` gives the extension's start and its network requests (2026-12-09, iOS 27)
- In Safari the "Page Menu" label changes as the page loads ("Page Menu, Translate Available"), so `tap --label` may miss it: tap its frame center from `describe-ui`. Share is in that menu (2026-12-09)
- A Settings switch (a keyboard's Allow Full Access) did not flip on a tap at its center; a short `swipe` across it did, then its confirm alert came (2026-12-08)
- Changing a privacy setting of an app (Full Access of its keyboard) ends the running app: a `flutter run` session loses the device. Start it again after (2026-12-08)
- Text put with `xcrun simctl pbcopy` read as no text to a keyboard extension (`UIPasteboard.hasStrings` false). Copy inside the simulator instead: `axe type '<text>'` into a field, then `axe key-combo --modifiers 227 --key 4` (Cmd A) and `--key 6` (Cmd C). The keyboard's read then shows iOS's Allow Paste alert (2026-12-08)
- Add a keyboard: Settings, General, Keyboard, Keyboards, Add New Keyboard. The "Keyboards, N" row is in the tree several times, so `tap --label` refuses it: tap the center of its first frame from `describe-ui`
- A Flutter debug app in the background (Safari in front): a VM service call timed out. `xcrun simctl launch $U <bundle id>` brings it forward first (2026-12-08)
- Seed an app's saved data (`UserDefaults`, Flutter `shared_preferences`) to reach a screen without playing to it. `xcrun simctl spawn $U defaults write <bundle id> ...` writes the simulator's shared domain, not the app's own file, so a key the app already wrote keeps its old value. Write the app's file by its path, with the app stopped, then launch it:
  ```bash
  xcrun simctl terminate $U <bundle id>
  P=$(xcrun simctl get_app_container $U <bundle id> data)/Library/Preferences/<bundle id>
  xcrun simctl spawn $U defaults write "$P" <key> -string '<value>'
  xcrun simctl launch $U <bundle id>
  ```
  `plutil -p "$P.plist"` lists the keys (Flutter's async prefs API has no `flutter.` prefix). Writing while the app runs is not seen: it keeps what it read. A `flutter run` session ends with the terminate: start it again (2026-12-10)
- Not verified: `swipe` was refused once ("The input was refused") while the keyboard was open; closing the keyboard first worked.
