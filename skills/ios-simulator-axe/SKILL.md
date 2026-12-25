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

## Drag along a path

`swipe` goes in a straight line from start to end. For a path through several points (a chain on a game board, a drawn shape), send one touch down per point, then a single touch up. The app sees one finger moving:

```bash
for p in 288,276 352,339 288,339 224,339; do
  axe touch -x ${p%,*} -y ${p#*,} --down --udid $U
done
axe touch -x 224 -y 339 --up --udid $U
```

- In zsh, list the points inline or in an array. A string of points in one variable is not split.
- Each call takes a moment, so the drag is slow. Add points between two cells for a diagonal step, so the path does not cut across a corner.
- Checked with AXe on an iOS simulator, 2026-12-10.

## Check a short animation

An effect that lasts under a second (a merge, confetti, a card flip) is gone before a screenshot is taken. Record the screen, then look at the frames:

```bash
xcrun simctl io $U recordVideo --codec=h264 --force out.mp4 & R=$!
sleep 1.5                     # recording starts late
# ... the taps or drag ...
sleep 5                       # the app may act on the last input well after it is sent
kill -INT $R; wait $R         # SIGINT, so the file is finished
ffmpeg -loglevel error -i out.mp4 -vf "fps=10,scale=200:-1" fr/f%03d.png
ffmpeg -loglevel error -i fr/f%03d.png -vf "select='not(mod(n\,3))',tile=8x3" -frames:v 1 sheet.png
```

- First look at a contact sheet of every few frames to find the moment, then tile the frames around it (`-start_number N`, `tile=6x2`).
- Encoded frames always differ a little, so comparing file hashes does not find the changes.
- Checked 2026-12-10 with Xcode for iOS 27 and ffmpeg from Homebrew.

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
- Not verified why: `SIMCTL_CHILD_<NAME>=1 xcrun simctl launch` did not reach a Flutter debug app's `Platform.environment` on an iOS 27 simulator (Xcode 27.1, 2026-12-26), with or without `--terminate-running-process`. Tap through the screen with AXe instead of an environment switch.

## Mouse clicks do nothing, but AXe taps work

Seen several times up to 2026-12-26: the screen showed and `axe tap` reached the app, but the owner's mouse clicks in the Simulator window did nothing. No window covered it (checked with `CGWindowListCopyWindowInfo`). The selected Xcode was 27.1, which has no Simulator.app (its simulators open in `Xcode.app/Contents/Applications/DeviceHub.app`), while the running Simulator.app was version 16.0 from an older Xcode 26.6 still in `/Applications`, driving iOS 27 simulators through the newer system CoreSimulator. `open -a Simulator` (also used by Flutter) kept opening that leftover. Likely cause, not confirmed: the old Simulator.app with the newer CoreSimulator.
- Check: `xcodebuild -version`, then `defaults read <Simulator.app>/Contents/Info.plist CFBundleShortVersionString` for the running one (`mdfind "kMDItemCFBundleIdentifier == 'com.apple.iphonesimulator'"` finds it).
- Fix: open the simulator in DeviceHub of the selected Xcode, and remove the old Xcode so nothing opens its Simulator.app. A leftover Simulator.app whose Xcode was deleted ignored `quit app`; it has to be quit by hand.

## When AXe cannot reach the simulator

Seen 2026-12-14 with AXe 2.2.0, Xcode 27.1 and iOS 27 simulators while Xcode's Device Hub app was running: `axe tap` failed with "The simulator reported an inconsistent screen layout" or "Display info read timed out", and `describe-ui` hung. Not verified whether quitting Device Hub fixes it. Fallback that worked: click the Simulator.app window from the Mac.
- Get the window id and bounds with `CGWindowListCopyWindowInfo` (owner "Simulator"), capture it with `screencapture -x -o -l <id>`, find the light screen area in the capture to get its offset and scale (device points to screen points), then post `CGEvent` mouse down and up at `origin + point * scale` (move first, hold about 0.2 s). Read text positions from `xcrun simctl io <udid> screenshot` with Vision (`VNRecognizeTextRequest`) and divide by the device's pixel scale.
- Moves the Mac's real pointer: ask the owner first on a shared Mac. Activate Simulator before a tap; the first click on an inactive window only focuses it.
- Another app's invisible window (a chat app's notification panel at window layer 20 on the right of the screen) swallowed clicks under it: list the windows at a point and drag the Simulator window clear by its title bar.
- Two simulator windows overlapping take each other's clicks: keep them apart, and recheck the bounds after every move.
- The screen moves when the keyboard closes: capture again before each tap rather than reusing coordinates.
- A link a QR code holds can be opened with `xcrun simctl openurl <udid> '<url>'` instead of scanning it with a camera.
