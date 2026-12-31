---
name: flutter-crashlytics-privacy
description: Add Firebase Crashlytics to a Flutter app that handles private user content (clipboard, notes, messages) without sending that content in crash reports. Covers release-only collection, the native off switch, the switch that persists on the device, scrubbing exception messages before recordError, chaining FlutterError.onError with existing error hooks, the Android Gradle plugin and R8 mapping (or running without the plugin and google-services.json), Analytics and Performance next to it, what to write in the privacy policy and Play Data safety, and turning on the crash emails, which are off by default. Use when the user asks to "add Crashlytics", "add crash reporting", "why did I get no email about a crash", or when a privacy-sensitive app needs crash reports.
---

# Crashlytics without user content

Checked 2026-11-10 with `firebase_crashlytics` 6.0.1, the Crashlytics Gradle plugin 3.0.8 and AGP 9.1 (a release app bundle built, the mapping file id injected). Firebase starts on Android and iOS only in the app it was checked in; desktop sends nothing.

## Activation triggers

- "Add Crashlytics", "add crash reporting", "why did the app crash for testers".
- An app with end-to-end encryption or private text that wants crash reports.

## 1. Collection off by default, on from Dart in release

- Native config off, so nothing goes out before Dart decides:
  - Android `AndroidManifest.xml`, in `<application>`: `<meta-data android:name="firebase_crashlytics_collection_enabled" android:value="false"/>`
  - iOS `Info.plist`: `FirebaseCrashlyticsCollectionEnabled` = `false`
