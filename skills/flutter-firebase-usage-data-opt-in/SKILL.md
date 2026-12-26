---
name: flutter-firebase-usage-data-opt-in
description: Add Firebase Analytics, Performance Monitoring, In-App Messaging and Play In-App Updates to a privacy-first Flutter app behind one "Share Usage Data" switch, count screen views by name, and log a fixed list of funnel events. Covers the native keys that keep each collector off until Dart turns it on, which switches persist across launches and which do not, keeping the advertising ID out of Analytics while AdMob still needs it, In-App Messaging only on a custom trigger, a Performance trace wrapper that must not delay the work it times, and the in-app update calls that wait for the user. Use when the user asks to "add Firebase Analytics", "add Performance Monitoring", "add in-app messages", "add in-app update", "count screens", "add screen_view", "add custom events", "track the funnel", or wants usage data that the user can turn off, or something fails on phones only after wrapping it in a trace.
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
- With `go_router`, a listener on `router.routerDelegate` works too: read `router.state.fullPath` (the top route's pattern, in a try/catch: it throws before the first route) and call show on the home pattern, hold back on any other. The same listener can log screen views.
- Show and hold back race: show awaits the unsuppress, the user leaves and comes back, and both shows fire the trigger. Count each show and hold back in a turn counter; a show that resumes after a newer one leaves the trigger to it. Unit tested 2026-11-30 with a fake only.
- It is a collector like the others: put it under the same switch. Start suppressed, then `setAutomaticDataCollectionEnabled(kReleaseMode && switchOn)`; when the switch turns off, suppress and never fire the trigger until it is on again.
- Do not fire it on a launch that just showed the store review prompt.
- Re-checked 2026-11-30 with `firebase_in_app_messaging` 0.10.2: the BoM line above is still needed, and a debug build with it ran on an Android 13 phone. A campaign showing on the custom trigger is **not yet seen** (collection is off in debug).
- Also seen 2026-11-30: another app with 0.10.2 next to `firebase_core` 5.2, analytics, crashlytics, performance, remote_config and messaging built a debug APK **without** the BoM line and ran on Android 13 (Firebase not configured, release not built). Why one app needs the line and the other does not is not known: build first, add the line if the build fails.
- A simpler gate than `RouteAware`: in the host screen's `didChangeDependencies`, read `ModalRoute.isCurrentOf(context) ?? false`. Reading it makes the screen depend on its route, so the method runs again when a page or a dialog opens above it or closes. Start a short timer (about 1 s) when it turns true, cancel it when it turns false and in `dispose`, and fire the trigger when it ends with the screen still on top. Widget tested with a pushed page and a dialog, not on a device.
- Leave the first start to onboarding and the consent, tracking and notification prompts: count starts in local storage (stop at 2) and fire only from the second, after those prompts, once per start.
- `setMessagesSuppressed(true)` runs only once Dart is up, after the native SDK started. Once collection was saved as on, an `app_launch` or `on_foreground` campaign can show before it (from the order of the calls, not seen on a device): one more reason for the custom trigger only.
- A new campaign can be fetched and still not show on the custom trigger, on Android (`firebase-inappmessaging` 23.0.1, read from its compiled code and logs on a Pixel, 2026-12-23): while the SDK counts the install as fresh (fewer than 5 fetches in one process), only the app-open fetch goes to the server, and that path does not write the cache. The custom trigger reads the cache, so it can answer with a list saved before the campaign existed until that list expires. The expiry time and the campaign showing after it are not verified yet.
- Test it in this order: `adb shell setprop log.tag.FIAM.Headless DEBUG`, start the app, look for `Programmatically trigger: <event>` (the app did its part) and the installation ID. Then "Test on device" in the console with that ID: it shows on app open and proves display and suppression, not the custom trigger. Do it last: a test device stops counting fetches, so it stays fresh and keeps reading the old cache. For the real campaign, publish it before the first trigger on a clean install, or wait for the cache to expire.
- Ending a live campaign: its menu had only View, Edit, Duplicate and Delete (Firebase Console, 2026-12-24). Edit, Scheduling, End "Scheduled" a few minutes ahead, Publish. It turns to Completed and keeps its data. Check the time zone next to the end time.
- Store forms: In-App Messaging sends the Firebase installation id, so declare device identifiers in Play Data safety and the App Store privacy labels (from Firebase's data disclosure docs, not re-read for 0.10.2).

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

## 5b. Custom events (the funnel)

Built, unit tested and seen in the debug log on an Android 13 phone on 2026-11-30. A release build on the same phone sent them (Firebase verbose log, 2026-11-30); **not yet seen in the console reports**.

- **Check that Google Analytics is linked before trusting any event.** A Firebase project can run the Analytics SDK with no Analytics property: the app logs and uploads, and nothing lands anywhere. Check with `GET https://firebase.googleapis.com/v1beta1/projects/<project>/analyticsDetails` (404 = not linked, header `x-goog-user-project: <project>`) or the Analytics page in the console showing only "Enable Google Analytics". Seen on 2026-11-30. A project made with `firebase projects:create` is never linked. Link it in the console (Project settings > Integrations > Google Analytics > Enable, pick the Analytics account): the console makes a new property and a data stream for each app at once. Checked 2026-12-11 with firebase-tools: the `google-services.json` and `GoogleService-Info.plist` from `firebase apps:sdkconfig` are byte for byte the same before and after linking, so there is nothing to download again. `IS_ANALYTICS_ENABLED` stays false, as it is in plists of projects linked long ago: it says nothing about the link. Trust only the `analyticsDetails` call (it then lists `analyticsProperty` and one `streamMappings` entry per app).
- **`ad_reward` is a reserved event name:** the app's own event with that name is never logged. Use another name, such as `ad_rewarded`, and check new names against Firebase's reserved list (found 2026-12-22 on an Android device). The same goes for `notification_open`, `notification_receive`, `notification_dismiss`, `notification_foreground`, `ad_click`, `error`, `in_app_purchase`, `app_update`: `logEvent` throws an ArgumentError, in release builds too, so a catch around it hides the loss. Use `notification_tap`. The list is `_reservedEventNames` in the plugin source (read in `firebase_analytics` 13.2.0, 2026-12-24).
- **User property for the paid plan** (`pro`, or `plan` when there are several): it splits every report by payer without a param on each event. Set it only once the store (and the server) have answered, or payers count as free at each start. Keep the value and send it again when collection is turned on, since a property set while it is off may be dropped. Register it as a user-scoped dimension.
- **Key events need the event first.** In the 2026 Google Analytics UI a key event is a star on Admin > Data display > Events, and that list holds only events already received; there is no "new key event by name" page any more (checked 2026-11-30). Before data arrives, only the Admin API (`properties.keyEvents.create`, needs the `analytics.edit` scope, which a plain `gcloud auth print-access-token` lacks) can add one.
- **Register every parameter before the build that sends it.** Reports split by a parameter only once it is a custom definition (Admin > Data display > Custom definitions), and never for the days before (not retroactive). On 2026-12-18 three apps were checked against their code: one property had none at all and the others missed 3 to 7 parameters, so audit code against the list at each release. Labels and enum values: event-scoped custom dimension; numbers to sum or average (score, moves, durations): custom metric, unit Standard or Seconds; a small count read as buckets (moments 1, 2, 3): dimension. A parameter not sent yet can be typed in the Event parameter field and saved. Display names take letters, digits, spaces and underscores only (an apostrophe is refused), and a name already used by a dimension or a metric is refused. An event-scoped dimension may share its parameter with a user-scoped one (checked with `course_id`). Limits on a standard property, from Google's docs and not checked here: 50 event-scoped and 25 user-scoped dimensions, 50 metrics.
- **To send events by hand when collection is release only**: install a release APK signed with the same key as the installed build (no data loss), `adb shell setprop debug.firebase.analytics.app <package>` for DebugView and an immediate upload, and `setprop log.tag.FA-SVC VERBOSE` to see `Logging event: ... name=<event>` in logcat. Turn DebugView off after with `setprop debug.firebase.analytics.app .none.`. Events that change real data (a sign-up, a queue join) need the owner's yes.

- One event class with a private const constructor: factories and constants are the whole list. Parameters are enums, yes or no, sizes and language codes only, so no name, email, package or user text can reach Analytics. Keep the list in a doc with when each fires, and mark the key events in the console.
- Prefer Firebase's recommended names where they fit (`login`, `sign_up`, `tutorial_begin`), so reports fill in on their own.
- An event class with a `Map` of parameters and value `==` needs a hash that does not use `MapEntry` (it has no value equality): `Object.hashAllUnordered([for (final e in map.entries) Object.hash(e.key, e.value)])`. Otherwise equal events hash differently.
- Log after the work succeeded, not on the tap. A "did the store prompt really run" event needs the prompter to return whether it asked.
- Steps that the server finishes (joined a group, a group completed) count once per item on this install: claim `"<step>:<id>"` in a capped prefs list kept apart from other "once" lists (celebrations), so neither evicts the other. Claim only while the switch is on, or turning it on later never counts them. Run the claims one at a time (chain the calls), since two loads at once can both claim the same item.
- A reinstall forgets the claims, so an item first seen already finished is old: claim it without logging. Otherwise reinstalls, demo accounts and store reviewers count as "completed" (found 2026-12-26, when a key event had more counts than real completions).
- Log a result that can come about several ways (an action in the app, an upload, a background job) where its data is read, not in the screen that shows one of the ways: the other ways are missed silently. Claim `"<day>:<id>"`, and size the capped list for the busiest day, or a dropped item counts again on the next read. A provider that reloads (a card scrolled away and back) needs a claim too.
- `sign_up` for Google or Apple sign-in with Supabase: the response has no "new user" flag. On the first sign-in `createdAt` and `lastSignInAt` are the same moment (0.07 s apart in a production database, 2026-12-26), so a gap under 10 s means a new account. Keep the flag out of the user object's `==`. Unit tested, not yet seen in the console.
- In a screen or provider, read the analytics service (and anything else from `ref`) before the first `await`: after it the screen or provider may be gone, and `ref` then throws.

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

  A load that is a stream (the first screen's data) cannot be wrapped: start a span (`newTrace` plus `start()`, not awaited) when the provider builds and stop it on the first event. Make `stop` idempotent and run the platform `stop` after `start` completes. A span that is never stopped (the load was rebuilt) is never sent, which is fine.

  Test it with a fake `Trace` whose `start()` returns a `Completer` future: the work must have run before the completer completes. In the fakes that callers' tests use, delay the trace a turn (`await Future<void>.delayed(Duration.zero)` after calling `run`) so a caller that depends on the order fails in tests too. Checked 2026-11-19 with `firebase_performance` 0.12.1 in unit tests (a real bug: every copied image was dropped on phones); not yet re-checked on a device.

## 7. Play In-App Updates (`in_app_update_flutter`)

- Put a timeout (about 15 s) on `checkUpdateAndroid` and `completeUpdateAndroid` only. `startFlexibleUpdateAndroid` returns when the user answers Play's prompt and `startImmediateUpdateAndroid` after the whole download and install: no timeout on those.
- A debug build or a side-loaded APK is not installed from Play, so the check fails: test on an internal or closed track.
- Save the once-a-day stamp only after a check that did not fail, so an offline start retries on the next show.
- A minimum build in Remote Config: a launch uses the values the previous launch fetched, so a wrong minimum locks users out until the second launch after it is fixed.

## 8. Store and policy

- Play Data safety: App interactions and Other app performance data (Optional, Analytics); the Analytics app instance id under Device or other IDs.
- iOS `PrivacyInfo.xcprivacy`: Product Interaction and Performance Data (not linked, Analytics), plus the Analytics purpose on Device ID.
- Privacy policy: what is counted, that it is optional, the providers, and the Analytics retention you set in the console (2 or 14 months on a standard property). Prefer 14: 2 months leaves explorations and funnels with nothing to compare an older release against. Standard reports are not affected. The policy may give the criterion instead of a number ("only as long as we need it to compare versions"), so a later change needs no edit. If the live policy names a shorter period, publish the new text first, then raise the setting.

## 9. Counting from native surfaces

Unit tested 2026-11-16 (Dart, Swift on the simulator); **not yet seen in the console from a device**.

Share sheets, tiles, widgets, keyboards and Shortcuts often run without the Flutter engine, so the Dart Analytics plugin cannot log there.

- Android: log from Kotlin with `FirebaseAnalytics.getInstance(context)`. Firebase persists the last `setAnalyticsCollectionEnabled` the app made, so native events follow the user's switch; keep `firebase_analytics_collection_enabled=false` in the manifest so nothing goes out before the app first runs. Only print in debug builds, as the Dart side does.
- One activity opened from many places (tile, widget, shortcut, notification): pass the source as an intent extra, and give each source its own `PendingIntent` request code. Same component and request code means one shared `PendingIntent`, and the last extras win.
- iOS extensions and App Intents have no Firebase: queue `{name, params}` in the App Group `UserDefaults`, capped (the newest 100), and let the app take and clear the queue when it starts or comes back, then log only names and values the app's own event list knows (the queue is writable by any target in the group).
- Links that open the app to do the work (widget, Control Center, quick action): add `from=<source>` and count in the app once the action is done. A link from an older widget, without `from`, is not counted.
- Count a send before an Undo wait if "the user asked" is the metric; say so in the event docs.
