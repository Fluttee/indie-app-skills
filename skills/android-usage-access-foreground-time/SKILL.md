---
name: android-usage-access-foreground-time
description: Measure how long other apps were in the foreground on Android (Usage Access, PACKAGE_USAGE_STATS) from a Flutter app, and open or install those apps, without QUERY_ALL_PACKAGES. Covers picking plugins, why to compute from raw events instead of aggregates, edge cases (open before the window, multiple activities, screen off, shutdown), the manifest entry, the prominent disclosure and re-check on return from Settings, keeping only the apps you need, and launcher plugin pitfalls. Use when a user asks "how long did the user use app X today", "verify the user opened an app", "add Usage Access", "PACKAGE_USAGE_STATS", "queryEvents vs queryUsageStats", or "open another app or its Play page".
---

# Android Usage Access: foreground time of other apps

Read how long other apps were on screen in a time window, from raw usage events, and open those apps. Android only: iOS has no equivalent (Screen Time data is not readable per app by third parties).

Verified on 2026-11-08 to 2026-11-10 with Flutter 3.47.7, `usage_stats` 2.0.1 and `external_app_launcher` 4.0.4, on one real phone: Samsung Galaxy A22 5G, Android 13 (API 33). Other Android versions and vendors are not verified yet (see the end).

## Activation triggers

- "How long did the user use app X today", "verify the tester opened the app for 30 seconds".
- "Add Usage Access / PACKAGE_USAGE_STATS", "open the Usage Access settings page".
- "queryUsageStats numbers look wrong for today".
- "Open another app, or its Play Store page when not installed".

Not for: tracking your own app's screen time (use your own lifecycle), parental-control style monitoring of all apps (Play policy treats that differently), or iOS.

## Plugins (source read, 2026-11-08)

| Job | Pick | Why | Rejected |
|---|---|---|---|
| Usage events | `usage_stats` 2.0.1 | Adds no permission to the manifest, has `queryEvents`, opens the settings page with a `package:` URI | Plugins that merge `QUERY_ALL_PACKAGES` into your manifest; plugins with aggregates only |
| Installed check, open app | `external_app_launcher` 4.0.4 | Merges `<queries>` MAIN/LAUNCHER, `isAppInstalled` via `getPackageInfo`, `openApp` falls back to the store page | Plugins that add `QUERY_ALL_PACKAGES` or `REQUEST_DELETE_PACKAGES` |

Always read a candidate's `android/src/main/AndroidManifest.xml` first: a plugin that merges `QUERY_ALL_PACKAGES` forces a Play declaration you probably cannot justify.

Watch: `usage_stats` 2.0.1 applies the Kotlin Gradle Plugin. Flutter 3.47.7 warns at build time (2026-11-10) that future Flutter versions will fail to build with such plugins. Plan for a newer release, a fork, or a small MethodChannel.

## Manifest

```xml
<manifest xmlns:android="http://schemas.android.com/apk/res/android"
    xmlns:tools="http://schemas.android.com/tools">
    <uses-permission
        android:name="android.permission.PACKAGE_USAGE_STATS"
        tools:ignore="ProtectedPermissions"/>
```

The user grants it in Settings, not with a runtime dialog. Check the merged manifest (`./gradlew :app:processDebugMainManifest`, file under `build/app/intermediates/merged_manifest/`) for `QUERY_ALL_PACKAGES`.

## Compute from raw events, never aggregates

`queryAndAggregateUsageStats` / daily buckets start at Android's own rollover time, not midnight. On the test phone the "today" bucket started at 17:25, so totals mixed in time from before midnight (one app off by 58 minutes, the launcher by 4.5 hours). Use `queryEvents(from, to)` and sum it yourself.

Event types to read (`UsageEvents.Event`): 1 ACTIVITY_RESUMED, 2 ACTIVITY_PAUSED, 23 ACTIVITY_STOPPED, and three that end every app's time: 16 SCREEN_NON_INTERACTIVE, 17 KEYGUARD_SHOWN, 26 DEVICE_SHUTDOWN. Rules: see [references/foreground-algorithm.md](references/foreground-algorithm.md).

