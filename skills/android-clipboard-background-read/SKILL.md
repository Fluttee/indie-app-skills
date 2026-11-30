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
   - The app's engine must still be alive for the Dart side to send. After a swipe from Recents it is gone, but the default keyboard's `InputMethodService` is bound again and keeps its own `OnPrimaryClipChangedListener`: send from there when no app engine is attached (a short foreground service, a quiet low-importance channel so each copy is not a heads-up). Built 2026-12-01; **not verified on a device yet**, including whether Android 12+ lets an IME start a foreground service from that callback. Check the start's result: mark the clip seen only once sent or skipped, so a refused start leaves the copy for the app.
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

## One rule for resume and cold start

Reading on focus (way 1) sends a copy made while away on a warm resume. A cold start usually drops what is on the clipboard (it may be old or a password). So the same copy is sent or not depending on whether Android killed the process, and users cannot tell which. Users read that as "unreliable" and "no privacy".

- Do not auto-send what the first read after being away finds. Offer it in the app instead (a snackbar "Copied while away, not sent: <preview>" with Send), on resume and cold start alike. Send sends the copy shown, not what the clipboard holds by then.
- Save the clip last seen natively (`ClipDescription.timestamp`, in `SharedPreferences`) after each read. A cold start offers the clip only when its timestamp differs, so an old clip is not offered at every launch. With nothing saved yet, offer nothing.
- Track "away" with a counter of hides: a read that began before a hide must not clear it.
- Leave out private (`EXTRA_IS_SENSITIVE`) clips, the app's own writes and repeats of the last one sent. While sync is paused, keep it locally instead.
- Show whether copies send on their own where the user looks while away: a line on the pinned notification ("Auto-send on" only with the app's keyboard as the default and auto-send on, else "Auto-send off"). Watch the default keyboard with a `ContentObserver` on `Settings.Secure.DEFAULT_INPUT_METHOD`.

Built 2026-12-01, unit tested; not yet checked on a device.

## A pause the user can reach outside the app

When copies sync on their own, users ask to pause it for privacy. Make the pause reachable where they are (the pinned notification) and save it natively, not only in Dart state:

- One `SharedPreferences` flag in the plugin, with a listener list. The notification's Pause and Resume actions set it; an `EventChannel` streams changes to every Flutter engine.
- The UI engine reads it at start (a relaunch stays paused), writes it on its own pause, and follows changes; skip the write-back when the state already matches, or the two sides loop.
- A push handler in a background engine checks it and shows nothing while paused.
- Clear it on sign-out, so the next account starts syncing.

## Words for users

Keep it to what they can do: "Android only lets the app in front read the clipboard. Send it in one tap from the notification, or use our keyboard to send copies anytime."
