---
name: android-delayed-notifications
description: Diagnose and fix scheduled local notifications (reminders, daily alarms, sunrise or prayer alerts) that arrive late on Android, especially on Xiaomi, Redmi, POCO (MIUI/HyperOS), Samsung, Oppo, Vivo or Huawei, or only show up when the app is opened again. Covers exact alarm access (SCHEDULE_EXACT_ALARM), Doze, OEM battery killers, Google Play policy, and ready fixes for Flutter (flutter_local_notifications) and Expo/React Native (expo-notifications). Use when a user reports "notification is late", "reminder fires hours later", "notification only appears after opening the app", or asks about exact alarms on Android.
---

# Android delayed notifications

Scheduled local notifications that arrive minutes to hours late, often only when the user opens the app, are almost always scheduled as **inexact alarms**. Android Doze and OEM battery savers batch inexact alarms while the screen is off, and the batch flushes when the device wakes (opening the app wakes it).

This skill finds the cause in the codebase, applies the smallest fix, and keeps the reminder working when the user declines extra access.

## Activation triggers

- "Notifications are late / delayed by hours", "the reminder only shows when I open the app".
- Reports from Xiaomi, Redmi, POCO, Samsung, Oppo, Vivo, Huawei devices.
- Questions about `SCHEDULE_EXACT_ALARM`, `USE_EXACT_ALARM`, Doze, "Alarms & reminders".

Not for: push notifications from a server (see "Push is late too" below), or iOS delivery issues.

## Required inputs

Ask only for what the codebase cannot answer:

1. Local (scheduled in the app) or push (sent by a server)? A reminder at a fixed time set by the user is local.
2. Device brand and Android version, if known.
3. How important the notification is to the product. Core (alarm, medication, prayer time) or secondary (study reminder, streak nudge). This decides how hard to push the user for access.

## Artifacts read

- Android manifest: `android/app/src/main/AndroidManifest.xml` (Flutter, bare RN) or `app.json` / `app.config.*` `android.permissions` (Expo).
- The scheduling code: search for `zonedSchedule`, `AndroidScheduleMode`, `scheduleNotificationAsync`, `AlarmManager`, `setExact`, `setAndAllowWhileIdle`.
- The notification library's Android source in the dependency cache, to confirm how it picks exact vs inexact. Do not rely on memory; versions differ.
- Every caller that schedules or reschedules (app start, settings toggle, boot receiver).

## Workflow

### 1. Confirm the cause

Check, in order:

| Check | Bad sign |
|---|---|
| Schedule mode | Hardcoded inexact (`inexactAllowWhileIdle`, `setAndAllowWhileIdle`, `alarmManager.set`) |
| Manifest | No `SCHEDULE_EXACT_ALARM` (and no `USE_EXACT_ALARM`) |
| Library fallback | Library silently falls back to inexact when access is missing (expo-notifications does) |
| Boot | No `RECEIVE_BOOT_COMPLETED` or boot receiver, reminders lost after reboot |

Separate from timing: a channel with importance below `DEFAULT` makes the notification silent or hidden, which users can also report as "it did not come". Check it, but it does not cause the delay.

Symptom match: "fires hours late, or exactly when the app is opened" equals inexact alarm plus Doze. Cite the file and line of the schedule call and the library line that picks the mode.

### 2. Choose the permission

- **`SCHEDULE_EXACT_ALARM`**: use this. Any app may declare it, no Play declaration form. User can revoke it.
  - Android 12 and 13: pre-granted.
  - Android 14+: **denied by default** for new installs of apps targeting API 33+ (devices upgraded from Android 13 keep an existing grant). The app must send the user to the "Alarms & reminders" page (`Settings.ACTION_REQUEST_SCHEDULE_EXACT_ALARM`).
- **`USE_EXACT_ALARM`**: auto-granted and not revocable, but Google Play restricts it to alarm clock and calendar apps. Do not use it for study reminders, habit nudges, or other secondary features; the review will likely reject it.
- Tell the user that Play policy can change and to check the "Exact alarm permission" section in Play Console when submitting.

### 3. Apply the fix

