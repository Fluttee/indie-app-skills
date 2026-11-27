---
name: flutter-qr-scan-screen
description: Build a full-screen QR / barcode scan page in Flutter with mobile_scanner that feels finished instead of a bare camera view - a haptic "got it" on read, a dimmed scan frame that is also the only area read, a hint under the frame, a flashlight button, closing exactly once, a dark error state. Use when adding "scan a QR", "scan code", a camera scanner page, or reviewing one that "looks bare" or gives no feedback when a code is read.
---

# A QR scan page that feels finished

Written 2026-11-27 with Flutter 3.50.1 and `mobile_scanner` 7.5.0. "Verified" means it ran on an Android 13 phone (Galaxy A22) on that date. iOS not run on a device yet.

Most scanner code stops at `MobileScanner(onDetect: ...)`. Users then do not know whether the code was taken, cannot aim, and cannot scan in the dark. Add the parts below; all but the frame size come from the package or the SDK.

## Feedback when a code is read

- Vibrate once, the moment the code is accepted, through the vibrator, not the view's haptics: `Haptics.vibrate(HapticsType.light)` from the `haptic_feedback` package (0.8.0), wrapped in try/catch (it throws `VIBRATION_ERROR` on failure). The package adds the `VIBRATE` permission (a normal one, no dialog).
  - Kinds on Android (from the plugin source; with primitives or amplitudes where the motor has them, else plain length): `success` two pulses 55/55/53 ms, `light` 55 ms, `selection` 41 ms, `rigid` 34 ms. On a motor without amplitude control (Galaxy A22, `capabilities=[]`) only the length changes the feel.
  - Verified 2026-11-27 on the Galaxy A22, felt by the owner: `success` clear but too strong for a scan; `light` picked as "got it" without being loud. `selection` and `rigid` are close to a key tap. iOS (`light` impact) not felt on a device yet.
- Why not Flutter's `HapticFeedback`: it goes through `View.performHapticFeedback`, and makers drop constants. Verified 2026-11-27 on a Galaxy A22 (Android 13), sound mode on, touch vibration on: `successNotification` (`CONFIRM`), `mediumImpact` (`KEYBOARD_TAP`) and `heavyImpact` (`CONTEXT_CLICK`) played nothing; only `vibrate()` (`LONG_PRESS`, about 45 ms) played. Apps on the same phone that use the vibrator are felt clearly; whether `vibrate()` alone is enough was not checked.
- Leave `useAndroidHapticConstants` false: true goes back to `performHapticFeedback` and the same dropped constants.
- Widget test: the package checks `defaultTargetPlatform`, so set `debugDefaultTargetPlatformOverride = TargetPlatform.android` and mock `MethodChannel('haptic_feedback')`; the call's method is the kind's name (`'light'`). Make the mock fail once to check the scan still goes through.
- To see whether the phone played it, not guess: `adb shell dumpsys vibrator_manager` lists recent vibrations by usage with the package (`Usage=TOUCH ... opPkg: <app id>`). A haptic the device drops leaves no entry. Fire each kind from the running debug app (VM service `evaluate` in a library that imports `flutter/services.dart`) and compare. Do not blame Mute mode before this check: on the phone above, the entries were missing in Sound mode too.
- Fire it right before closing the page, not on every detection.

## Close once

`onDetect` fires many times a second while the code is in view. Set a `done` flag before `Navigator.pop(text)` and ignore later calls, or the page pops twice and closes what is under it (verified: a test camera that reports twice).

## Layout (verified on Android)

```
┌───────────────────────┐
│ ✕  Scan Code          │  clear app bar, white
│░░░░░░░░░░░░░░░░░░░░░░░│
│░░░┌───────────────┐░░░│  dim outside, rounded frame
│░░░│    camera     │░░░│
│░░░└───────────────┘░░░│
│░░ Point the camera  ░░│  hint under the frame
│░░░░░░░░ (torch) ░░░░░░│
└───────────────────────┘
```

- `Scaffold(backgroundColor: Colors.black, extendBodyBehindAppBar: true)` with an `AppBar` that is transparent (`backgroundColor` and `surfaceTintColor`), white foreground, `systemOverlayStyle: SystemUiOverlayStyle.light`. The camera then runs edge to edge.
- One function gives the frame from the available size, for example `side = min(min(width * 0.7, 280), height / 2)` centered. Use it in **both** places, each inside a `LayoutBuilder` of the same full-size body:
  - the scanner: `MobileScanner(scanWindow: frame)` so only codes inside the frame are read (no wrong code from the edge of the picture), plus `ScanWindowOverlay(controller:, scanWindow: frame, borderRadius:, color: black 60%)` in a `Stack(fit: StackFit.expand)`. The overlay is built into `mobile_scanner`; it paints nothing until the camera runs.
  - the page: the hint in a `Positioned(top: frame.bottom + 24)`, white with a soft shadow.
- Flashlight: a `ValueListenableBuilder` on the controller. Hide it while `!value.isRunning` or `value.torchState == TorchState.unavailable` (no flash, or front camera). `controller.toggleTorch()`; `isSelected: torchState == TorchState.on` with a filled white style when on. Give it `shape: const CircleBorder()` explicitly: an app theme's `IconButton` shape (rounded square) otherwise wins (seen on device).
- Landscape (iPhone allows it by default, Android unless locked): under the frame there is room for the hint only. On an 852x393 screen the frame is 196 tall and a bottom button lands on the hint. Put the button at the side when `maxWidth > maxHeight` (`Alignment.centerRight`, `SafeArea(minimum: right 32)`), and wrap the hint in `IgnorePointer` so a `Text` over a button never takes its tap. Worked out from the sizes, not run in landscape.
- `errorBuilder`: dark background and white text on this page. The app's light surface color there leaves the white close button invisible in a light theme.

## Wiring

- Keep the camera widget (it owns its `MobileScannerController` and disposes it) separate from the page, and pass it as a builder `Widget Function(BuildContext, ValueChanged<String> onScanned)` from a provider. Tests replace it with a button that calls `onScanned`; the real camera needs a device.
- Show the scan button only where there is a camera worth holding up: Android and iOS. Check `!kIsWeb` before `Platform.isX`.
- Put the result into the input like a paste (at the cursor) unless the screen expects one kind of code; let the app's normal kind detection decide what it is (link, Wi-Fi, text). See `wifi-qr-code` for Wi-Fi texts.

## Not worth it

- An animated scan line: decoration that costs battery and does not scan faster.
- Corner-bracket frames: need a custom painter; the rounded `ScanWindowOverlay` is enough.
