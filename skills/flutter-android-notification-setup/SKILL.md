---
name: flutter-android-notification-setup
description: Checklist for Flutter apps on Android that show notifications with flutter_local_notifications, alone or for FCM pushes (firebase_messaging). Covers the notification icon that release builds strip, the Android 13+ POST_NOTIFICATIONS runtime ask, one plugin init per isolate so taps are not lost, a cold-start tap that arrives twice, data-only pushes the app words itself, the firebase_messaging 17 token API deprecation, and action buttons that do nothing after the app is swiped away on Xiaomi. Also covers a daily reminder that needs no exact-alarm permission, desugaring and receivers for it, and the iOS and switch parts. Use when adding reminders or push to a Flutter Android app, when notifications work in debug but not in release, or when a tap on a notification does nothing.
---

# Flutter Android notification setup

Checked with flutter_local_notifications 23.0.2, firebase_messaging 17.0.1 and firebase_core 5.1.0 (2026-11-16). Re-check the package README and source in the pub cache when versions differ.

## 1. Keep the notification icon in release builds (verified)

Release builds shrink resources. An icon named only from Dart (`AndroidInitializationSettings('<icon_name>')`) is not referenced by Kotlin or XML, so it is removed. Notifications then fail silently in release while debug works.

Add `android/app/src/main/res/raw/keep.xml`:

```xml
<?xml version="1.0" encoding="utf-8"?>
<resources xmlns:tools="http://schemas.android.com/tools"
    tools:keep="@drawable/<icon_name>" />
```

Check the built bundle: `unzip -l build/app/outputs/bundle/release/app-release.aab | rg <icon_name>`. It must list `base/res/drawable/<icon_name>.xml` (or `.png`). Do the same for a custom sound in `res/raw`.

## 2. Ask for POST_NOTIFICATIONS on Android 13+ (verified in code)

Both plugins' manifests declare the permission, so the merged manifest has it. The runtime ask is still the app's job: `AndroidFlutterLocalNotificationsPlugin.requestNotificationsPermission()`.

If the only ask sits behind an optional feature (for example "turn on reminders"), pushes never show for users who skip it. Ask where the notifications start to matter (for push: after the token is saved), check `areNotificationsEnabled()` first, and remember that you asked so a refusal is not asked again on every start.

## 3. One plugin init per isolate (verified in code)

`FlutterLocalNotificationsPlugin.initialize` keeps only the last `onDidReceiveNotificationResponse`. If reminders and pushes each call `initialize`, one of them loses its tap callback. Share one static plugin and a memoized `ready()` future, and expose taps as a broadcast stream. Reset the memo when `initialize` throws so a later call can retry (see section 7).

A notification that launched the app comes from `getNotificationAppLaunchDetails()`, which stays true for the whole process. Wait for the first frame (`SchedulerBinding.instance.endOfFrame`) before navigating.

The same cold-start tap can ALSO arrive through `onDidReceiveNotificationResponse`, about a second before or after the launch details are read (verified 2026-11-16, Samsung Android 13, flutter_local_notifications 23.0.2; it happened on some runs, not all). A "read launch details once" flag does not stop this: the page opens twice. Put an id in the payload and keep a process-wide set of opened ids; both paths skip an id already in the set.

## 4. Data-only FCM pushes worded by the app

Send `message.data` only (no `notification` block), `android.priority: HIGH`. The app writes the title and body in the user's language with the same strings as its in-app list, both in `FirebaseMessaging.onMessage` (foreground) and in the background handler (a top-level `@pragma('vm:entry-point')` function that sets up locale data such as `initializeDateFormatting` itself). Store the signed-in user id in prefs (`SharedPreferencesAsync`, so the background isolate reads fresh values) and drop messages for another user.

Not verified yet: delivery while the app is swiped away when Firebase is started only from Dart `FirebaseOptions` (no `google-services.json`). If it fails, call `Firebase.initializeApp(options:)` in the background handler too.

## 5. firebase_messaging 17 token APIs

