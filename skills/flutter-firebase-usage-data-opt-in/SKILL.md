---
name: flutter-firebase-usage-data-opt-in
description: Add Firebase Analytics, Performance Monitoring, In-App Messaging and Play In-App Updates to a privacy-first Flutter app behind one "Share Usage Data" switch, and count screen views by name. Covers the native keys that keep each collector off until Dart turns it on, which switches persist across launches and which do not, keeping the advertising ID out of Analytics while AdMob still needs it, In-App Messaging only on a custom trigger, a Performance trace wrapper that must not delay the work it times, and the in-app update calls that wait for the user. Use when the user asks to "add Firebase Analytics", "add Performance Monitoring", "add in-app messages", "add in-app update", "count screens", "add screen_view", or wants usage data that the user can turn off, or something fails on phones only after wrapping it in a trace.
---

# Firebase usage data behind one switch

Checked 2026-11-10 against `firebase_analytics` 13.0.1, `firebase_performance` 0.12.1, `firebase_in_app_messaging` 0.10.1 and `in_app_update_flutter` 4.1.0: read from the plugin sources and the Firebase docs, built and unit tested, **not yet run on a device or seen in the console**. Firebase ran on Android and iOS only; desktop sent nothing.

## Activation triggers

- "Add Analytics", "add Performance", "add in-app messages", "add in-app update", "add a Share Usage Data switch", "track screens".
- An app with private user content that still wants usage counts.

## 1. One interface, one switch

- Each collector implements `setEnabled({required bool enabled})`. A `No*` class for desktop, tests and engines with no screen (background isolates, widgets, keyboards).
- Settings has one switch that calls every collector, then saves. Save first, then apply only if the switch still holds that value (fast toggles).
- Every collector gets `enabled && kReleaseMode`, never just `true` in release: several switches persist on the device, so a debug run on a phone that once ran a release build would otherwise keep sending.
- A locked keychain (or any read error of the saved choice) means off.

## 2. Native keys: off until Dart decides

| Collector | Android `<meta-data>` (false) | iOS `Info.plist` (false) | Dart switch persists? |
| --- | --- | --- | --- |
| Analytics | `firebase_analytics_collection_enabled` | `FIREBASE_ANALYTICS_COLLECTION_ENABLED` | Yes |
| Analytics ads | `google_analytics_adid_collection_enabled`, `google_analytics_default_allow_ad_personalization_signals` | `GOOGLE_ANALYTICS_DEFAULT_ALLOW_AD_PERSONALIZATION_SIGNALS` | n/a |
| Performance | `firebase_performance_collection_enabled` | `firebase_performance_collection_enabled` | Yes |
| In-App Messaging | `firebase_inapp_messaging_auto_data_collection_enabled` | `FirebaseInAppMessagingAutomaticDataCollectionEnabled` | Yes (`setAutomaticDataCollectionEnabled`) |
| Automatic `screen_view` (see 5) | `google_analytics_automatic_screen_reporting_enabled` | `FirebaseAutomaticScreenReportingEnabled` | n/a |

- Analytics consent: `setConsent` with analytics storage following the switch and every ad consent `false`.
- In-App Messaging: `setMessagesSuppressed` is **not** persisted. Suppress at every launch before the first frame, unsuppress only where a message may show.

## 3. Advertising ID

- Android: Firebase Analytics merges the `com.google.android.gms.permission.AD_ID` permission into the manifest. If the app shows ads, keep it (AdMob needs it) and set `google_analytics_adid_collection_enabled` false; with no ads, remove it with `tools:node="remove"`. Declare it in Play's Advertising ID form either way.
- iOS with Swift Package Manager: build with `FIREBASE_ANALYTICS_WITHOUT_ADID=1` (the package manifest reads it at build time) to leave the ad-ID code out. Not verified on a CocoaPods project.

## 4. In-App Messaging only where it is safe

- Android: `firebase_in_app_messaging` 0.10.1 declares its Firebase libraries with no version and keeps the BoM to itself, so the app module must add `platform("com.google.firebase:firebase-bom:<v>")`. Use the version `firebase_core` uses (its Gradle project exposes it as `FirebaseSDKVersion`, read with `rootProject.findProject(":firebase_core")?.findProperty("FirebaseSDKVersion")`), so every Firebase library stays on one release. Fail the build with a clear message if that property goes away. Verified with an Android build on 2026-11-10.

- Campaigns use one custom trigger (for example `home_shown`), fired by the app, never `on_foreground` or `app_launch`, which can show over a PIN or sign-in screen.
- The host screen is `RouteAware` (a `RouteObserver` in `MaterialApp.navigatorObservers`): suppress in `didPushNext` and when the app hides; on show or `didPopNext`, re-check `mounted` and `ModalRoute.of(context).isCurrent` after every `await` before unsuppressing and firing the trigger.
- Do not fire it on a launch that just showed the store review prompt.

## 5. Screen views by name

Checked 2026-11-12 against `firebase_analytics` 13.0.1 (plugin source), built and unit tested, **not yet seen in the console**.

