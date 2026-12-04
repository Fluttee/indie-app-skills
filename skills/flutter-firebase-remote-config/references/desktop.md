# Remote Config on macOS, Windows and Linux

Checked 2026-12-04 against the plugin sources of `firebase_core` 5.1.0, `firebase_remote_config` 7.0.1, `firebase_messaging` 17.0.1 and `firebase_crashlytics` 6.0.1, and firebase-ios-sdk 13.1.1. Marked where not run.

## Keep the mobile init as it is, add one for config

Widening the existing `initializeFirebaseApp()` to desktop starts everything gated on it there: crash reporting (`setCrashlyticsCollectionEnabled(true)` is a saved setting that beats the plist key), usage data, push. Add a separate `initializeFirebaseForConfig()` that the Remote Config start calls: mobile delegates to the existing init; macOS passes options; Windows behind a flag; Linux false. The desktop entry point must also start Remote Config and override the settings provider: it usually never did.

## macOS

- **Do not** copy `GoogleService-Info.plist` into the macOS bundle: `firebase_core`'s macOS plugin calls `FirebaseApp.configure()` at plugin registration when the file exists, before Dart runs, so every linked SDK starts and Dart no longer decides.
- When the macOS bundle id equals the iOS one, pass the iOS app's values as `FirebaseOptions` from Dart (`apiKey`, `appId`, `messagingSenderId`, `projectId`, `storageBucket`, `iosBundleId`). They are public client values, already committed in the iOS plist. Remote Config and Installations send the main bundle id header, so an iOS key restricted to that bundle id accepts them. Trade-off: macOS installs count as the iOS app in the console.
- Linked SDKs start when the default app is configured. Keep them off in `macos/Runner/Info.plist`:
  - `FIREBASE_ANALYTICS_COLLECTION_DEACTIVATED` true: off for good (no runtime opt-in). Use `FIREBASE_ANALYTICS_COLLECTION_ENABLED` false instead if the app may opt in later.
  - `FirebaseCrashlyticsCollectionEnabled` false (it still installs handlers and keeps reports on disk).
  - `FirebaseMessagingAutoInitEnabled` false: without it the plugin calls `registerForRemoteNotifications` right after a Dart init.
  - Remote Config and Installations do not read `FirebaseDataCollectionDefaultEnabled`.
- Sandbox: needs `com.apple.security.network.client` and `keychain-access-groups` (Installations uses the data-protection keychain). A build signed with Apple Development fetched fine (2026-12-04). An ad-hoc signed build likely fails with -34018 and falls back to defaults (not run).
- No splash on desktop: do not wait for a first fetch there, or the window shows seconds late on a new install.
- Update the privacy policy: the macOS app now sends the install id, app id, bundle id, version, country, language, OS version and time zone with each fetch.

## Windows

- `firebase_core`'s Windows `OptionsFromResource` is empty: options come from Dart only, and `Firebase.initializeApp()` without them throws.
- Needs a **Web app** in the Firebase project (`firebase apps:create WEB ...`, `firebase apps:sdkconfig WEB <id>`). Its API key must have no application restriction (the C++ SDK sends no referrer, package or bundle header); restrict it by API (Installations, Remote Config) instead. Not verified in the Cloud console.
- Risks found in the source: `InitializeApp` dereferences `App::Create` without a null check, so bad options crash natively outside Dart's try/catch; `onConfigUpdated` never fires; `setCustomSignals` is unimplemented; the first build downloads the C++ SDK zip unless `FIREBASE_CPP_SDK_DIR` points at the same version (matters for CI).
- Google describes the C++ desktop SDK as for development. Keep Windows behind a const flag until one run on a Windows PC, or use Remote Config's REST fetch from Dart (custom code: ask first).

## Linux

No FlutterFire plugin: the app runs on the build's values.
