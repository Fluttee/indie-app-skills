---
name: flutter-firebase-auth-providers
description: Email, Google and Apple sign-in for a Flutter app with Firebase Auth only (no google_sign_in package), with config read from Dart only, delete account that passes App Store review, and testing the flows on the iOS simulator. Covers the iOS URL scheme that signInWithProvider needs, Apple token revoke on delete, re-auth before delete, error codes under email enumeration protection, the Keychain session that survives a reinstall, and the CocoaPods end for Firebase. Use when adding Firebase Auth sign-in or delete account to a Flutter app, or when signInWithProvider fails on iOS.
---

# Firebase Auth providers in Flutter

Checked 2026-11-13 on Flutter 3.50.0, `firebase_core` 4.15.2, `firebase_auth` 6.7.1, Firebase Apple SDK 12.19.3 (CocoaPods), iOS simulator. Items marked **(not verified)** were not tested yet.

Placeholders: `<bundle id>`, `<udid>`, `<ReversedClientId>` (the `REVERSED_CLIENT_ID` from `GoogleService-Info.plist`).

## Config from Dart only

- `flutterfire configure` writes `lib/firebase_options.dart`. `Firebase.initializeApp(options: DefaultFirebaseOptions.currentPlatform)` is enough: no `google-services` Gradle plugin, no plist in the Xcode target.
- flutterfire also adds the Gradle plugin lines and a pbxproj reference to `GoogleService-Info.plist`. Revert them if config should come from Dart only.
- iOS logs `Could not locate configuration file: 'GoogleService-Info.plist'` at launch. Harmless when Dart initializes the app (verified: sign-in works).
- Enable the Google provider in the console before running flutterfire, so `iosClientId` is in the options.
- flutterfire needs the `xcodeproj` Ruby gem: `gem install --user-install xcodeproj` if it fails with `cannot load such file -- xcodeproj`.
- For an open-source repo, gitignore `lib/firebase_options.dart`, `firebase.json`, `GoogleService-Info.plist` and document the flutterfire step.

## Google with signInWithProvider (no google_sign_in)

`FirebaseAuth.instance.signInWithProvider(GoogleAuthProvider())` opens a browser sheet. Trade-off against `google_sign_in`: no extra package, but a web sheet instead of the native account picker.

iOS needs a URL scheme for the callback (from the Firebase docs; not tried without one). Keep the value out of git with an optional xcconfig:

- `ios/Flutter/Firebase.xcconfig` (gitignored): `FIREBASE_URL_SCHEME = <ReversedClientId>`
- `ios/Flutter/Debug.xcconfig` and `Release.xcconfig`: `#include? "Firebase.xcconfig"` (the `?` makes it optional)
- `Info.plist`: `CFBundleURLTypes` > `CFBundleURLSchemes` > `$(FIREBASE_URL_SCHEME)`

Verified: the button opens `accounts.google.com` on the simulator. A full sign-in with a real account: **not verified**. Firebase docs also mention an `app-<encoded app id>` scheme as the fallback when no reversed client ID is registered **(not verified)**.

Android needs the SHA-1 of the signing key in the Firebase Android app. Without it (verified on a device, Android 13, release APK): `GenericIdpActivity` opens and closes at once, logcat shows `[GetAuthDomainTask] Error getting project config. Failed with INVALID_CERT_HASH 400`, and Dart gets `FirebaseAuthException` with code `invalid-cert-hash`. Map that code to a short message, or the user only sees a generic error. A full Google sign-in on Android with the SHA-1 added: **not verified**.

## Apple

- `signInWithProvider(AppleAuthProvider()..addScope('email'))`.
- Needs the Sign in with Apple capability on the App ID and `Runner.entitlements` with `com.apple.developer.applesignin` = `[Default]`, plus `CODE_SIGN_ENTITLEMENTS = Runner/Runner.entitlements` in the three Runner build configs. Building for the simulator works without a provisioning profile.
- App Store guideline 4.8: an iOS app with Google sign-in must offer Apple (or an equivalent).

## Delete account

Guideline 5.1.1(v): apps with account creation must let users delete the account in the app, and apps with Sign in with Apple should revoke the Apple token.

| Provider | Flow |
|---|---|
| `password` | Ask for the password, `reauthenticateWithCredential(EmailAuthProvider.credential(...))`, then `delete()`. Verified: a wrong password stops the delete with `invalid-credential`. |
| `apple.com` | `reauthenticateWithProvider(AppleAuthProvider())`, read `additionalUserInfo?.authorizationCode`, `revokeTokenWithAuthorizationCode(code)`, then `delete()`. The code comes only from the native iOS flow **(not verified on a device)**. |
| others (Google) | Try `delete()`. On `requires-recent-login`, `reauthenticateWithProvider(GoogleAuthProvider())` and retry **(not verified)**. |

Delete local data for that user after the account delete succeeds, in its own try/catch, so a local failure does not report the account delete as failed. Capture providers and the uid before the first `await`.

## Errors

- New projects have email enumeration protection on. Unknown email and wrong password both return `invalid-credential` (verified). Map `invalid-credential`, `wrong-password`, `user-not-found` and `INVALID_LOGIN_CREDENTIALS` to one message.
- Native failures can come as `PlatformException`, not `FirebaseAuthException`. Catch both, then `Object`.
- Cancel codes seen in the plugins: `canceled`, `web-context-canceled`, `web-context-cancelled`, `user-cancelled`. Which one each platform sends: **not verified**. Stay silent on them.

## Session survives a reinstall on iOS

Firebase keeps the session in the Keychain, which iOS keeps after the app is deleted. SharedPreferences is wiped. Seen on the simulator across `flutter test integration_test` runs, which reinstall the app: the next run started signed in but on onboarding, so the local "onboarding done" flag was gone while the session was kept (inferred from the screen that appeared, not checked separately). Route from the auth state and treat missing local flags as "show onboarding", or sign out on the first launch if a fresh install should start signed out.

## Navigation from the auth state

Listen to `userChanges()` once at the app root and `pushNamedAndRemoveUntil` with a navigator key. Skip events where the uid did not change: `userChanges()` also fires on profile updates (display name). Screens then only call the service and do not navigate after sign-in or sign-out.

## Testing on the iOS simulator

- `integration_test` with `flutter test integration_test/<file>.dart -d <udid> --dart-define-from-file=.env` drives the real app against a real Firebase project. Use `email@example.com` and delete the account at the end; at the start, sign in and delete a leftover account from a failed run.
- Do not use `pumpAndSettle` with live network calls. Pump in a loop until the finder matches, with a timeout.
- While the Google web sheet covers the app, Flutter stops producing frames and `tester.pump` hangs (Apple not tried). Test only that the sheet opens (screenshot with `xcrun simctl io <udid> screenshot`), then stop the run.
- Route transitions can briefly show two copies of a screen after sign-out: wait a second before `tap` on a text finder.

## Firebase on CocoaPods

`pod install` with FirebaseCore 12.19.3 warns that Firebase moves to Swift Package Manager and new versions are not published to CocoaPods after October 2026. Existing versions keep working. Plan the move to SPM (Flutter `--enable-swift-package-manager`) **(not tried)**. A new Firebase version may also need `pod install --repo-update`.
