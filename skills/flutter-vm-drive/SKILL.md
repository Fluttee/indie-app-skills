---
name: flutter-vm-drive
description: Drive a running Flutter debug app on a simulator, emulator or desktop by script through the Dart VM service, with nothing added to the app and no UI test target. Tap by visible text, tooltip or key, drag without a fling, jump a list, type into a field, read the visible texts, evaluate any Dart expression, take screenshots and record screen videos. Use when the user asks to click through the app, reproduce a flow, check a screen on a device, take captures for store screenshots or docs, record app footage for social videos, or when computer use and tools like AXe or idb are not available.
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
# Open a deep screen through the router instead of tapping through the app (deferred, see Gotchas)
python3 flutter_vm_drive.py eval '(() { dynamic r; void v(Element e) { if (r != null) return; try { final c = (e.widget as dynamic).routerConfig; if (c != null) r = c; } catch (_) {} e.visitChildren(v); } WidgetsBinding.instance.rootElement!.visitChildren(v); if (r == null) return "none"; Future.delayed(Duration.zero, () => r.push("<route path>")); return "pushed"; })()'
```

The same pattern reaches a service passed to widgets (for example `.<serviceField>.policy.update(...)` to turn ads off for captures). Use the app's own switch, and never turn a paid tier on to change what the screen shows.

A Bloc or Cubit is reached the same way: the provider's element has the bloc type in its widget type name, and `(e as dynamic).value` returns the instance, so its public methods can be called (verified 2026-11-25, flutter_bloc, Flutter 3.50):

```dart
(() { dynamic c; void v(Element e) { if (c == null && e.widget.runtimeType.toString().contains("<Name>Cubit") && ModalRoute.of(e)?.isCurrent == true) { try { c = (e as dynamic).value; } catch (_) {} } e.visitChildren(v); } WidgetsBinding.instance.rootElement!.visitChildren(v); return "${c.runtimeType}"; })()
```

### Evaluate in another library's scope

`evaluate` takes any library as its target, not only the root one. Pick a library that imports both the widgets and the names you need (a screen file that uses the provider), and its imports are in scope (verified 2026-12-08, Flutter 3.50.1, Riverpod 3, Android phone and iOS simulator):

```python
import sys; sys.path.insert(0, '<skill dir>/scripts'); import flutter_vm_drive as d
d.connect()
libs = d.call("getIsolate", isolateId=d._iso)["libraries"]
d._root = next(l for l in libs if l["uri"].endswith("<path/to/a_screen.dart>"))["id"]
print(d.ev("<expression>"))
```

A Riverpod container is then reached from the tree, and any provider read or called (deferred, as below):

```dart
(() { ProviderContainer? c; void v(Element e) { if (c == null && e.widget is UncontrolledProviderScope) c = (e.widget as UncontrolledProviderScope).container; if (c == null) e.visitChildren(v); } WidgetsBinding.instance.rootElement!.visitChildren(v); Future.delayed(Duration.zero, () => c!.read(<provider>.notifier).<method>(<args>)); return 'ok'; })()
```

A library that does not import `package:flutter/widgets.dart` (a view model) fails with "'Element' isn't a type".

### A QR the other device's camera would read

To pair two devices without a camera, read the QR widget's data on the device that shows it (`(e.widget as dynamic).data` on the QR view), then open that URL on the other device as its camera app would. Android: `adb shell "am start -a android.intent.action.VIEW -d '<url>' <package>"` (quoted for the device shell, or `&` in the URL splits the command). The app gets it as an app link (verified 2026-12-08, Android 13).

### Call a method without expression evaluation

When `evaluate` is not available (an app already running, started without `flutter run`, so only its own VM service from the device log is reachable), `invoke` still works: it calls a method on a live object and compiles nothing. Plain HTTP GET calls to the VM service URL are enough (verified 2026-11-27, Android 13 debug APK started from the launcher):

```bash
adb forward tcp:<port> tcp:<port>          # the port from "Dart VM service is listening on ..." in logcat
B="http://127.0.0.1:<port>/<token>=/"
curl -s "${B}getVM"                                                    # isolates: take the "main" one
curl -s "${B}getIsolate?isolateId=<isolate>"                           # libraries: find the package's library id
curl -s "${B}getObject?isolateId=<isolate>&objectId=<library id>"      # classes: the class id
curl -s "${B}getInstances?isolateId=<isolate>&objectId=<class id>&limit=1"   # a live instance
curl -s "${B}invoke?isolateId=<isolate>&targetId=<instance id>&selector=<method>&argumentIds=%5B%5D"
curl -s "${B}getObject?isolateId=<isolate>&objectId=<returned Future id>"    # field _resultOrListeners holds the value once _state is 8
```

- A method that returns a `Future` (a platform channel call) returns the `_Future` object. Read it again after a moment: `_resultOrListeners` is the result.
- `getInstances` finds an instance only if one is alive (a service the app holds, a `const` object it uses).
- Good for asking a native plugin about device state that adb cannot show, such as a clipboard flag.

### A real Android phone without the VM service (profile or release build)

A profile or release build has no expression evaluation, so drive it with adb (verified 2026-12-18, Flutter 3.50.1, Android 13 phone):

- `adb shell uiautomator dump /sdcard/u.xml && adb exec-out cat /sdcard/u.xml` lists the Flutter semantics labels (`text` or `content-desc`) with their `bounds`. Tap the centre of a bounds with `adb shell input tap <x> <y>`. A small wrapper that finds a label by prefix and taps it is enough. Text that has no semantics (an empty area, a hidden field) is not in the dump.
- To test what the on-screen keyboard composes (Vietnamese Telex, accents, dead keys), tap its keys: take a screenshot, read each key's position, scale it to the device pixels, and tap them one by one. Typing Telex this way on the phone's own keyboard composed the accented words, and the app's `onChanged` already ran while the last word was still underlined. `adb shell input text` sends key codes and was not used for this, as it may not go through the keyboard's composition (not checked).
- A tap on a text field's clear button with the keyboard closed does not bring the keyboard back unless the app requests focus: tap the field again before typing, or the taps land on the page.
- To tell whether a full-screen ad or another activity is on top: `adb shell dumpsys activity activities | rg topResumedActivity`. It named the app's `MainActivity` after leaving a screen whose exit ad was turned off.

## 3. Gotchas (verified)

- **Fling:** a drag that lifts while moving flings the list. The script holds still about 300 ms before the pointer up.
- **iPad and some lists ignore synthetic drags.** Use `jump` (it calls `position.jumpTo` on a `ScrollableState`).
- **The end of a lazy list:** a `ListView` only estimates `maxScrollExtent` until its last children are built, so one `jumpTo(maxScrollExtent)` can stop short of the end. Repeat the jump until the pixels equal the extent (verified 2026-11-18, Flutter 3.47, iOS simulator).
- **Stuck button:** a tap whose pointer up never arrives (the command was interrupted) leaves that button's recognizer waiting. Later taps on it do nothing until the page is rebuilt.
- **Taps that await:** the script sends taps from a `Timer` so the evaluate call returns before the handler runs.
- **Defer every call that changes the UI, not only taps.** An evaluate can run in the middle of a frame (during build or the semantics pass). A direct `router.go(...)`, `position.animateTo(...)` or `Scrollable.ensureVisible(...)` then throws debug assertions such as `owner!._debugCurrentBuildTarget != null` or `!owner!._debugDoingSemantics`. After the router assertion, later `push` calls did nothing until `flutter run` was started again. Wrap the call: `Future.delayed(Duration.zero, () => <call>)` and return at once (verified 2026-11-25, Flutter 3.50, go_router, iOS simulator; it happened on some calls only). Reading the tree and calling a repository is safe without it.
- **A `TabBar` label tap did not switch tabs** once while the same synthetic tap worked on buttons (cause not confirmed, 2026-11-25). Switching through the controller works: find the `TabBar` element, then `((e.widget as TabBar).controller ?? DefaultTabController.of(e)).animateTo(i)`, deferred as above.
- **A Material 3 `NavigationBar` ignored synthetic taps** on its destinations (verified 2026-11-26, Flutter 3.50, iOS simulator). Call its callback instead: find the `NavigationBar` element, then `Future.delayed(Duration.zero, () => (e.widget as NavigationBar).onDestinationSelected?.call(i))`.
- **A key inside a lazy list is not found until its row is built.** Jump the page's scrollable first (find it under the page widget type, then `position.jumpTo(...)`), then look up the key again (verified 2026-11-26).
- **A wirelessly paired iPad may never give a VM service.** `flutter run` built, installed and launched the app (it ran and logged), then waited about 650 s and ended with `Did not find a Dart VM Service advertised for <bundle id>`, three times in a row with the iPad unlocked (verified 2026-12-10, Flutter 3.50.1, iOS 17.7). Nothing can be driven or captured then. Plug in the cable, or let the user check the screen by hand.
- **Native UI cannot be closed from Dart:** consent forms, ATT, interstitial ads, share sheets, system permission dialogs. Ask the user to tap them. An in-app Safari view closes with url_launcher `closeInAppWebView()`.
- **Grant a permission before `flutter run`, not during it.** `xcrun simctl privacy <udid> grant camera <bundle id>` while the app ran terminated the app, so `flutter run` ended and the VM service went away (verified 2026-12-05, iOS 27 simulator). Grant first, then run; the permission dialog then never shows.
- **Rotation on the iOS simulator:** send Cmd+Left or Cmd+Right to Simulator (`osascript`, key codes 123 and 124). `SystemChrome.setPreferredOrientations` is ignored on iPad.
- **A `PageView` keeps the next and previous pages built beside the screen,** with the same keys and texts. Find targets only where the centre is on screen (`0 < dx < width`), or a tap lands off screen (verified 2026-11-25).
- **Apps that save progress replay it on the next take:** a reopened session can show the answer picked in the last take. Reset that saved state through the app's own repository (reached as above) before each take.
- **Set or clear saved prefs on the iOS simulator with the app stopped** (`shared_preferences` keys live in `<data container>/Library/Preferences/<bundle id>.plist`, find it with `xcrun simctl get_app_container <udid> <bundle id> data`). Go through the simulator's prefs daemon: `xcrun simctl spawn <udid> defaults write|delete <that path without .plist> <key> ...`. Writing the plist file directly worked once, then was overwritten by the cached copy on the next launch. `defaults` with the bundle id as domain did not see the app's keys (verified 2026-12-14, Xcode 27.1).
- **Hot restart with SIGUSR2** sent to `flutter run` once ended `flutter run` and left the iOS simulator hanging (`simctl terminate` timed out) until `xcrun simctl shutdown` and a boot of the same simulator (seen once 2026-11-25, Xcode 27.1, Flutter 3.50; cause not confirmed). Prefer hot reload (SIGUSR1) during captures.
- **Hot restart on Android lost the `shared_preferences` plugin:** `main` threw `No instance with no name has been registered` (shared_preferences_android, from `Supabase.initialize`), and the app then read no saved session and showed onboarding as if signed out (seen 2026-11-27, Flutter 3.50, Android 13 phone). The session was still on disk: stop `flutter run`, `adb shell am force-stop <package>`, and run again. Prefer hot reload, or a full run, for apps that read prefs at start.
- **A screenshot right after `flutter run` installs can show the old process.** The previous app process kept drawing until the new one started, so the first capture showed old code (seen 2026-11-27, Android). Wait for the `vmservice-out-file` to be written before judging a capture.
- Do not install AXe, idb or similar to tap the simulator when this works.
- **Only the first error has details in the log.** Flutter prints the full report (widget, ancestors, stack) for the first error, then each later one as one line `Another exception was thrown: <message>`. A hot reload (SIGUSR1) resets this, so reload, then repeat the step to get the full report again (verified 2026-11-29, Flutter 3.50.1).
- **Another session can share the booted simulator.** A capture showed a different app on top (its splash, with "◀ <your app>" in the status bar): a second `flutter run` from another agent had launched its own app on the same simulator (seen 2026-11-30, iOS simulator). Before a capture run, check `xcrun simctl spawn booted launchctl list | rg UIKitApplication` and `ps aux | rg "flutter_tools"` for another run. Do not fight over the screen: wait, ask the user, or use another existing device.
- **A chip or tab scrolled out of a horizontal row is found but the tap misses.** `tap "<text>"` reported a position past the screen width (x=921 on a 440 wide screen) and nothing happened (verified 2026-11-30, Flutter 3.50.1). Scroll the row first, or drive the controller the chip drives (for example `PageController.animateToPage`, deferred as above).
- **Redirect `flutter run` output straight to a file** (`> run.log 2>&1`). Piped through `rg` or `grep` the lines are block-buffered and the log looked empty for minutes.
- **"Build succeeded but the expected app at build/ios/iphoneos/Runner.app not found":** `flutter run` on an iOS simulator then launched the app already installed and the new code was not running (a field added in this change was missing in `evaluate`). A hot restart (SIGUSR2) loaded the new code (seen 3 times on 2026-12-13, iOS simulator; cause not confirmed). After a run, check that a symbol from the change exists before trusting what the screen shows.
- **Seed a state that is hard to reach by playing** (a rare tile, a late level) by editing the app's saved data, not by building objects in `evaluate` (classes `main.dart` does not import are out of scope). On iOS `shared_preferences` lives in `<data container>/Library/Preferences/<bundle id>.plist`: stop `flutter run`, `xcrun simctl terminate <udid> <bundle id>`, edit the plist (Python `plistlib`, binary format), then run again. Get the container with `xcrun simctl get_app_container <udid> <bundle id> data` each time: it moved after a reinstall, with the data copied over. `simctl spawn ... defaults read/write` did not reach the app's domain (verified 2026-12-13, iOS simulator).
- **`type` and `drag` can fail in the middle of a frame** with `stack_frame.dart ... Expected #.. Eval.<anonymous closure> () to match RegExp`. The field then shows the new text but `onChanged` did not run, so the screen keeps the old results. Typing the same text again prints `ok` and still changes nothing, as the value is equal. Type a different text first, then the wanted one, and repeat until it prints `ok`. Leaving the page later logs `unfinished batch edits`, which comes from the script and not the app. A failed `drag` leaves pointer 901 down, so each later `drag` throws `unexpectedly has a HitTestResult` (verified 2026-12-17, Flutter 3.50.1, iOS 27 simulator).
- **The script name in a shell variable fails in zsh.** `D="python3 <script>"; $D texts` gives "no such file or directory": zsh does not split an unquoted variable into words. The same applies to `set -- $pair` for two arguments. Put the command in a small wrapper script instead (verified 2026-12-13, zsh on macOS).
- **A saved app language from `evaluate`:** reach the settings object the app passes to its widgets (pattern above) and call its own setter with `Locale.fromSubtags(languageCode: ..., scriptCode: ...)`, deferred. Set it back to the system language (often `null`) when done.

