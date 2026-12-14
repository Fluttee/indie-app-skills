---
name: flutter-android-haptics
description: Flutter's HapticFeedback (selectionClick, lightImpact, mediumImpact, heavyImpact) plays nothing on many cheap Android phones, while tests and iOS look fine. Use when adding a tick, tap or answer vibration to a Flutter app, when a user reports "it does not vibrate on Android", when picking between HapticFeedback, haptic_feedback and vibration, or when a vibration setting shows on an iPad or tablet that has no motor.
---

# Haptics that really play on Android

Checked on 2026-12-04 with Flutter 3.50.1 on a budget Samsung phone (Android 13, One UI), and in each package's Android source: `haptic_feedback` 0.8.0, `vibration` 3.2.1.

## What happens

- Flutter's `HapticFeedback.*` calls go to `View.performHapticFeedback(<constant>)` on Android:
  - `selectionClick` → `CLOCK_TICK`
  - `lightImpact` → `VIRTUAL_KEY`
  - `mediumImpact` → `KEYBOARD_TAP`
  - `heavyImpact` → `CONTEXT_CLICK`
  - `vibrate()` → `LONG_PRESS`
- The phone plays each constant as a predefined vibrator effect. A motor that reports no supported effects (`mSupportedEffects=[]`, no amplitude control) plays nothing for the first four:
  - No error is raised and nothing is logged.
  - Only `vibrate()` played on the checked phone, as a 45 ms buzz.
- The phone's system touch vibration was on, and other apps' touch haptics played. The problem is the call, not the settings.
- Widget tests that mock `SystemChannels.platform` and expect `HapticFeedbackType.selectionClick` still pass. They prove the call is made, not that anything vibrates.
- iOS plays all of them, so the bug shows only on some Android phones.

## What plays everywhere

| Call | Checked budget Android phone |
|---|---|
| `HapticFeedback.selectionClick / lightImpact / mediumImpact / heavyImpact` | nothing |
| `HapticFeedback.vibrate()` | 45 ms, usage TOUCH |
| `Haptics.vibrate(HapticsType.selection)` (`haptic_feedback`) | 41 ms waveform, full strength (no amplitude control) |
| `Vibration.vibrate(duration: 30, amplitude: 85)` (`vibration`) | 32 ms, usage ALARM |

Pick:

- **A short tick on Android:** use `vibration` with a duration of about 30 ms. Shorter pulses may not spin up a cheap motor.
  - The amplitude only matters on motors that support it.
  - Its usage is ALARM, so it ignores the phone's touch vibration setting. Give the app its own switch.
- **Several strength levels:** vary the duration as well as the amplitude, because motors without amplitude control ignore the amplitude. For example 30/45/70 ms at 85/170/255.
- **iOS:** keep `HapticFeedback.selectionClick()` or the impact calls. They map to the system feedback generators.
- **`haptic_feedback`'s default path:** it also plays on such phones. It uses primitives on API 30+ when supported, otherwise a waveform. With `useAndroidHapticConstants: true` it goes back to `performHapticFeedback` and has the same silence.

```dart
Future<void> performTick() async {
  if (defaultTargetPlatform == TargetPlatform.android) {
    try {
      await Vibration.vibrate(duration: 30, amplitude: 85);
      return;
    } on Object {
      // Falls back to the system haptic.
    }
  }
  try {
    await HapticFeedback.selectionClick();
  } on Object {
    // Best effort, never break the caller.
  }
}
```

One helper for every haptic in the app keeps a new feature from calling `HapticFeedback` directly again.

## Hide vibration settings on devices without a motor

iPads, most Android tablets, web and desktop cannot vibrate. A Vibration switch there does nothing, and owners notice it (reported on an iPad, 2026-12-14). Checked in `haptic_feedback` 0.9.0+2 source:

- `Haptics.canVibrate()`: iOS returns `CHHapticEngine.capabilitiesForHardware().supportsHaptics`, Android `Vibrator.hasVibrator()`, other platforms `false`.
- It checks hardware, not the user's settings.
- Trade-off: iPhone 7 has a Taptic Engine but `supportsHaptics` is false (Core Haptics needs iPhone 8 or later), so its switch is hidden too. The iOS simulator also reports false, so the row is missing in simulator captures.

Pattern:

1. Ask once at app start, with a short timeout. On any error keep `true`, so a working motor is never hidden.
2. Keep the answer next to the settings (a field on the settings controller, or a top-level getter with a test setter).
3. Hide every vibration control (switch, strength picker) when it is `false`, and skip the vibrate calls in the one haptics helper.

```dart
static Future<bool> askDeviceCanVibrate() async {
  try {
    return await Haptics.canVibrate().timeout(const Duration(seconds: 2));
  } on Object {
    return true; // Cannot tell: keep the setting.
  }
}
```

- **Do not call it from code that widget tests run.** A `load()` that called `Haptics.canVibrate()` by default made the whole suite hang inside `testWidgets` (no plugin, the call never returned under the fake clock; seen 2026-12-14, Flutter 3.50). Pass the check in from the app's start-up code and default to `true` elsewhere, or give tests a setter.
- Test: pump Settings with the check returning `false` and expect no Vibration row.

## Check it on a device, not in tests

With the app running on the phone:

```bash
adb shell dumpsys vibrator_manager | grep <application id>
```

- Each played vibration is listed with its time, length, `status` and `Usage`. A tap that left no line did not vibrate.
- The `VibratorInfo` line shows `mCapabilities` and `mSupportedEffects`. An empty list means `performHapticFeedback` constants will be silent.
- To try each call without building UI, evaluate it in the running debug app through the VM service. See the `flutter-vm-drive` skill: evaluate in the library that defines the call, for example `package:flutter/src/services/haptic_feedback.dart`.

Not verified yet: phones with rich haptics (Pixel, Galaxy S) were not checked in this run. They are expected to play the `HapticFeedback` constants.
