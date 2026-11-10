---
name: flutter-crashlytics-privacy
description: Add Firebase Crashlytics to a Flutter app that handles private user content (clipboard, notes, messages) without sending that content in crash reports. Covers release-only collection, the native off switch, the switch that persists on the device, scrubbing exception messages before recordError, chaining FlutterError.onError with existing error hooks, the Android Gradle plugin and R8 mapping, and what to write in the privacy policy and Play Data safety. Use when the user asks to "add Crashlytics", "add crash reporting", or when a privacy-sensitive app needs crash reports.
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
- iOS needs a dSYM upload build phase (`flutterfire upload-crashlytics-symbols`) or native stacks stay addresses.

## 5. Policy and store

- Privacy policy: what a report holds (error type, stack, app version, device model and OS, an install id), that it excludes the user content, the provider, and retention (Crashlytics keeps crash data 90 days).
- Play Data safety: App info and performance > Crash logs and Diagnostics; Device or other IDs (the installation id). Purpose Analytics. See `store-listing-aso/references/data-safety.md`.
- Test the scrubbing with unit tests: a `FormatException` holding a secret goes out as its type only; the previous handler still gets the error when the recorder fails.