- After `Firebase.initializeApp` succeeds: `await FirebaseCrashlytics.instance.setCrashlyticsCollectionEnabled(kReleaseMode)`.
- **The switch persists across runs** (the plugin's doc: "it persists across runs of the app"; Android reads it from SharedPreferences before the manifest). So pass `kReleaseMode`, not `true` only in release: a debug build run on a device that once ran a release build would otherwise keep sending native crashes.
- Not verified: whether a native crash before the Dart call on the very first release launch is kept or dropped (it is at most one launch).

## 2. Scrub before `recordError`

`recordError` sends `exception.toString()`. Many messages quote their input: `FormatException` (the source), `ArgumentError.value` (the value), `PlatformException` (what the plugin said), `RangeError('any text')`, `NoSuchMethodError` (the receiver). Pass a small wrapper object whose `toString` is:

- the runtime type, always;
- the message only for `TypeError` (type names), `StateError` thrown by the app's own static texts (check every `StateError(` in `lib/` for interpolation), and a `RangeError` with a non-null `invalidValue` (`RangeError(invalidValue: _?)`, which covers `IndexError`);
- nothing else.

Also: `reason` = `details.library` only; no `information` (diagnostics can quote widget text); `printDetails: false` when the app's own hook already logs; never call `log` or `setCustomKey` with user data; no `setUserIdentifier` unless the privacy policy says so.

Native crashes (Kotlin, Java, Swift, NSException) go out with their own message, which Dart cannot scrub. Check the app's own native code puts no user content in exception messages, and say "crash reports leave out what you copied" only after that check.

## 3. Chain the error handlers

- If the app already sets `FlutterError.onError` and `PlatformDispatcher.instance.onError` (logging), install the reporter after them, wrapping `FlutterError.onError` and calling the previous handler. Route uncaught `PlatformDispatcher` errors through `FlutterError.reportError` so one wrapper sees both.
- The wrapper must never throw: `try { record(...).catchError((_) {}); } on Object catch (_) {}`, then call the previous handler.
- Guard against a second install (start-up retries).
- `fatal: true` matches FlutterFire's `recordFlutterFatalError`, but it counts every caught framework error as a crash in the crash-free rate. Pick on purpose.

## 4. Android build

- `settings.gradle.kts`: `id("com.google.firebase.crashlytics") version "3.0.8" apply false`; apply it in `app/build.gradle.kts` next to `com.google.gms.google-services` (both only when `google-services.json` exists, if the app supports builds without Firebase).
- With R8 on, the plugin injects a mapping file id (`build/app/generated/res/injectCrashlyticsMappingFileIdRelease/`) and uploads the mapping after a release build; the build needs the network. Not verified: that the upload reached the console (look for the mapping in Crashlytics after the first report).
- **Without the plugin and `google-services.json`** (Firebase started from Dart with `FirebaseOptions`, for example from `.env`): Crashlytics Android 21.0.1 throws "The Crashlytics build ID is missing" at start, because only the plugin writes the build id resource. Add `android/app/src/main/res/values/crashlytics.xml` with `<bool name="com.crashlytics.RequireBuildId">false</bool>`. Checked 2026-11-27 against the strings in the 21.0.1 aar and a debug APK build; not yet seen on a device or in the console. Trade-off: no mapping upload, so obfuscated native stacks stay unreadable (Dart stacks are fine unless built with `--obfuscate`).
- **Dart options and `google-services.json` together** work: `firebase_core` (5.1.0) reuses the native default app when the Dart `FirebaseOptions` have the same `apiKey` (it compares only `apiKey`, `databaseURL` and `storageBucket`), else it throws `duplicate-app`. So an app that starts Firebase from `.env` can add `google-services.json` for the same Firebase app just to get the plugins. Checked 2026-11-27 on an Android phone: Crashlytics 21.0.1 started with no build id error and Dart start-up went on. Fetch the file with `firebase apps:sdkconfig ANDROID <app id> --project <project id>`.
- iOS needs a dSYM upload build phase (`flutterfire upload-crashlytics-symbols`) or native stacks stay addresses.
  - `Crashlytics/run` uploads in the background with its output hidden, so a passing build does not prove the upload. Check by hand: `build/ios/SourcePackages/checkouts/firebase-ios-sdk/Crashlytics/upload-symbols -gsp ios/Runner/GoogleService-Info.plist -p ios build/ios/Release-iphoneos/Runner.app.dSYM` (2026-12-30).
- **That phase can break `flutter build ipa` with Swift Package Manager**: Flutter keeps the package checkouts in `<project>/build/ios/SourcePackages`, but an archive runs with `$BUILD_DIR` and `$BUILD_ROOT` under DerivedData, so a script that looks only there fails with "Could not find the Crashlytics upload symbols script" and the archive stops. Also check `"$PROJECT_DIR/../build/ios/SourcePackages/checkouts/firebase-ios-sdk/Crashlytics/run"`. An older DerivedData copy of the checkouts can hide this until DerivedData is reset. Checked 2026-11-28 with flutterfire_cli 1.5.0: the archive passed after adding that path. Not yet seen: the dSYMs in the Crashlytics console.

## 5. Analytics and Performance next to it

One "Share usage data" switch can drive all three (checked 2026-11-27 with `firebase_analytics` 13.0.1, `firebase_performance` 0.12.1):

- Manifest meta-data `false` until Dart applies the saved choice: `firebase_analytics_collection_enabled`, `google_analytics_adid_collection_enabled`, `google_analytics_default_allow_ad_personalization_signals`, `google_analytics_automatic_screen_reporting_enabled` (activity names say nothing in Flutter), `firebase_performance_collection_enabled`, `firebase_crashlytics_collection_enabled`.
- No ads: remove the `com.google.android.gms.permission.AD_ID` permission the Analytics SDK merges in (`<uses-permission ... tools:node="remove"/>`), and `setConsent` with every ad consent false.
- Apply in this order, each step in its own try (one failing must not stop the others): `setAnalyticsCollectionEnabled`, `setConsent(analyticsStorageConsentGranted: on, ...)`, `setPerformanceCollectionEnabled`, `setCrashlyticsCollectionEnabled` plus `deleteUnsentReports()` when off. Keep `FirebaseX.instance` getters inside the try too, so `start()` really never throws.
- `on = choice && kReleaseMode`, set before the first await, so a crash during start-up is not sent against the user's choice.
- Screens: log the go_router route pattern (`router.state.fullPath`, which is the pushed route's pattern too) from a `routerDelegate` listener, never the location (it holds ids). `router.state` throws on an empty match list (unknown deep link): catch it.
- Hide the switch on builds with no Firebase (provider returns null) instead of a switch that does nothing.
- Default on without a prompt is a legal choice for the owner: in the EEA, UK and similar places analytics usually needs opt-in. Write the choice down.
- Without the Performance Gradle plugin there are no automatic network traces (only app start and screen rendering), so backend URLs do not reach Firebase.

## 6. Policy and store

- Privacy policy: list what Analytics adds on its own too: automatic events (first open, sessions, engagement), language, rough location from the IP, an app instance id; Crashlytics adds device state (memory, storage, battery). Set Analytics data retention in the console (2 or 14 months; prefer 14, see `flutter-firebase-usage-data-opt-in`) before the policy says so.
- Privacy policy: what a report holds (error type, stack, app version, device model and OS, an install id), that it excludes the user content, the provider, and retention (Crashlytics keeps crash data 90 days).
- Play Data safety: App info and performance > Crash logs and Diagnostics; Device or other IDs (the installation id). Purpose Analytics. See `store-listing-aso/references/data-safety.md`.
- Test the scrubbing with unit tests: a `FormatException` holding a secret goes out as its type only; the previous handler still gets the error when the recorder fails.

## 7. Turn on the crash emails

Checked 2026-12-30 in the Firebase console on eight projects.

- **Emails about new issues are off by default.** A new project emails only trending issues and regressions; "New fatal issues", "New non-fatal issues" and "New ANR issues" say "None selected". So the first crash of an app reaches nobody until someone opens the console.
- Turn them on in Project settings > Alerts > Crashlytics (`https://console.firebase.google.com/project/<project id>/settings/alerts`): pick Email for the three rows. The choice is **per app**: do it for the Android app, then pick the iOS app in "Select an app" and do it again. iOS has no ANR row. Reload the page to check it was saved.
- The emails go to the Google account signed in to the console, and each member sets their own. Check it is an inbox the owner reads.
- An issue that was already there before the switch is not "new": look at the open issues once by hand when turning it on.
- One email per new issue, not per crash. No Slack, Discord or Cloud Function is needed for this.
- What the Crashlytics page says when it is empty: "Add SDK" means no build has reported yet (normal before release); "App detected and we're waiting for a crash" means the SDK works and nothing has crashed.
- iOS: a "Missing dSYM" row in the dSYMs tab names the version and UUID. `dwarfdump --uuid <archive>/dSYMs/*.dSYM` tells whether a kept archive has it. Upload it from there, and keep the archive of each store build until the upload phase (section 4) is in place.

## 8. Read an issue before calling it a crash

- With `fatal: true` on every uncaught Dart error, an issue marked "Crash" may be an error the user never saw. Read the stack first. Example (2026-12-28): a cubit's `emit` after the screen closed (`Cannot emit new states after calling close`), from an await that finished late. Fix: check `isClosed` after each await, before `emit`.
- `CrashedByAdbException: shell-induced crash` is your own `adb shell am crash`, not a user. Close it.

## 9. Prove it works before trusting an empty console

Checked 2026-12-31 with `firebase_crashlytics` 6.1.0 (Android SDK 21.1.1) on an Android 13 phone, with the Gradle plugin and `google-services.json`. Not checked on iOS.

- Use a throwaway entry file outside `lib/` (for example in the git-ignored `build/`) that awaits the app's own `main()`, then uses timers to raise one `FlutterError.reportError` and one uncaught `throw StateError(...)`. The app's real hooks and switch are tested, and no app code changes.
- Build with `flutter build apk --release -t build/<probe>.dart --build-name=0.0.1`, so the fake errors are easy to filter out. It writes over `app-release.apk`: move it away after.
- The phone has a debug build whose data must stay: sign the probe again with the debug keystore (`apksigner sign --ks ~/.android/debug.keystore`), then `adb install -r`. Put the old APK back the same way.
- `adb shell setprop log.tag.FirebaseCrashlytics DEBUG` and `log.tag.TransportRuntime DEBUG`, then read logcat: `data collection ENABLED by API`, `Logging app exception event to Firebase Analytics`, then `CctTransportBackend: Status Code: 200` for `crashlyticsreports-pa.googleapis.com`.
- The console still said "waiting for a crash" right after the 200 and showed the issues a few minutes later.
- `recordError(fatal: true)` also logs `app_exception` in Analytics, so compare the two. Analytics can hold an `app_exception` that Crashlytics never shows; cause not known.