Measured on the test phone: 40 s by stopwatch read as 40.4 s; events are readable right after returning to your app; a whole day for 34 packages took 230-325 ms warm, 2-2.5 s on the first call after a cold start.

Package visibility does not filter usage events: a package hidden from `isAppInstalled` still had events. So the plugin returns events for every app.

## Sheets from another package do not count

Verified on 2026-11-28 on the same test phone (Android 13). An app opened for the first time showed Google's sign-in chooser (`com.google.android.gms/.identitycredentials.ui.SignInCredentialChooserActivity`) in its own task. While the chooser was on top, `dumpsys activity activities` showed it as `topResumedActivity`, and the usage events counted that time for `com.google.android.gms`, not the opened app: about 1 s measured for 10 s and for 36 s on screen. After the user closed the chooser, the app's time counted normally.

So a user who waits on such a sheet "gets no time". Tell them right after they return how many seconds counted (for example "X: only 1/30 seconds so far"), so they know to open the app again and get past the sheet. Counting time of other packages in the same task is not verified (events carry no task id).

## Privacy: keep only what you need

Because Android hands you every app's events, filter in memory to the packages you care about (plus event types 16, 17, 26) before computing, and send only those totals to your server. Say exactly that in the disclosure and the privacy policy ("Android shares usage of all apps; the app keeps only X, on the phone").

## Permission flow

1. A prominent disclosure screen before sending the user to Settings: what is read (time in specific apps), what is not (screen content), how to turn it off. Required by Play's User Data policy for sensitive access.
2. Open `ACTION_USAGE_ACCESS_SETTINGS` with `package:<your id>`: on the test phone it opens your app's own toggle (`usage_stats` falls back to the list page if that fails).
   - Back from that page can land in an old Settings screen instead of your app. Seen 2026-11-28 on a Samsung phone (Android 13) when a Settings task was already open in recents. Cause, from the `usage_stats` 2.0.1 source: it starts the intent with only `FLAG_ACTIVITY_NEW_TASK`, so Android brings the existing Settings task forward and pushes the page on top of its old stack. A fix would start it with `FLAG_ACTIVITY_NEW_TASK | FLAG_ACTIVITY_CLEAR_TASK` (or `FLAG_ACTIVITY_NO_HISTORY`), through `android_intent_plus` or a small method channel. **(Fix not verified.)** The user can still return through recents.
3. Re-check on return: `AppLifecycleListener(onRestart: ...)` fires when the app comes back from Settings or from the measured app. Re-read access there, and re-sync usage. Close the disclosure screen automatically once granted.

### Never pay users to grant it (Play policy, read 2026-12-23)

Do not give points, coins or premium days for turning on Usage Access, notifications or any other device setting. Play's Deceptive Behavior policy (2.2.4, https://support.google.com/googleplay/android-developer/answer/17006354) does not allow apps to encourage or incentivize users into modifying device settings, and the restricted permissions page (answer/16585319) does not allow manipulating users into granting permissions. The policy does not name these two permissions: Usage Access is switched on in Settings, so it is the clearer risk; notifications are the cautious reading.

- Reward the result instead: the first completed action, whatever proved it (usage events or a manual proof), so declining the permission costs nothing.
- Removing a reward that a released version promises on screen: ship the app without the promise first, then set the server reward to 0. The other way round breaks a promise to users on the old version.

## Launcher pitfall (`external_app_launcher` 4.0.4)

`LaunchApp.openApp` returns `1` when it opened the app and `0` for both "sent to the store" and "failed" (it catches exceptions and returns a message string internally). To show a failure message, call `isAppInstalled` first and treat `0` as a failure only when the app is installed.

## Acting on "not installed" (decided 2026-11-28, not verified on a device)

When an uninstall has a cost (pause, block), do not trust one `isAppInstalled` reading:
- Check again after a short wait (30 s chosen) and count an app as uninstalled only when both checks say so. Assumed reason: while the store updates an app, it may read as missing for a moment. Not observed yet: confirm on a phone during a real update and tune the wait.
- A check that throws is unknown, never "uninstalled": keep the previous state.
- An app without a MAIN/LAUNCHER activity reads as not installed, because the plugin's `<queries>` only cover launcher apps.
- With two phones per user, treat an app as uninstalled only when no phone reported it installed recently, so the state does not flip between phones.