### macOS desktop through the VM service (the user keeps the mouse)

The plain `tap` above did nothing in a macOS desktop window. A tap that worked sends a full mouse sequence to the window's view (verified 2026-11-29, macOS 26, Flutter 3.50.1, desktop debug build):

```dart
(() { final p = Offset(<x>, <y>); final id = 9000 + DateTime.now().millisecondsSinceEpoch % 100000;
  Future.delayed(Duration.zero, () { final g = GestureBinding.instance; const k = PointerDeviceKind.mouse;
    g.handlePointerEvent(PointerAddedEvent(viewId: 1, device: 77, position: p, kind: k));
    g.handlePointerEvent(PointerHoverEvent(viewId: 1, device: 77, position: p, kind: k));
    g.handlePointerEvent(PointerDownEvent(viewId: 1, device: 77, pointer: id, position: p, kind: k, buttons: kPrimaryButton));
    g.handlePointerEvent(PointerUpEvent(viewId: 1, device: 77, pointer: id, position: p, kind: k));
    g.handlePointerEvent(PointerRemovedEvent(viewId: 1, device: 77, position: p, kind: k)); });
  return 'ok'; })()
```

- **`viewId`:** the window's view was 1, not the default 0. Events for view 0 hit nothing. List the ids with `WidgetsBinding.instance.platformDispatcher.views.map((v) => v.viewId).toList()`.
- **Same `pointer` for down and up, a new one for each tap.** A reused id can leave a recognizer waiting (see Stuck button).
- **Scope:** `PointerDeviceKind`, `kPrimaryButton` and `GestureBinding` may not be visible from `main.dart`. Evaluate in a Flutter library that imports them, for example the library id of `package:flutter/src/material/ink_well.dart` from `getIsolate`, as the evaluate `targetId`.
- **Capture by window id,** with no coordinates to convert: get the id from `CGWindowListCopyWindowInfo([.optionOnScreenOnly], kCGNullWindowID)` (`kCGWindowNumber`, filter on `kCGWindowOwnerName`) in a small Swift script, then `screencapture -x -o -l <id> <file>.png`. Re-read the id after each restart.

