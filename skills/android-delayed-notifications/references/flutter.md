# Flutter: flutter_local_notifications

Verified against `flutter_local_notifications` 22.3.1. Re-check the plugin source in `~/.pub-cache/hosted/pub.dev/flutter_local_notifications-<version>/android/src/main/java/com/dexterous/flutterlocalnotifications/FlutterLocalNotificationsPlugin.java` before relying on the notes below.

## What the plugin does

- `AndroidScheduleMode.inexactAllowWhileIdle` uses `setAndAllowWhileIdle` (batched by Doze, can be hours late).
- `AndroidScheduleMode.exactAllowWhileIdle` uses `setExactAndAllowWhileIdle`, but first calls `checkCanScheduleExactAlarms`, which **throws `ExactAlarmPermissionException`** on Android 12+ without access. It does not fall back by itself.
- `canScheduleExactNotifications()` returns `true` below Android 12.
- `requestExactAlarmsPermission()` opens `ACTION_REQUEST_SCHEDULE_EXACT_ALARM` for the app and **completes when the user comes back** (`onActivityResult`), with the new state. It returns `true` immediately when access is already granted, without UI.
- Repeating reminders (`matchDateTimeComponents`) are re-armed by the plugin's receiver with the mode stored at schedule time. An inexact reminder stays inexact until the app reschedules it.
- If access is revoked, the receiver and boot reschedule catch `ExactAlarmPermissionException` and **remove the reminder from the cache**. Only an app-side reschedule brings it back.

## Recipe

### 1. Manifest

```xml
<uses-permission android:name="android.permission.SCHEDULE_EXACT_ALARM" />
```

Keep the plugin receivers (`ScheduledNotificationReceiver`, `ScheduledNotificationBootReceiver`) and `RECEIVE_BOOT_COMPLETED`.

### 2. Service

```dart
AndroidFlutterLocalNotificationsPlugin? get _androidPlugin => _plugin
    .resolvePlatformSpecificImplementation<
      AndroidFlutterLocalNotificationsPlugin
    >();

bool _exactAlarmsRequested = false;

@override
Future<bool> requestPermission() async {
  await initialize();
  if (defaultTargetPlatform == TargetPlatform.android) {
    final android = _androidPlugin;
    final granted = await android?.requestNotificationsPermission() ?? true;
    if (granted && android != null) {
      await _requestExactAlarms(android);
    }
    return granted;
  }
  // iOS / macOS unchanged.
}

/// Without exact alarms Android may hold the reminder back for hours.
/// Declining keeps the reminder, just less punctual. Asks at most once per
/// launch so changing the time does not reopen the settings page.
Future<void> _requestExactAlarms(
  AndroidFlutterLocalNotificationsPlugin android,
) async {
  if (_exactAlarmsRequested) {
    return;
  }
  _exactAlarmsRequested = true;
  try {
    await android.requestExactAlarmsPermission();
  } on Object catch (error, stackTrace) {
    logError('LocalNotificationService', error, stackTrace);
  }
}

Future<void> scheduleDailyReminder({required String time}) async {
  // ...compute scheduledDate...
  // Exact mode throws without the permission, so fall back to inexact.
  final canScheduleExact =
      await _androidPlugin?.canScheduleExactNotifications() ?? false;
  await _plugin.zonedSchedule(
    // ...id, title, body, scheduledDate, details...
    androidScheduleMode: canScheduleExact
        ? AndroidScheduleMode.exactAllowWhileIdle
        : AndroidScheduleMode.inexactAllowWhileIdle,
    matchDateTimeComponents: DateTimeComponents.time,
  );
}
```

`_androidPlugin` is `null` on iOS, macOS, web, Windows and Linux, so `canScheduleExact` is `false` there and `androidScheduleMode` is ignored.

### 3. Call order

In the "enable reminder" action (cubit, bloc, provider):

1. `requestPermission()` (notification permission, then exact access, awaited).
2. `scheduleDailyReminder()`: reads the fresh access state, so it picks exact right after the user grants it.
3. Save the setting.

On app start, reschedule when the reminder is enabled. This upgrades old inexact reminders after a grant and restores reminders dropped by a revoke.

### 4. Notifications turned off in the device settings

The user can turn the app's notifications off in the system settings after enabling the reminder. The in-app switch still says on, and nothing arrives. Read the state again whenever the app resumes and when the reminder screen opens. Do not ask, only read:

```dart
Future<bool> isPermissionGranted() async {
  if (defaultTargetPlatform == TargetPlatform.android) {
    return await _androidPlugin?.areNotificationsEnabled() ?? true;
  }
  if (defaultTargetPlatform == TargetPlatform.iOS) {
    final options = await _plugin
        .resolvePlatformSpecificImplementation<
          IOSFlutterLocalNotificationsPlugin
        >()
        ?.checkPermissions();
    return options?.isEnabled ?? true;
  }
  return true;
}
```

- When the reminder is on and this returns false, show a blocked state (a short label on the settings row, a row on the reminder screen that opens the notification settings) instead of the reminder time.
- Treat a failed check as allowed, so the app never warns by mistake.
- Use a counter on overlapping reads (open plus resume), so an older read that finishes last does not overwrite a newer one.
- iOS `checkPermissions()` reports false while the permission was never asked. Only show the blocked state for a reminder that is on, which implies it was granted once.
- Checked against flutter_local_notifications 22.3.3 source and widget tests (11/2026). Not yet verified on a device.

## Pitfalls

- Do not hardcode `exactAllowWhileIdle`: it crashes the schedule call on Android 14+ until the user grants access.
- `alarmClock` mode is the most reliable on OEM ROMs but shows an alarm icon in the status bar and also needs exact access. Use it only for real alarm features.
- Wrap the exact request in try/catch: the plugin fails with "permission request in progress" if another permission request is still open.
- Tests usually mock `NotificationService`, so they do not cover this file. Verify with analyzer plus a device test.