`getToken`, `onTokenRefresh` and `deleteToken` are deprecated in favor of Firebase Installation IDs (`register()`, `onRegistered`, `unregister()`). FID mode is opt-in through an Android manifest flag, and FCM HTTP v1 then targets an `fid` field instead of `token`. The token APIs still work (checked 2026-11-16); keep them with `// ignore: deprecated_member_use` and plan the move server and app together. Source: [Best practices for FCM registration management](https://firebase.google.com/docs/cloud-messaging/manage-tokens).

## 6. Action buttons after the app is swiped away (Xiaomi)

Checked 2026-11-22 on Xiaomi HyperOS 1.0 (Android 13) with flutter_local_notifications 22.3.3.

An action with `showsUserInterface: false` (for example a "Copy" button) goes to the plugin's `ActionBroadcastReceiver`. It cancels the notification natively, then starts a background FlutterEngine to run the `@pragma('vm:entry-point')` callback, without `goAsync()`.

- Verified: with the app swiped away, the notification closed but the Dart callback never ran. Logcat showed the cold-started process frozen by the system's power manager or killed by `lowmemorykiller` before Dart started. The same button worked on Samsung.
- So build that notification natively (a method channel in a local plugin, callable from the FCM background isolate) and point the action at your own component. The plugin gives no way to change its action's intent. `showsUserInterface: true` works but opens the app.
- Verified: a clipboard write from a native `BroadcastReceiver` is not enough on HyperOS. Its `WRITE_CLIPBOARD` app op is `foreground` (stock Android: `allow`), so a write from the background is dropped with no exception and no log line. The receiver runs, the notification closes, and the clipboard keeps the old clip. Check with `adb shell appops get <package> WRITE_CLIPBOARD`: a fresh `rejectTime` after the tap is the sign. Verified: while any foreground service of the app runs (for example a pinned notification), the write passes, so the bug looks flaky.
- Verified fix: point the action at an invisible activity with `PendingIntent.getActivity` (not a broadcast that starts one: Android 12+ blocks notification trampolines). Write the clipboard in `onResume`, cancel the notification, `finish()`. Declare it `exported="false"`, `excludeFromRecents`, `noHistory`, `taskAffinity=""` (so the app's main task does not come up), with a theme from `Theme.Translucent.NoTitleBar` plus `windowAnimationStyle @null`. Add `FLAG_ACTIVITY_NEW_TASK | FLAG_ACTIVITY_NO_ANIMATION` to the intent. Wrap the write in try/finally so the activity always finishes.
- Verified fix for a copy with no tap (auto-copy from a push with the app swiped away): gate on `AppOpsManager.unsafeCheckOpNoThrow("android:write_clipboard", myUid(), packageName)` (`checkOpNoThrow` below API 29). It returns the mode evaluated for the app's state: `allow` with a foreground service running, `ignore` in the background, so `MODE_IGNORED`/`MODE_ERRORED` means held back. When allowed, write at once. Otherwise start a foreground service of type `shortService` (declare it, plus the `FOREGROUND_SERVICE` permission) with `ContextCompat.startForegroundService`, call `startForeground` with the copy's own notification, write, `stopForeground(STOP_FOREGROUND_DETACH)`, then post the notification again with a "Copied" title (`setOnlyAlertOnce(true)` so it does not alert twice). A high-priority FCM message allows the background start (logcat: `Background started FGS: Allowed ... reasonCode:PUSH_MESSAGING, duration:20000`). If `startForegroundService` throws, show the copy with its Copy button.
  - Stop with `stopSelf(lastStartId)`, not `stopSelf()`: two pushes close together would lose the second start.
  - Retry the write a few times about 100 ms apart after `startForeground` in case the op updates late. Not verified whether that is needed: on the test device the first try passed.
  - Not verified: Android 14+ HyperOS, where the service really runs as a `shortService` (Android 13 runs it as a plain foreground service).
- Trade-offs: the tap collapses the shade, and a locked phone asks to unlock first.
- Verified on the same phone: a high-priority FCM data message still starts the app after a swipe from Recents with MIUI Autostart off, so an Autostart prompt is not needed for this.
- Use the notification id as the request code of each PendingIntent, with `FLAG_UPDATE_CURRENT | FLAG_IMMUTABLE`: intents that differ only in extras are one PendingIntent, and a newer notification's text would replace an older one's.

## 7. Daily reminder without exact alarms

Checked 2026-11-30 with flutter_local_notifications 22.3.x, flutter_timezone 4.1.1 and timezone 0.11. For a punctual reminder with exact access, see `android-delayed-notifications`.

```dart
await plugin.zonedSchedule(
  id, title, body, scheduledDate, details,
  androidScheduleMode: AndroidScheduleMode.inexactAllowWhileIdle,
  matchDateTimeComponents: DateTimeComponents.time,
);
```

- `inexactAllowWhileIdle` needs no exact-alarm permission on Android 14+. The reminder can be late while the phone is in Doze.
- The plugin needs core library desugaring in `android/app/build.gradle.kts`: `isCoreLibraryDesugaringEnabled = true` in `compileOptions`, plus `coreLibraryDesugaring("com.android.tools:desugar_jdk_libs:2.1.4")`.
- Declare the plugin's `ScheduledNotificationReceiver` and `ScheduledNotificationBootReceiver` in the manifest, with `RECEIVE_BOOT_COMPLETED`, or the reminder is lost after a reboot.
- Re-sync the schedule at each launch: the time zone may have changed (read it with `flutter_timezone`, set `tz.setLocalLocation`).
- A lazily cached init future (`_ready ??= init()`) caches a failure forever. Reset the field to null in a `catchError` that rethrows, so the next call tries again:

```dart
Future<void> ready() => _ready ??= _init().catchError((Object e) {
  _ready = null;
  throw e;
});
```

## 8. iOS and the reminder switch

Checked 2026-11-30 (flutter_local_notifications 22.3.x).

- Ask for permission only when the user turns the reminder on: pass `requestAlertPermission: false`, `requestBadgePermission: false` and `requestSoundPermission: false` to `DarwinInitializationSettings`, then call the plugin's iOS `requestPermissions` from the switch.
- In `AppDelegate`, set `UNUserNotificationCenter.current().delegate = self`.
- Ignore a second tap on the switch while the system permission dialog is open (a busy flag).
- Treat a thrown permission request as refused: switch stays off.

## More

- FCM pushes end to end (auto-init off, foreground display, taps, tokens on a shared device, FCM v1 errors): [references/fcm-push.md](references/fcm-push.md)