- **Without coordinates** (verified 2026-12-25, macOS 26, debug build): when taps by coordinate miss on a Retina window, use a semantics action (`tap` on the node) or a `flutter_driver` tap with a `ByText` finder. `flutter_driver` needs the driver extension enabled in the app's debug entry.
  - `ByText` matches the whole string, including spaces at the start and end. Read the exact text first.
  - The semantics tree can lose part of the screen after a tap (a side menu disappeared). `ByText` still found it.
  - A row in a lazy list is found only once built: scroll near it, then `scrollIntoView` with an `alignment` of about 0.2 leaves room above it.

### macOS desktop without the VM service

A macOS Flutter window can be clicked from outside with a tiny Swift script that posts `CGEvent` mouse events (`leftMouseDown` / `leftMouseUp` at a screen point, and `scrollWheelEvent2` for scrolling). It needs `import ApplicationServices` for `AXIsProcessTrusted()`, and the terminal app needs Accessibility permission. AppleScript `tell application "System Events" to click at {x, y}` did nothing in a Flutter window (verified 2026-11-29, macOS 26, Flutter 3.50.1).

- Bring the app forward first (`osascript -e 'tell application "<App>" to activate'`), then click and capture with `screencapture -x -R<x>,<y>,<w>,<h> <file>.png`.
- Captures are at Retina scale. When you resize them for reading, convert back: `screen = window origin + image px * (window width / image width)`.
- **Keys go to the test app only** with `event.postToPid(pid)`, whatever app is in front. Post the modifier's own key down first, as `.flagsChanged` (Command is key 55, Control 59), then the key, then the modifier up. With only `flags` set on the key event, Flutter took `Cmd+Y` as a plain key. Only a global shortcut needs `post(tap: .cghidEventTap)`. Verified 2026-12-17, macOS 26, Flutter 3.50.1, release build.
- **Typing through an input method** (Vietnamese Telex, Pinyin, Japanese): the VM service's `type` sets the text and skips the input method, so it cannot test one. `osascript -e 'tell application "System Events" to keystroke "vieejt"'` goes through the active input source: the field showed "việt" with Apple's Simple Telex (verified 2026-12-18, macOS 26, Flutter 3.50.1, debug build). It types into the app in front, so ask the user to leave the keyboard, and check the front app before every key with `lsappinfo info -only name "$(lsappinfo front)"`. System Events' `frontmost` named the browser while a Flutter panel window had the focus and the menu bar showed the app. Also seen: one Return in a dialog with the word still composing saved it; a search with a debounce filters about a second after the last key, so capture after that. Read the current source with `TISCopyCurrentKeyboardInputSource()` and select one with `TISSelectInputSource` on the entry of `TISCreateInputSourceList([kTISPropertyInputSourceID: "<id>"], false)` in a small Swift script (`import Carbon`); the ids are in `defaults read com.apple.HIToolbox AppleEnabledInputSources`. Reading was verified, selecting not yet.