Testing an uninstall with adb (verified 2026-11-28, Samsung Android 13): `pm uninstall -k --user 0 <pkg>` then `cmd package install-existing <pkg>` only restores an app whose APK is still on the system image. A preinstalled app that the vendor store updated lives in `/data/app`: the uninstall deletes that APK, `install-existing` then reports "installed for user 0" but the app has no activities and `pm list packages` does not show it, so the app is still unusable. It had to be reinstalled from the store. To test safely, uninstall an app you can reinstall from a store, or one whose `pm path` points at `/system` or `/product`.

## A companion sheet while the user is in the measured app (2026-12-10)

Pattern for "open app X for N seconds, then come back": show a bottom sheet in your app, launch X, and let the sheet tell the result on the way back (seconds still needed and "Open again", or done and "Next app", plus a "Report a bug" button).
- There is no way to bring your app back by itself: Android 10+ blocks starting an activity from the background, and overlay or Accessibility permissions are sensitive on Play. The user returns with Back, Recents or a notification. Keep a countdown notification (chronometer) for the time away.
- Show the sheet first, then launch. If the launch fails, close the sheet: push a `ModalBottomSheetRoute` yourself (instead of `showModalBottomSheet`) so you hold the route and can `pop` or `removeRoute` it later.
- Drive the sheet from a `ValueNotifier` plus the plan provider, not from local widget state. On return set a "checking" step until the usage sync finishes, then show what the server has. Show "not saved, try again" when the sync failed, never the old numbers as if measured.
- Persist the open test (id, time, "measured") on the phone even when Usage Access is on, so a cold start after the system killed your app shows the sheet again. Limit that to a short window (30 minutes chosen) and skip it when Usage Access is off now. The time still counts after a kill: it comes from the usage events at the next sync.
- How often the kill happens (verified 2026-12-10, Samsung Android 13, 6 GB RAM): opening 4 other apps (2 games, 2 shopping apps) for 60 s each, the app stayed alive every time (same pid, `oom_score_adj` 700 in the background). Phones with 2-3 GB RAM or heavy games are not verified.
- A full screen form pushed with go_router from the sheet (a top-level route, outside the shell) lands above the pageless sheet, and popping it shows the sheet again. Verified in a widget test and on a Samsung phone, Android 13 (go_router 18.1.3, 2026-12-10).
- Show an owner's note or test login in the sheet before the first launch of each app, and mark it seen only when the user taps Open from it, not when it shows.

## Server side

Treat client-reported seconds as a claim: clamp to [0, seconds since the window start], only let the value grow, write only rows the caller owns and that are active today, and do not let a later lower reading undo a verified state. Device attestation (for example Play Integrity) is a separate layer.

## Which build of another app is installed (2026-12-31, source read and SQL tests, not verified on a device)

- `UsageStats.getAppInfo(package)` (`usage_stats` 2.0.1) returns the version code and last update time from `PackageManager`. It needs no Usage Access, only package visibility (`<queries>`), and returns null when the app is not visible or not installed.
- Play's in-app update API only checks the app that calls it. To learn that another app has a newer build without asking its owner, compare phones: the newest build is the highest version code any user's phone has reported. This is a lower bound: nobody updated yet means nobody knows.
- Keep one row per phone, version and update time, with the time the server first saw it. With the update time in the key, going back to an older build is recorded too.
- Phone clocks are wrong sometimes. Do not trust an update time in the future, or one much older than the first time the server saw the row: one slow clock would mark everyone's earlier use as "on an old build".
- One phone on an internal build, or a forged code, also raises the "newest" version. Look at which apps cause the result before acting on it.
- This is extra data about the user's phone: update the privacy policy and the purposes of "Installed apps" in Play Data safety.

## Not verified yet

- Android 11, 12, 14, 15 and vendors that kill background apps (Xiaomi, Oppo).
- How many days of events the phone keeps (for late sync).
- Background daily sync with WorkManager.
- Detecting an app left open but unused (USER_INTERACTION = 7 may help).
