---
name: android-floating-overlay
description: Build a floating bubble or bar that shows over other apps on Android (chat-head style quick actions) with SYSTEM_ALERT_WINDOW and WindowManager, held by a foreground service. Covers choosing a package versus native Kotlin in a Flutter app, the overlay permission flow (including Samsung's page), drag, snap to edge, a drop-to-dismiss target, the service and its notification, and layout pitfalls. Use when a user asks for a "floating button", "bubble", "chat head", "overlay over other apps" or "Display over other apps" on Android.
---

# Android floating overlay

A small window over other apps, added with `WindowManager.addView` and a `TYPE_APPLICATION_OVERLAY` window. It needs the "Display over other apps" permission (`SYSTEM_ALERT_WINDOW`), which the user grants on a system page, and a foreground service to keep the process alive while it shows.

Checked on 2026-11-06 with a Flutter app, native Kotlin overlay, on a Samsung Galaxy A22 5G (One UI, Android 13). Items marked **not verified** were not tried on a device.

## Activation triggers

- "Floating bubble / button / bar over other apps", "chat head", "quick action that stays on screen".
- `SYSTEM_ALERT_WINDOW`, `canDrawOverlays`, `TYPE_APPLICATION_OVERLAY` questions.

Not for: Android's notification Bubbles API (`BubbleMetadata`, conversation notifications only), or picture-in-picture.

## 1. Package or native

Check the project's dependencies first. For Flutter, as of 2026-11-06:

| Package | Trade-off |
|---|---|
| `flutter_overlay_window`, `system_alert_window` | Draw the overlay with a second Flutter engine: more memory and start time, and plugin state is not shared with the app's engine |
| `dash_bubble`, `floating-bubble-view` (Android library) | No releases since 2023 and 2024; no foreground service type for Android 14 |

For a few native buttons, Kotlin with `WindowManager` is about 350 lines and was the choice made. Recheck the packages before deciding; this table ages.

## 2. Permission flow

- Declare `<uses-permission android:name="android.permission.SYSTEM_ALERT_WINDOW" />`.
- Check with `Settings.canDrawOverlays(context)`.
- Ask with `Intent(Settings.ACTION_MANAGE_OVERLAY_PERMISSION, Uri.parse("package:$packageName"))`, plus `FLAG_ACTIVITY_NEW_TASK` from a non-activity context.
- There is no result callback. Save a timestamp when you open the page, check again when the app resumes, and turn the feature on if it is now allowed within a short window (10 minutes was used). Clear the timestamp once it acts.
- In Flutter, re-read a native-backed switch on resume with `AppLifecycleListener(onResume: ...)`.
- **Samsung (Android 13, verified):** the page opens the full "Appear on top" list, not the app's own entry. The user has to find the app in the list.
- The user can take the permission back at any time: check it on each start and turn the switch off when it is gone.

## 3. The system's own notification

While an overlay shows, Android posts "<App> is displaying over other apps" from the `android` package (`AlertWindowNotification`, its own channel). Verified on Samsung, Android 13. The app cannot remove it. Count it when deciding how many notifications the feature adds.

## 4. Foreground service and its notification

- Hold the overlay in a foreground service. Type `specialUse` with the `PROPERTY_SPECIAL_USE_FGS_SUBTYPE` property describing what the user turned on (Play reviews this text).
- Call `startForeground` on every `onStartCommand`, even one that then calls `stopSelf`, or Android crashes the app for a service started with `startForegroundService`.
- If one service holds the overlay and another feature (for example a pinned notification), give the overlay-only notification **its own channel**. If both share a channel and the app checks that channel's importance to decide whether the other feature can run, a user who mutes the overlay's notification silently turns off the other feature. One notification ID can move between channels with `notify` (verified).
- Offer a Hide action in that notification so the overlay can be turned off without opening the app.
- Restart after an app update with a `MY_PACKAGE_REPLACED` receiver (verified) and after reboot with `BOOT_COMPLETED`.
- After the system kills the process, a `START_STICKY` restart comes from the background, and Android 12+ refuses `startForeground` there (`ForegroundServiceStartNotAllowedException`): the overlay and its notification stay gone until the app opens. Verified 2026-11-19 on Android 13 (Samsung). Catch it and `stopSelf`, or the app crashes.
- Android lists "the user turned off battery optimization for the app" as an exemption from that limit. So, while the feature is on and `PowerManager.isIgnoringBatteryOptimizations` is false, show a row that opens the app's page, `Settings.ACTION_APPLICATION_DETAILS_SETTINGS` with `package:<id>` (fall back to `ACTION_IGNORE_BATTERY_OPTIMIZATION_SETTINGS` on `RuntimeException`), with a hint like "In battery settings, choose Unrestricted" (the one label both phones share), and re-read it on resume. Choosing Unrestricted puts the app in `dumpsys deviceidle whitelist` as `user,<package>`; Optimized takes it out (verified on Pixel 7a, Android 16, 2026-11-26). Built 2026-11-26. **Not verified on a device yet** that the restart then succeeds.
- Testing the restart: `adb shell am crash <package>` does not reproduce a system kill. On Android 13 (Samsung, 2026-11-26) the crashed service restarted in the foreground even without the exemption, as the service record keeps the start allowance it had. `run-as <package> kill` is denied (SELinux) and `am kill` skips a foreground service process. Only a real low-memory kill shows the refusal.
- Do not use `ACTION_REQUEST_IGNORE_BATTERY_OPTIMIZATIONS` (the in-place dialog) unless the app fits Play's allowed uses: it needs `REQUEST_IGNORE_BATTERY_OPTIMIZATIONS`, which Play restricts. The list screen needs no permission, but on Samsung (One UI, Android 13, checked 2026-11-26) it opens filtered to the apps already not optimized, without the app, so the user must switch the filter to All and search. The app's page has Battery > Unrestricted / Optimized / Restricted on Samsung (two taps), and App battery usage > Allow background usage > Unrestricted on Pixel (Android 16, three taps; the switch there is on for Optimized too, so it does not mean exempt). On Xiaomi (HyperOS 1.0, Android 13) the intent opens the maker's own app page (`com.miui.securitycenter`), with Battery > Unrestricted / Battery saver (recommended) / Close after 10 minutes / Restrict: two taps, and Unrestricted there also adds the app to `deviceidle whitelist` (verified 2026-11-26).
- OEM killers (Xiaomi Autostart, Samsung Sleeping apps) have no API to check; see the `android-delayed-notifications` skill.

## 5. Window and layout pitfalls

- `TYPE_APPLICATION_OVERLAY` is API 26+. With minSdk below 26, use `TYPE_PHONE` there (deprecated) or lint reports `InlinedApi`.
- Flags `FLAG_NOT_FOCUSABLE` so the app below keeps the keyboard; `PixelFormat.TRANSLUCENT`; gravity `TOP or START` so `x` and `y` are from the top left.
- `inflate(layout, null)` drops the root's `layout_width` and `layout_height` (lint `InflateParams`). The window is `WRAP_CONTENT`, so set sizes on children or with padding, not on the root.
- A child scaled up (for example a target that grows when the bubble is near) is clipped by the window size and by the parent's padding area. Wrap it in a container with padding for the growth and `android:clipToPadding="false"`, and scale the inner view.
- Overlays do not show over the lock screen.
- Recreate the window on configuration changes (rotation, dark mode) from the service's `onConfigurationChanged`.

## 6. Drag, snap and dismiss

- One `OnTouchListener` on each button: a move past `ViewConfiguration.scaledTouchSlop` drags, anything less is a tap (`performClick`, plus haptic).
- Move with `params.x/y = start + (rawX/rawY delta)` and `updateViewLayout`.
- On release, snap to the nearer side with a short `ValueAnimator` on `params.x`. Keep a small gap from the screen edge (8dp was used): the bar looks floating, and it stays off the edge where the back gesture starts.
- Save the side and the height as a share of the movable height, so it survives rotation and different screens.
- Movable area on Android 11+: `currentWindowMetrics.bounds` minus `getInsetsIgnoringVisibility(systemBars())`.
- Drop-to-dismiss: while dragging, add a second overlay window at the bottom center with `FLAG_NOT_TOUCHABLE`; when the bar's middle is within a radius of it, scale it up and buzz; release there turns the feature off.

## 7. Starting activities from the overlay

An app with a visible overlay window is exempt from Android's background activity start limits, so a tap can call `context.startActivity` directly with `FLAG_ACTIVITY_NEW_TASK`. **Not verified on a device** for an activity start (the copy-to-clipboard action, which starts no activity, was). Test on Android 14+ before relying on it.

## 8. A panel beside the bubble (chat-head list)

A list that opens from the bubble, like a messenger chat head. Verified 2026-11-29 on Samsung Galaxy A22 5G (One UI, Android 13).

- Show it as a second overlay window with `FLAG_NOT_FOCUSABLE or FLAG_WATCH_OUTSIDE_TOUCH`. Wrap the content in a `FrameLayout` that overrides `dispatchTouchEvent` and closes on `MotionEvent.ACTION_OUTSIDE`, like a menu.
- Tapping the bubble while the panel is open sends `ACTION_OUTSIDE` first (the panel closes), then the bubble's own click, which would open it again. Save the uptime when the panel closed and the `eventTime` of the bubble's `ACTION_DOWN`; in the click, skip the open when the close came after that DOWN (and within about 1 s).
- Place it on the side away from the edge the bubble sits on, its width within the screen minus the bubble and gaps, its list height a share of the screen (45% clamped to 160 to 400 dp was used), and its `y` clamped so the bottom stays on screen.
- Both overlay windows draw above the soft keyboard, so the panel can cover it.
- Not focusable means no text field in the panel (no search). Making it focusable would take the keyboard from the app below.
- Load the rows off the main thread and drop a stale read with a counter; remove store listeners and shut the worker down on close.

### Paste into the field below, without an AccessibilityService

Only possible when the app's own `InputMethodService` is the current keyboard:

- In the service, keep `WeakReference(this)` in a companion from `onStartInputView` (skip password fields), clear it in `onFinishInputView` and `onDestroy`.
- From the panel: copy to the clipboard first, then `shown?.get()?.currentInputConnection?.commitText(text, 1)`. Verified: the text landed in Chrome's address bar.
- Images: `InputConnectionCompat.commitContent` with a content URI the target can read. **Not verified on a device.**
- With another keyboard, only the copy happens; the user pastes by hand.

## Details

- `references/kotlin.md`: the window parameters, the touch listener, the snap code, and the panel's outside close and reopen guard.
