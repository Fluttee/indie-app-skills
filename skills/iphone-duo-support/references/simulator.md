# Driving the iPhone Duo simulator

Observed with Xcode 27.1 and the iOS 27.1 runtime. Menu and button names may change in later versions.

## Where the simulator is

- The iPhone Duo runs in the **Device Hub** app, not in a classic Simulator window. The classic Simulator may have no window for it, so its `Device > Rotate` and `Orientation` menu items stay disabled.
- Device Hub's menus have no fold or rotate items (Device: Start, Shut Down, Appearance, Location, Enter Resize Mode, Keyboard, Reset...; Controls: Home, Lock, Screenshot, Record Screen...). The only way found to fold and rotate is the bar of buttons over the device: **Rotate Right**, **Closed**, **Partially Open**, **Open**.
- That bar appears only while the mouse is over the device.
- Pressing them moves the user's mouse and focus. Ask before doing it while the user works on the same machine.

## Pressing the fold buttons

Names that worked: the System Events process is `DeviceHub` (no space), while the window owner in `CGWindowListCopyWindowInfo` is `Device Hub` (with a space). The button labels are in the AX `help` attribute (the tooltip). `description` is only "button". `entire contents of window 1` can return nothing, and `click` can do nothing, so walk the tree and use `AXPress`.

1. Hover the device so the bar shows. A compiled helper works (`swift -e` inline returned nothing):

```swift
// hover.swift, build with: swiftc -o hover hover.swift
import CoreGraphics
let args = CommandLine.arguments
let point = CGPoint(x: Double(args[1])!, y: Double(args[2])!)
CGEvent(mouseEventSource: nil, mouseType: .mouseMoved,
        mouseCursorPosition: point, mouseButton: .left)?.post(tap: .cghidEventTap)
```

```bash
./hover 1000 600; sleep 0.3; ./hover 1000 950   # screen points over the device
```

2. Find the button by its `help` and press it:

```bash
osascript <<'EOF'
on findButton(el, label, depth)
  if depth > 12 then return missing value
  tell application "System Events"
    try
      if role of el is "AXButton" and help of el is label then return el
    end try
    repeat with child in (UI elements of el)
      set found to my findButton(child, label, depth + 1)
      if found is not missing value then return found
    end repeat
  end tell
  return missing value
end findButton

tell application "System Events" to tell process "DeviceHub"
  set frontmost to true
  delay 0.5
  set target to my findButton(window 1, "Open", 0)
  if target is missing value then error "Fold buttons not found: hover the device first"
  perform action "AXPress" of target
end tell
EOF
```

Replace `"Open"` with `"Closed"`, `"Partially Open"` or `"Rotate Right"`. Find the window id for screenshots with a compiled `CGWindowListCopyWindowInfo` helper filtered on the owner `Device Hub`. The id changes when Device Hub restarts.

For a regular iPhone, Device Hub shows a shorter bar (4 buttons) and the rotate button had no `help` or `description` text. List the window's `AXButton`s with their `position`, take the last one of the bar, and press it by matching that position. Each press turned the device by 90 degrees.

The walk itself can take from seconds up to about 6 minutes. Give the `osascript` call a long timeout.

## Device numbers

The device type files list the displays:
`/Library/Developer/CoreSimulator/Profiles/DeviceTypes/iPhone Duo.simdevicetype/Contents/Resources/capabilities.plist`

| screenID | Display |
|---|---|
| 1 | Cover, 1398 x 2034 @3x, nativeOrientation 0 |
| 3 | Inner, 2007 x 2853 @3x, nativeOrientation 270 |
| 2, 4, 5 | TV out, CarPlay, resizable |

## Screenshots and video

```bash
UDID=<booted Duo udid>   # xcrun simctl list devices booted

xcrun simctl io $UDID screenshot --display=1 cover.png   # cover screen
xcrun simctl io $UDID screenshot --display=3 inner.png   # inner screen

# The whole Device Hub window with the device frame (needs the window id)
screencapture -x -o -l <windowId> hub.png

# Video of a fold, to catch one-frame flashes
xcrun simctl io $UDID recordVideo --display=3 fold.mov   # Ctrl+C to stop
ffmpeg -i fold.mov -vf fps=30 frames/f%03d.png
```

Burst `screencapture` in a loop also works for short transitions.

## Logs

Flutter `print` / `debugPrint` lines show up as `flutter:` in the unified log, which keeps working while the app is in the background (the VM service may time out then).

```bash
# App side: sizes printed by the app and UIKit orientation decisions
xcrun simctl spawn $UDID log show --last 10m --style compact \
  --predicate 'process == "Runner" AND (category == "Orientation" OR eventMessage CONTAINS "flutter:")'

# System side: who set the orientation
xcrun simctl spawn $UDID log show --last 10m --style compact \
  --predicate 'category CONTAINS "Orientation" OR category == "TraitsArbiter"'
```