### A second copy beside the real app (verified 2026-12-17)

To try a branch on a Mac where the real app runs, signed in, without touching its data:

1. Write a temporary entry file that starts the screen with in-memory storage, made-up rows and a fake clipboard. A real clipboard write would reach the running app.
2. `FLUTTER_XCODE_CODE_SIGNING_ALLOWED=NO flutter build macos --release -t <entry file>`: no signing, no App ID registered on the Apple team.
3. Copy the `.app`, set another `CFBundleIdentifier` with PlistBuddy, sign the frameworks, then the app, ad hoc (`codesign -f -s - --entitlements <sandbox only>`). The sandbox gives it a container of its own. An ad-hoc copy has no Keychain group, so nothing may read the Keychain.
4. After: delete the entry file, the copy, and the `.app` in `build/`, which still holds the fake start. The terminal may not delete `~/Library/Containers/<id>` ("Operation not permitted"): do that in Finder.

## 4. Screenshots

- iOS simulator: `xcrun simctl io <udid> screenshot <file>.png`. The capture has no Dynamic Island and no rounded corners.
- Clean status bar for captures: `xcrun simctl status_bar <udid> override --time 09:41 --batteryState charged --batteryLevel 100 --cellularBars 4 --wifiBars 3`. Clear it after with `xcrun simctl status_bar <udid> clear`.
- Android: `adb exec-out screencap -p > <file>.png` (set `ANDROID=1` for `shot`).
- For store images with captions, see the store-listing-aso skill.
- Hide the DEBUG banner without a code change: evaluate `WidgetsApp.debugAllowBannerOverride = false`, then hot reload so the app rebuilds. A hot restart resets it, set it again after one (verified 2026-11-21, Flutter 3.47, iOS simulator).
- When the working tree holds someone else's uncommitted code, a hot reload would compile it into the app. Rebuild without new code instead: evaluate `WidgetsApp.debugAllowBannerOverride = false; WidgetsBinding.instance.reassembleApplication();` (verified 2026-12-03, Flutter 3.50.1, iOS simulator).
- `xcrun simctl launch booted <bundle id>` on an app already running under `flutter run` brings it to the front without restarting it, and the VM service stays connected (verified 2026-12-03, iOS simulator).

