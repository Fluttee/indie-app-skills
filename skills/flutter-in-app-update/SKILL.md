---
name: flutter-in-app-update
description: Add in-app updates to a Flutter app on Android (Google Play In-App Updates) and iOS (App Store lookup plus the store page shown over the app) with one package, plus a Remote Config minimum build that forces old builds to update. Covers what each store compares, why iOS should not check by itself, TestFlight builds, timeouts and the error codes to map. Use when the user asks for "in-app update", "force update", "check for updates", or "minimum version".
---

# In-app update on Android and iOS

Checked 2026-11-21 with `in_app_update_flutter` 4.1.0 by reading its Dart and native source and with unit tests against fakes. Android ran on Play test tracks. **Not verified on an iPhone yet**: the iOS path only works once the app is live on the App Store.

## Activation triggers

- "Add in-app update", "force users to update", "Check for Updates button", "minimum supported build".
- A Flutter app on Play and the App Store that wants one update service for both.

## 1. One service, a store per platform

Wrap the package behind an interface, so the UI and the tests use fakes:

- Android: `checkUpdateAndroid()`, then `startFlexibleUpdateAndroid()` (download in the background, then `completeUpdateAndroid()` restarts) or `startImmediateUpdateAndroid()` (full screen). These work only for an app installed from Play. A debug or side-loaded build gets an error: map it to "unavailable" or "failed", never crash.
- iOS: `checkUpdateIos()` asks Apple's iTunes lookup by bundle ID in the device's storefront country. On `updateAvailable`, `showUpdateForIos(appStoreId: info.appStoreId)` shows the App Store page (SKStoreProductViewController) over the app.
- Desktop and web: a no-op service. Desktop builds link to their release page instead.

## 2. What each store compares

- Play compares the **version code** (the build number).
- The iOS lookup compares **`CFBundleShortVersionString` only** (the version name), never `CFBundleVersion`. A new build with the same version name is not an update to the App Store check.
- So a Remote Config minimum build for iOS (read against `CFBundleVersion`) must only be raised once a build with a **higher version name** is live on the App Store. Otherwise users on the old build are told to update, and the store says there is nothing newer.
- Keep the minimum per platform (`min_build_android`, `min_build_ios`). Build numbers differ between stores, and one key would lock the wrong platform. Accept positive ints only, and treat anything else as no minimum.

## 3. iOS: no automatic check

- Android can check once a day by itself and offer a flexible update.
- On iOS, only check when asked (a Settings "Check for Updates" row, or a build below the minimum). The App Store updates apps by itself, and opening its page unasked is bad UX.
- Give the service a `checksByItself` flag (true for Play, false for the App Store) so the daily check skips iOS.

## 4. TestFlight and not-yet-released apps

- Before the app is on the App Store, or in a country where it is not sold, the lookup throws `PlatformException` with code `APP_NOT_FOUND`. Map it to "up to date": TestFlight updates its own builds.
- A TestFlight or Xcode build newer than the store returns `installedNewer`. A version this iOS cannot run returns `updateIncompatible`. Both mean "up to date".
- Other codes seen in the source: `NETWORK_ERROR`, `STOREFRONT_UNAVAILABLE`, `STORE_NOT_LOADED`. Map them to "failed" ("could not check").

## 5. Timeouts

- Wrap `checkUpdateIos()` / `checkUpdateAndroid()` in a timeout (about 15 s): offline lookups can hang.
- `showUpdateForIos` first loads the product from the App Store, then completes once the page is presented. It does not wait for the user. Give it a longer timeout (about 4x the check).
- No timeout on Play's `startFlexibleUpdateAndroid` / `startImmediateUpdateAndroid`: they return when the user answers Play's prompt (immediate mode waits for the whole install).

## 6. Forced update gate

- When the running build is below the platform's minimum, show a blocking screen with one Update button. It runs the immediate update on Android and the store page on iOS.
- A fallback "open the store listing" link only makes sense on Android (a Play URL). On iOS, the store page from step 1 is that link.

## Checklist

- [ ] Service interface with Play, App Store and no-op implementations, chosen by `defaultTargetPlatform` (`kIsWeb` → no-op)
- [ ] `APP_NOT_FOUND`, `installedNewer`, `updateIncompatible` → up to date
- [ ] Timeouts on the checks and on `showUpdateForIos`
- [ ] No automatic check on iOS
- [ ] Per-platform minimum build keys; iOS minimum raised only after a higher version name is live
- [ ] Not verified: the iOS page and forced gate on a real device with the app live on the App Store