Lines worth knowing:

| Line | Meaning |
|---|---|
| `Scene did update orientation mode: dynamic -> alwaysAll` | The app moved to the inner screen. iOS takes part in the orientation now |
| `alwaysAll -> dynamic` | Back on the outer screen. The app's mask applies |
| `Scene updated orientation preferences: ( Pu ) -> ( Pu Ll Lr )` | The app's new mask was saved |
| `Failed to change device orientation: ... Code=101` | A programmatic change on the inner screen was refused. Harmless |
| SpringBoard `Did set interfaceOrientation[1] on scene ...` | The system set the app to portrait |
| SpringBoard `Active interface orientation changing from ... to ...` | The whole system rotated (about 1.5 s after the line above) |
| Keyboard scene `Scene will change interface orientation: landscapeLeft` | Follows the device orientation, even when the app scene does not |

Have the app print its window size and padding on every metrics change while testing (for example `[ScreenSize] 669.0 x 951.0`). The log then shows each pose change next to the orientation lines. When a script waits for a fold, match the window size only: a display size is always the cover screen and matches at once.

To tell a restart from a redraw, print a line at the start of `main()` and in the first page's `initState`, then fold. No new line means no restart.

## When `flutter run` fails on the Duo

Seen with Xcode 27.1 (2026-11-06): `flutter run -d <Duo udid>` stopped with "No Xcode build settings have been found", because `xcodebuild -showBuildSettings -destination id=<udid>` timed out after 60 s at "Resolve Package Graph". `flutter build ios --simulator` worked in the same project. Root cause not found. Workaround:

```bash
flutter build ios --simulator --debug
xcrun simctl install $UDID build/ios/iphonesimulator/Runner.app
xcrun simctl launch $UDID <bundle id>

# The VM service URL is in the unified log
xcrun simctl spawn $UDID log show --last 2m \
  --predicate 'process == "Runner" AND eventMessage CONTAINS "VM service"'

# Attach the tool, for expression evaluation and hot reload
flutter attach -d $UDID --debug-url http://127.0.0.1:<port>/<token>/
```

Without `flutter attach`, the app's own VM service refuses expression evaluation ("No compilation service available"). Use the URL `flutter attach` prints.

After attaching, a hot reload (`kill -USR1 <attach pid>`) of code edited before the attach reported "Reloaded 0 libraries", because the tool takes the current source as its baseline. Touching the files and reloading again then broke the app with a red `NoSuchMethodError` screen. A hot restart (`kill -USR2`) loaded the new code cleanly. So use a hot restart for the first update after an attach.

## Hot reload without the terminal

When `flutter run` runs in another terminal: `kill -USR1 <pid>` hot reloads, `kill -USR2 <pid>` hot restarts. Find the pid with `pgrep -f "flutter_tools.snapshot run"` and check its device id.

## Comparing with a native app

```bash
xcrun simctl launch $UDID com.apple.Preferences   # Settings
```

Repeat the same fold and rotate steps. If Settings ends in the same orientation as the app, it is the OS or the simulator.

## When the simulator hangs

- **Device Hub freezes on open, `simctl` times out.** Seen when CoreSimulatorService had run for days and hit its thread limit (a hang report showed Device Hub blocked in a SimulatorKit call for 47 minutes). Two Xcode versions sharing the service (Simulator from one Xcode, Device Hub and `xcode-select` on another) and an attached `flutter run` log stream made it worse. Fix: stop `flutter run`, quit Device Hub and Simulator, `killall -9 com.apple.CoreSimulator.CoreSimulatorService`, reopen Device Hub, and open Simulator only from the same Xcode.
- **The Duo's SpringBoard crash loops** (`EXC_BREAKPOINT` in `FBSDisplayMonitor` during `FBSystemShellInitialize`), and app launches on another booted simulator hang ("A pending process already exists"). Fix: `xcrun simctl shutdown all`, kill CoreSimulatorService, and do not keep the Duo booted next to other simulators. Root cause not proven.
- **Simulator data broken** after moving its folders: `xcrun simctl erase <udid>` (ask first, it wipes the device).

## Disk

The Duo needs the iOS 27.1 runtime (about 7.5 GB per iOS 27 runtime). The Duo device itself grew to about 6 GB. Installing Xcode 27.1 can also download the iOS 27.0 runtime and create a set of iOS 27.0 simulators nobody opens. Ask before deleting runtimes or devices.

The iOS 27.1 runtime supports only the iPhone Duo (`simctl list runtimes -j`, `supportedDeviceTypes`). Creating an iPhone 17 on it fails with "Incompatible device". To check a regular iPhone on iOS 27, use the iOS 27.0 runtime. A fresh iPhone 17 on it took about 1 GB.