## 5. Screen recordings (verified 2026-11-21, Xcode 26, iOS simulator)

- Record: `xcrun simctl io <udid> recordVideo --codec=h264 --force <file>.mp4`. Start driving only after it prints "Recording started" on stderr, and stop it with SIGINT (Ctrl+C), not SIGKILL, or the file is not finalized.
- **Only changed frames are written.** The file is variable frame rate and a static screen adds no frames: a 5 s recording of a still screen came out as one frame of 0.07 s, and a still tail after the last change is cut. Record while something moves, and build a still ending in the editor by holding one frame. Force a constant rate when editing (`ffmpeg -vf fps=30`).
- **Cut between still scenes, not mid-scroll.** A crossfade while the footage still moves looks broken. Record one slow scroll per clip (still, scroll, stop). Find the scroll from the frame timestamps (`ffprobe -show_entries frame=pts_time`): a gap over about 0.25 s between frames is a still screen. Cut from about 0.5 s before the scroll starts to the last frame, then clone that last frame (`ffmpeg -vf "fps=30,tpad=stop_mode=clone:stop_duration=0.6"`) so the scene rests before the next fade.
- **Do not cut these recordings with `-ss` before `-i`.** A seek that lands in a still gap drops the still frame before it, so the part opens on the next change and ffmpeg repeats that first frame to fill the start: a frozen frame, then a jump (a fading text overlay shows half faded, then pops in). Read from the start and cut after the constant rate: `-vf "fps=30,trim=start=<s>,setpts=PTS-STARTPTS"` (verified 2026-11-21, ffmpeg 8.0.1).
- **Smooth scroll for video:** `drag` and `jump` look abrupt on video. Call `position.animateTo(<px>, duration: ..., curve: Curves.easeInOut)` on the `ScrollableState`, then wait the same duration before the next step.
- **Pick the scrollable of the page on top.** Pages below a pushed route stay mounted, so the first `ScrollableState` in the tree can belong to them. Filter with `ModalRoute.of(element)?.isCurrent == true` and `position.axis == Axis.vertical`.
- **Wait for async content** before recording: poll `position.hasContentDimensions && position.maxScrollExtent > <some px>` instead of a fixed sleep.
- An image viewer that only dims the background (no zoom) looks like nothing happened on video. Scroll slowly over the image and zoom in the editor instead.
- **Close a dropdown menu or other popup:** it is a `PopupRoute` on top. Find an element whose `ModalRoute.of(e)` is a `PopupRoute` and `isCurrent`, then `Navigator.of(e).pop()`. Its list is the current route's scrollable while it is open.
  - Pop once and stop the walk. Every element inside the popup matches, so a visitor that keeps going after the first match schedules many pops. They closed the sheet and the pages under it, and the app then showed a black screen with "Duplicate GlobalKey detected in widget tree" until `flutter run` was started again (seen 2026-12-04, Flutter 3.50.1, go_router, iOS simulator). Keep a `done` flag: `var done = false; void v(Element e) { if (done) return; ... if (match) { done = true; final nav = Navigator.of(e); Future.delayed(Duration.zero, () => nav.pop()); return; } e.visitChildren(v); }`.