1. Declare `SCHEDULE_EXACT_ALARM`.
2. Schedule with exact + allow-while-idle **only when** `canScheduleExactAlarms()` is true, otherwise keep inexact. Some libraries throw in exact mode without access (flutter_local_notifications throws `ExactAlarmPermissionException`).
3. Ask for access at the moment the user turns the reminder on, after the notification permission is granted. Never at cold start.
   - Secondary feature: ask at most once per launch (or once ever), never block enabling, keep the inexact fallback.
   - Core feature: show an in-app notice with a button to the settings page, re-check on resume, hide the notice when granted.
4. Reschedule after access changes. An alarm already scheduled as inexact stays inexact. Reschedule on app start and right after the user returns from the settings page.

Platform recipes:
- Flutter: [references/flutter.md](references/flutter.md)
- Expo / React Native: [references/expo-react-native.md](references/expo-react-native.md)

### 4. OEM battery killers (Xiaomi and friends)

Exact alarms are not enough on MIUI/HyperOS when Autostart is off: killing the app from Recents can drop its alarms. Options, by product weight:

- Secondary feature: mention it in the PR notes, do nothing in the app.
- Core feature: an in-app hint shown only on the affected brand (`Build.MANUFACTURER`), linking to app settings, asking to enable **Autostart** and set battery to **No restrictions**. Reference: https://dontkillmyapp.com

User workaround to share for testing: Settings > Apps > the app > Autostart on, Battery saver "No restrictions", Other permissions or Special access > "Alarms & reminders" on, lock the app in Recents.

### 5. Push is late too?

Different cause. Send FCM with Android `priority: "high"` and a sensible `ttl`, prefer notification messages over data-only messages for display, and use a channel with `IMPORTANCE_HIGH`. Doze defers normal-priority FCM.

## Evidence rules

- Quote the actual schedule call and the library source line that chooses `setExactAndAllowWhileIdle` vs `setAndAllowWhileIdle`, with file:line. Library behavior changes between versions.
- State what was verified (static reading, analyzer, unit tests) and what was not (native compile, real device, OEM behavior). Never claim the delay is fixed without a device test.
- Mark Play policy statements as "as of the last check" and point to Play Console.

## Failure handling

- Library has no API to check or request exact access (expo-notifications): add a small native module (recipe in the Expo reference). If the build platform forbids new top-level folders, use `expo.autolinking.nativeModulesDir` to place it under an allowed folder.
- Native module cannot be built on the hosting platform: skip detection and always offer an "open settings" action for `android.settings.REQUEST_SCHEDULE_EXACT_ALARM` with data `package:<applicationId>` (`expo-intent-launcher`; see the Expo reference).
- User declines access: keep scheduling inexact. Do not loop the request.
- Access revoked later: Android force-stops the app and cancels its exact alarms. Some plugins (flutter_local_notifications 22.x) catch the error and drop the repeating reminder. Rescheduling on app start restores it as inexact. Document this; it is rare and user-initiated.

## Approval points

Ask before:
- Adding `USE_EXACT_ALARM` (Play risk).
- Adding UI (notices, OEM hints, new strings in every locale).
- Adding a native module to a project that has none.
- Committing, pushing, or opening a PR, unless the user already asked for it.

## Output

1. Root cause, with file:line evidence from the app and the library.
2. The diff: manifest, schedule mode selection, permission request, reschedule path.
3. PR notes: Android version behavior, decline and revoke behavior, OEM caveat, what was not verified.
4. A device test plan (below).

## Acceptance checks

- [ ] Analyzer / type check / lint clean; existing tests pass.
- [ ] Exact mode is chosen only when `canScheduleExactAlarms()` is true; no crash when it is false.
- [ ] Declining access still schedules the reminder (inexact).
- [ ] Android 14+ device: enable reminder, grant "Alarms & reminders", swipe the app away, screen off, reminder fires on time.
- [ ] Android 13 or lower: no settings page shown (access is pre-granted), reminder fires on time.
- [ ] Android 14+ device updated from an older build: existing grant kept, no settings page shown.
- [ ] Changing the reminder time does not reopen the settings page repeatedly (secondary feature).
- [ ] Xiaomi device with Autostart on: fires on time after the app is killed.
