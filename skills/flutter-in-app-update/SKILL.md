---
name: flutter-in-app-update
description: Add in-app updates to a Flutter app on Android (Google Play In-App Updates) and iOS (App Store lookup plus the store page shown over the app) with one package, plus a Remote Config minimum build that forces old builds to update. Covers what each store compares, why iOS should not check by itself, how long the Android prompt should wait so it does not nag, TestFlight builds, timeouts and the error codes to map. Use when the user asks for "in-app update", "force update", "check for updates", or "minimum version".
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
- On iOS, only gate when the app has its App Store id in config. When the lookup fails (offline, not sold in that country) and no id is set, Update has no page to open, and the user is locked out.
- On Android, when the immediate update returns `inAppUpdateFailed` or throws (not installed from Play), open the Play listing (`https://play.google.com/store/apps/details?id=<package>`) instead of leaving the button dead. Do the same when the check says there is no update (a staged rollout, or a minimum raised too early). Not after `userCanceled`.
- When the store page does not open either, let the user into the app with a message: the block has no way out then.
- Draw the block above the Navigator (a `Stack` in `MaterialApp.builder`: the app, a `ModalBarrier`, the dialog), not with `showDialog`. Covered by widget tests, not seen on a device yet (2026-12-24, Flutter 3.50.4):
  - The context of `MaterialApp.builder` has no Navigator, so `showDialog` from it throws. If a `try` around the launch check hides that, the block never shows and nobody notices. Test it in the real app widget, not with a `home:` page.
  - A dialog is a route: a deep link, a notification or `router.go` puts a page over it or removes it, and the back button closes it even with `barrierDismissible: false`.
  - Wrap the app under it in `ExcludeFocus` and `ExcludeSemantics`, and return true from `didPopRoute` while blocked. Android's predictive back swipe does not ask `didPopRoute`: it can still pop a page under the block (read in the source), the block stays.
  - Snack bars are under the block. Show the download and install news in the block's own text, and do not let a check that ends later overwrite a newer install event.

## 7. A flexible update that already finished downloading

Read in the 4.1.0 Dart and Kotlin source and covered by unit tests with fakes (2026-11-30). **Not seen on a device yet.**

- Play keeps a downloaded but not installed update across app runs. `checkUpdateAndroid()` then still reports `updateAvailability: updateAvailable`, with `installStatus: downloaded`. Check `installStatus` first and return a separate "downloaded" result. Starting the flexible flow again would ask the user again for an update that is already on the phone.
- On "downloaded", offer a restart (a snackbar with a Restart action, or a Settings row) that calls `completeUpdateAndroid()`.
- For a download started in this run, listen to `installStateStreamAndroid` and offer the restart when the status becomes `downloaded`.
- `completeUpdateAndroid()` can throw. Return a bool from the service's install call and show "could not install" on false.
- Check on every start, so a finished download is offered at once. Only the prompt for a new download waits (section 8).

## 8. Do not prompt on every start

Decided and covered by unit tests with fakes on `in_app_update_flutter` 3.0.0 (2026-12-14). **Not seen on a device yet.**

- Most Android phones have Play auto-update on, and it installs new versions by itself within a few days. Starting the flexible flow as soon as a release is out asks people who would be updated anyway, every time they open the app. A once-a-day stamp still asks every day after they say no.
- Ask only when `clientVersionStalenessDays` (the days the Play Store on that device has known about the update, from `checkUpdateAndroid()`) is at least N. Google's guide uses this field for the same purpose. Treat `null` as 0, so it waits.
- When the flow returns `userCanceled` ("No thanks", or backing out of the immediate screen), save the time on disk and keep the automatic check quiet for M days. Keep it on disk: an in-memory cooldown resets on every cold start.
- Do not wait for: a manual "Check for updates" tap, a download that is in progress or finished, a build below the forced minimum, or an immediate (full-screen) mode switched on from remote config, which is a deliberate push to everyone.
- Return a separate "postponed" result with no snackbar or message, so the UI stays silent.
- Put N and M in remote config with ranges (for example N 0 to 365, M 0 to 90, both 7 by default). 0 means ask at once. A hotfix that must reach everyone goes through the forced minimum, not through N.
- Play's `updatePriority` (0 to 5) could skip the wait for urgent releases, but it can only be set through the Play Developer Publishing API, not in the Play Console. Not tried.

## Checklist

- [ ] Service interface with Play, App Store and no-op implementations, chosen by `defaultTargetPlatform` (`kIsWeb` → no-op)
- [ ] `APP_NOT_FOUND`, `installedNewer`, `updateIncompatible` → up to date
- [ ] Timeouts on the checks and on `showUpdateForIos`
- [ ] No automatic check on iOS
- [ ] Per-platform minimum build keys; iOS minimum raised only after a higher version name is live
- [ ] iOS forced gate only when the App Store id is set; Android falls back to the Play listing
- [ ] `installStatus == downloaded` checked before `updateAvailability`, with a restart offer; `completeUpdateAndroid()` failure shown
- [ ] Check on every start; the automatic prompt waits for N days of staleness and M days after a "No thanks" (saved on disk); manual, downloaded and forced paths do not wait
- [ ] Not verified: the iOS page and forced gate on a real device with the app live on the App Store