- **Close a modal bottom sheet before a hot reload.** After a hot reload with a sheet open, the next back press showed the red error screen with a root `Navigator` assertion in `InheritedElement.notifyClients` (`check that it really is our descendant`). A fresh `flutter run` with the same code and the same taps (open the sheet, close it, back) had no error (seen 2026-12-04, Flutter 3.50.1, go_router, iOS simulator; seen once, exact cause not confirmed). Before judging such an error as a bug in the app, repeat the steps on a fresh run.
- **For a 9:16 social video,** scale the phone recording to the frame width and crop the height. This drops the status bar and the home bar, so no status bar override is needed and there are no side bars. Padding the narrower phone screen to 9:16 looks like a broken frame.
- **Scroll a widget into view smoothly:** `Scrollable.ensureVisible(element, alignment: 1.0, duration: ..., curve: Curves.easeInOut)` picks the right scrollable by itself (verified 2026-11-25).
- **Recordings include the Dynamic Island** as a black pill at the top, unlike `simctl io screenshot` (verified 2026-11-25, Xcode 27.1). The 9:16 crop drops it with the status bar.
- **A "back to <other app>" link in the status bar** shows when the app was launched over another app. Run `xcrun simctl launch <udid> com.apple.springboard` before the launch to start from the Home Screen (verified 2026-12-22, `flutter drive`, iOS simulator).
- **A layout the app draws sideways** (a `RotatedBox` inside a portrait app, such as a landscape exam screen) records sideways. Turn it upright in the editor (`transpose=2` for counter-clockwise), crop off the Dynamic Island stripe and keep the part that matters, scale it to the frame width and lay it on a blurred, dimmed copy of itself: `transpose=2,crop=iw*<k>:ih:iw*<left>:0,split[bg][fg];[bg]scale=-2:1920,crop=1080:1920,gblur=sigma=30,colorchannelmixer=rr=0.45:gg=0.45:bb=0.45[back];[fg]scale=1080:-2[front];[back][front]overlay=0:(H-h)*0.3` (verified 2026-11-25, ffmpeg 8.0.1). At full width such a screen is only about 500 px tall in a 1080x1920 frame: keep about half of its width so the text is readable.
- An evaluate sent in the first seconds after `flutter run` finishes can fail inside Flutter's error reporting. Wait until the first screen is up, then retry.

