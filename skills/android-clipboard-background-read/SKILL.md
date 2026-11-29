---
name: android-clipboard-background-read
description: What an Android app can and cannot do with the clipboard while it is in the background (Android 10 and later), and the one legal way to see copies made in other apps there - the app's own keyboard set as the default one. Covers the focus rule, the default input method exception, OnPrimaryClipChangedListener in the background, sending copies from a Flutter app while hidden, and how to explain the limit to users. Use when a user asks "sync clipboard in the background on Android", "the app must be open to save copies", "clipboard listener does not fire in background", or "read clipboard from a service".
---

# Android clipboard in the background

Checked 2026-11-29 on a Samsung Galaxy A22 (Android 13, debug build), with a Flutter 3.50.1 app and a plugin of its own. **Not verified yet**: Android 14 to 16, other vendors, release builds.

## The rule

From Android 10, `ClipboardManager.getPrimaryClip`, `getPrimaryClipDescription` and `OnPrimaryClipChangedListener` work only for:

- the app whose window has focus, and
- the app whose input method (keyboard) is the current default one. The system checks the package, so every part of that app (activities, plugins, other engines in the same process) gets access, not only the `InputMethodService`.

Everyone else gets `null`, and listeners are simply not called. A foreground service, a notification, an overlay (`FLAG_NOT_FOCUSABLE`) or a Quick Settings tile does not count. `READ_LOGS` tricks and Accessibility services are not acceptable for a store app.

## What works

1. **Read on focus.** Read the clipboard when the app shows again (`AppLifecycleListener.onShow` or `onResume`). Users see "copy, open the app, it is there" and may think it is automatic.
2. **One-tap send without the app.** A see-through activity that takes focus, reads, sends through a short foreground service and finishes. Launch it from a notification action, a widget, a tile or a floating bubble.
3. **The app's own keyboard as the default one.** Then the whole app package may read the clipboard in the background, with the keyboard hidden too:
   - Register `OnPrimaryClipChangedListener` in the plugin and stream an event per change (no data, so no paste toast). Read on each event.
   - Listen only while the app is hidden: in the foreground a timer or the focus read already covers it. Android does not call the listener for other default keyboards, so it costs nothing then.
   - The app's engine must still be alive. After a swipe from Recents the Dart side is gone; the `InputMethodService` itself could send then (not built or checked yet).
   - Many copies fire the listener twice. Compare a change count (`ClipDescription.timestamp`) or the text before sending.

## Spike to check a device

```kotlin
// Temporary, in the InputMethodService.onCreate
val cm = getSystemService(ClipboardManager::class.java)
cm?.addPrimaryClipChangedListener {
    val text = runCatching { cm.primaryClip?.getItemAt(0)?.text }.getOrNull()
    Log.i("SPIKE", "clip changed, shown=$isInputViewShown text=${text?.take(20)}")
}
```

```bash
adb shell ime enable <package>/.<KeyboardService>
adb shell ime set <package>/.<KeyboardService>
# copy in another app with the keyboard hidden, then
adb logcat -s SPIKE
adb shell ime set <previous default from: settings get secure default_input_method>
```

Result on the A22: the event and the text arrived with the keyboard shown and hidden, with the app in the background.

## A pause the user can reach outside the app

When copies sync on their own, users ask to pause it for privacy. Make the pause reachable where they are (the pinned notification) and save it natively, not only in Dart state:

- One `SharedPreferences` flag in the plugin, with a listener list. The notification's Pause and Resume actions set it; an `EventChannel` streams changes to every Flutter engine.
- The UI engine reads it at start (a relaunch stays paused), writes it on its own pause, and follows changes; skip the write-back when the state already matches, or the two sides loop.
- A push handler in a background engine checks it and shows nothing while paused.
- Clear it on sign-out, so the next account starts syncing.

## Words for users

Keep it to what they can do: "Android only lets the app in front read the clipboard. Send it in one tap from the notification, or use our keyboard to send copies anytime."