- Firebase's automatic `screen_view` sees only the native screen (one Activity, one view controller) in a Flutter app. Turn it off with the keys in the table above and send your own.
- The stock `FirebaseAnalyticsObserver` takes a concrete `FirebaseAnalytics`, which fails where Firebase does not start (desktop, tests), bypasses a never-throws wrapper, and only sees routes. Screens swapped under one route by an auth gate (sign-in, PIN, home) are not routes. Use a thin `NavigatorObserver` of your own plus a call from the auth gate, both going through the app's analytics interface.
- `screen_view` is not in the plugin's reserved event names, so `logEvent('screen_view', {'screen_name': ..., 'screen_class': ...})` works as `logScreenView` does. `logScreenView` in 13.0.1 drops a null `screen_class` and adds no default. Send `screen_class` too (the same name is fine), or Firebase fills in the native class for every screen.
- Names from a closed enum, set on each push as `RouteSettings(name: ...)`, and look the name up in the enum before sending. Any other route name sends nothing, so no free text reaches Analytics.
- A push without a name is not counted, and neither the analyzer nor the tests notice. After merging branches that add screens, list every `MaterialPageRoute`/`PageRoute` push without `settings:` and name the full-screen ones (checked 2026-11-12: two branches merged after this one each brought an unnamed push).
- Observer rules: count `PageRoute`s only (dialogs and sheets are `PopupRoute`s). Dedupe on the last name sent, so an unnamed page or a dialog does not re-count the screen under it when it closes. On a pop, count the route that is now on top; when that is the first route, count the auth gate's current screen. Also treat the pop of a dialog that is on top as a pop, or a page closed over a dialog leaves the observer's top on the dialog.
- The auth gate reports its screen in a post-frame callback, never for its loading spinner, so home → spinner → home does not count twice.
- Name the screens in the privacy policy and the store data forms ("screens opened").

## 6. Performance

- Custom traces only, with fixed names and fixed attribute values (never user content). Catch every trace error so timing never breaks the work.
- No automatic network traces in this setup: Android needs the Performance Gradle plugin for them, and requests made through `dart:io` are not seen on iOS.
- **A trace wrapper must call the wrapped work at once, not after `await trace.start()`.** `start()` is a platform call, so awaiting it first delays the work by a turn of the event loop on Android and iOS only. Code that hands the work something with a deadline then breaks there and nowhere else: for example a caller that releases a buffer in a `finally` unless the work has claimed it synchronously. Desktop and tests use a no-op wrapper that calls the work directly, so they pass. Shape that keeps the order:

  ```dart
  Future<T> trace<T>(String name, Future<T> Function() run) async {
    Trace? trace;
    Future<void>? started;
    try {
      trace = FirebasePerformance.instance.newTrace(name);
      started = trace.start();
    } on Object catch (_) {
      trace = null;
    }
    final result = Future<T>.sync(run); // now, even if start is slow
    // Its error is passed on below; not uncaught while start is awaited.
    unawaited(result.then<void>((_) {}, onError: (Object _) {}));
    try {
      await started;
    } on Object catch (_) {
      trace = null;
    }
    try {
      return await result;
    } finally {
      try {
        await trace?.stop();
      } on Object catch (_) {}
    }
  }
  ```

  Test it with a fake `Trace` whose `start()` returns a `Completer` future: the work must have run before the completer completes. In the fakes that callers' tests use, delay the trace a turn (`await Future<void>.delayed(Duration.zero)` after calling `run`) so a caller that depends on the order fails in tests too. Checked 2026-11-19 with `firebase_performance` 0.12.1 in unit tests (a real bug: every copied image was dropped on phones); not yet re-checked on a device.

## 7. Play In-App Updates (`in_app_update_flutter`)

- Put a timeout (about 15 s) on `checkUpdateAndroid` and `completeUpdateAndroid` only. `startFlexibleUpdateAndroid` returns when the user answers Play's prompt and `startImmediateUpdateAndroid` after the whole download and install: no timeout on those.
- A debug build or a side-loaded APK is not installed from Play, so the check fails: test on an internal or closed track.
- Save the once-a-day stamp only after a check that did not fail, so an offline start retries on the next show.
- A minimum build in Remote Config: a launch uses the values the previous launch fetched, so a wrong minimum locks users out until the second launch after it is fixed.

## 8. Store and policy

- Play Data safety: App interactions and Other app performance data (Optional, Analytics); the Analytics app instance id under Device or other IDs.
- iOS `PrivacyInfo.xcprivacy`: Product Interaction and Performance Data (not linked, Analytics), plus the Analytics purpose on Device ID.
- Privacy policy: what is counted, that it is optional, the providers, and the Analytics retention you set in the console (2 months is the shortest).

## 9. Counting from native surfaces

Unit tested 2026-11-16 (Dart, Swift on the simulator); **not yet seen in the console from a device**.

Share sheets, tiles, widgets, keyboards and Shortcuts often run without the Flutter engine, so the Dart Analytics plugin cannot log there.

- Android: log from Kotlin with `FirebaseAnalytics.getInstance(context)`. Firebase persists the last `setAnalyticsCollectionEnabled` the app made, so native events follow the user's switch; keep `firebase_analytics_collection_enabled=false` in the manifest so nothing goes out before the app first runs. Only print in debug builds, as the Dart side does.
- One activity opened from many places (tile, widget, shortcut, notification): pass the source as an intent extra, and give each source its own `PendingIntent` request code. Same component and request code means one shared `PendingIntent`, and the last extras win.
- iOS extensions and App Intents have no Firebase: queue `{name, params}` in the App Group `UserDefaults`, capped (the newest 100), and let the app take and clear the queue when it starts or comes back, then log only names and values the app's own event list knows (the queue is writable by any target in the group).
- Links that open the app to do the work (widget, Control Center, quick action): add `from=<source>` and count in the app once the action is done. A link from an older widget, without `from`, is not counted.
- Count a send before an Undo wait if "the user asked" is the metric; say so in the event docs.