### Scripted takes from an integration test (verified 2026-12-15, Flutter 3.50.1, iOS 27 simulator)

For takes that must be redone exactly (a seeded game board, a long drag), an integration test run by `flutter drive` while `simctl io recordVideo` records works without the VM service:

- Set `IntegrationTestWidgetsFlutterBinding.ensureInitialized().framePolicy = LiveTestWidgetsFlutterBindingFramePolicy.fullyLive` and wait with `tester.binding.delayed(<duration>)`. Animations then play in real time on the recording.
- Drag with device events, not `tester.drag`: `binding.shouldPropagateDevicePointerEvents = true` and `binding.handlePointerEventForSource(finger.down(...)/move(...)/up(), source: TestBindingEventSource.device)` with a `TestPointer`. A test gesture paints a crosshair under the finger. Small steps (12 per hop, 20 ms each) look like a finger.
- **Show where the finger is:** `simctl` recordings show no touches. Insert an `OverlayEntry` in the root overlay with an `IgnorePointer` and a half transparent circle that follows a `ValueNotifier<Offset?>`, set with each pointer event (verified 2026-12-31, Flutter 3.50.4, iOS 27 simulator).
- Seed state through the app's own repository before each take, and mark one-time hints or tutorials as seen. A hint that opens mid-take spoils it.
- **Start recording only after the drive log shows "Connected to Flutter application".** Recording through the Xcode build (about 6 minutes) left a 218 MB file and the app stuck on its splash, and the simulator looked frozen (seen once; the known `flutter drive` stall after "Xcode build done" may have been the cause instead). `debugPrint` from the test does not reach the `flutter drive` output on an iOS simulator, so it cannot be the start signal.
- **Still gaps do not mark the end of a take** when the screen keeps animating after the action (score count-up, glow, confetti): the frames run straight into the next navigation. Hold a 3 s still before each action to find the start from the frame timestamps, and cut a fixed length after it, computed from the test's own timing.
- **`flutter drive` on a simulator is a debug build, so the first opening of a heavy route stalls.** The first celebration dialog (confetti, glow, elastic scale) froze the whole screen for about 0.55 s mid-merge; later openings of a route built the same way were smooth (verified 2026-12-16, Flutter 3.50.1, iOS 27 simulator). Open such a dialog once and pop it before the takes, in the wait before recording. Keep that warm-up under the cut script's take length so it is not cut as a take. To find a stall, print per-frame change with `ffmpeg -i clip.mp4 -vf "scale=270:-1,signalstats,metadata=print:key=lavfi.signalstats.YDIF:file=ydif.txt" -f null -`: a run of near-zero values right after a large change, with the screen mid-animation in a contact sheet, is a stall, not a pause.
- A `while read` loop over the take list that runs ffmpeg needs `ffmpeg -nostdin`, or the first ffmpeg reads the rest of the list and only one clip is cut.
- `takeScreenshot` in the same test gives stills (saved by the driver), for example for event art.
- **Mark takes with black instead of still gaps** when there are many: show a full black screen for a second before and after each take, and let the test save the time of each sound from the end of the first black (`binding.reportData`). `ffmpeg -vf blackdetect` then gives every start and end, and the sounds can be mixed in at the right times. Run all takes once unmarked first, as the warm-up. Delete the old times file before recording, or a failed run pairs a new video with old times (verified 2026-12-26, Flutter 3.50.1, iOS 27 simulator).
- **A 16:9 video from a portrait app:** put the phone on one side, larger than the frame height so the board is readable, and short text on the other. Check that the numbers the scene is about (moves left, goals) stay inside the frame, and end each scene between two moves, not in the middle of a drag (verified 2026-12-26).

## Do not

- Create a new simulator or emulator to run this. Use one that is already booted or a connected device.
- Leave the status bar override or a hot-reloaded capture config in place when done.
