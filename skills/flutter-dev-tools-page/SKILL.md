---
name: flutter-dev-tools-page
description: A debug/profile-only "Dev tools" page in a Flutter app to re-run first-run flows (onboarding, setup guide, checklists) without deleting the app, plus Android signing so a debug or profile build installs over the release build on a test phone and keeps its data. Use when a tester asks for a dev mode, when testing onboarding means reinstalling, or when a debug build will not install over the app on the phone.
---

# Dev tools page and test-phone builds

The goal is to test first-run flows again and again on a real phone without deleting the app. Deleting the app loses the sign-in, the PIN or the keys, and some of those cannot be typed back by an agent.

## 0. Before asking anything, look at the user's recent apps

Setup choices such as signing, build types or a dev page are usually made already in the user's other recent apps. Read their `android/app/build.gradle(.kts)` and their dev page, then do the same. Ask only when they disagree or none has it.

Also know what is on the test phone: debug, profile or release, and which key signed it. Check with `adb shell dumpsys package <applicationId> | grep -i signatures` and compare against `keytool -list -v -keystore ~/.android/debug.keystore -storepass android`.

## 1. Android signing: debug and profile with the upload key

Android refuses to install an app over one signed with another key. If the phone has a release build, which is signed with the upload key, then a plain `flutter run` or a profile APK fails, because both are signed with the debug key. The only way left is to uninstall, and that loses the data.

The fix is to sign debug and profile with the upload key when `key.properties` is there, and keep the debug key otherwise, so CI and other machines still build:

```kotlin
buildTypes {
    // Require the key file and its password, not only the property: a half
    // filled key.properties would otherwise break every debug build.
    val hasReleaseKeystore =
        keystoreProperties.getProperty("storeFile")?.let { file(it).exists() } == true &&
            keystoreProperties.getProperty("storePassword") != null
    debug {
        if (hasReleaseKeystore) {
            signingConfig = signingConfigs.getByName("release")
        }
    }
    // Flutter's Gradle plugin creates `profile` with initWith(debug) when the
    // plugin is applied, before this block runs: set it again here.
    getByName("profile") {
        if (hasReleaseKeystore) {
            signingConfig = signingConfigs.getByName("release")
        }
    }
    release {
        signingConfig = signingConfigs.getByName("release")
    }
}
```

After that, `flutter build apk --profile` followed by `adb install -r <apk>` replaces the release build in place and keeps the data. A profile build has release speed and still includes the dev page.

When the Gradle file does not do this yet, re-sign the finished APK instead of changing the build: `apksigner sign --ks <upload keystore> --ks-key-alias <alias> --ks-pass env:KSP --key-pass env:KP --out <copy.apk> app-profile.apk`, then `adb install -r <copy.apk>`. Read the passwords from `key.properties` into the environment, so they are never printed. `apksigner` is in `<sdk.dir>/build-tools/<version>/`, with `sdk.dir` in `android/local.properties`. The data stayed (verified 2026-12-25, Pixel 7a, build-tools 37).

This does not help against a build installed from Google Play: with Play App Signing, Play re-signs the app with its own app signing key, not the upload key (known Play behavior, not tested on a device here). Uninstall the Play build once; after that, local release, profile and debug builds replace each other.

When `flutter run` hits `INSTALL_FAILED_UPDATE_INCOMPATIBLE`, it uninstalls the old app by itself and installs again, so the data is lost without a prompt (seen 2026-11-29, Flutter 3.50).

Side effect: Google Sign-In and Firebase App Check on a debug build now see the upload key's SHA, which is already registered for release. The debug key's SHA is no longer used.

Verified 2026-11-28, Flutter 3.50.1, AGP Kotlin DSL, Samsung Galaxy A22: `getByName("profile")` resolves inside `buildTypes`, and the profile APK installed over a release build with `adb install -r`, still signed in with its history. The dev page was reachable in that build.

## 2. The page: debug and profile only

- `const devToolsAvailable = !kReleaseMode;`. `kReleaseMode` is a constant, so a release build drops the page and its strings.
- Add one entry row at the end of Settings > About, behind `if (devToolsAvailable)`. Subtitle: "Not in release builds". Do not say "debug only", because profile builds have the page too.
- The page's words are not translated, since only the team sees them.
- Run each action with the page locked (a `_busy` flag and a progress bar), then show the returned message or the error in a SnackBar.
- Not an action that opens a dialog and awaits it: the lock and the progress bar stay on while the dialog is open, and the endless progress bar makes `pumpAndSettle` time out in widget tests. Call it directly.

Actions that pay off for first-run flows:

| Action | What it does |
| --- | --- |
| Like a new install | Every reset below, then opens the setup guide now |
| Show onboarding | Pushes the onboarding screen as a route while signed in. Any exit pops it. No sign-out needed |
| Clear onboarding flag | Deletes the "seen" flag and sets the gate state to due |
| Open guide as after sign-in | Clears "done" and the saved step, computes the steps left, pushes the guide, then marks it done again, as the real start does |
| Clear step progress | Clears "copy sent/received", checklist closed and banner closed, and marks the install as fresh |

Actions that pay off for one-time screens (verified 2026-11-29):

| Action | What it does |
| --- | --- |
| Show each celebration | Opens the milestone dialog with sample text, no real data needed |
| Clear milestones | `clear()` on the once-only store, so the real screen celebrates again |
| Clear rating asks | `clear()` on the store that remembers which rating prompts were asked. The store's own quota still limits the real prompt |
| Send a test notification | Posts a local notification on the app's channel, with an empty payload so a tap only opens the app. Says so when notifications are off |
| Running config | Backend (sample data, fake or the server URL) and version. Tap copies, for bug reports |
| Allow full-screen ads now | Sets the ad pacing to "first seen one day ago" with no last interstitial, no ad-free time and no offer today, then preloads. The next exit that may show an interstitial shows it. The message says what is still needed (time on the screen, a touch) and when the server turns interstitials off (verified 2026-11-30, see `admob-ads-launch`) |
| Reset ad pacing | As on a new install: the first day without interstitials starts now |

For a game with levels, add "Unlock all levels": every level before the last that is not won gets 1 star, better results stay. Without it nobody can try level 80 on a phone. It overwrites real progress on that phone, so say so (verified 2026-12-25).

Give each once-only store an interface method `Future<void> clear()` that never throws, and test it on the real store (claim, clear, claim again).

Add a footer that says what cannot be reset: OS permissions, system toggles and linked devices are real. They change in the system settings.

## 3. Gotchas

- **Hot reload a `flutter run` started in the background.** It has no stdin for `r`. Send `kill -USR1 <pid>` for hot reload and `kill -USR2 <pid>` for hot restart, with the pid from `pgrep -f "flutter_tools.snapshot run"` (verified 2026-11-29, Flutter 3.50).
- **Never run two `flutter build` at once in one project.** Two profile builds that overlapped (the first started before an edit, the second after) left the old compiled Dart in place: later builds said "Built" but kept the old APK, even after `touch`, and the phone showed the old text. Deleting `.dart_tool/flutter_build/<hash>` was not enough, because Gradle still saw its Flutter task as up to date. Deleting `build/app/intermediates/flutter/<mode>` made it compile again (seen 2026-11-30, Flutter 3.50). Check the APK's modified time after a build that should have changed it.
- **A fresh install has no notification permission** on Android 13 and later. To test the notification action without the prompt: `adb shell pm grant <applicationId> android.permission.POST_NOTIFICATIONS`.

- **Do not `ref.invalidate` a notifier someone captured.** If a long-lived object (a sync engine, a service) took `ref.read(provider.notifier)` once, invalidating builds a new notifier. The old one keeps getting calls with `ref.mounted == false`, and every note it receives is dropped silently. Give the notifier a `reset()` that clears storage and sets `state` in place. Set `state` first, so the UI matches even when a storage delete throws.
- **A startup gate can undo the reset.** An onboarding gate that marks "seen" at start when a session exists brings the flag back on the next launch while signed in. Say so in the action's message, for example "Sign out now to see it. Reopening the app brings the flag back", or test it with "Show onboarding" instead.
- **Keep facts about the account.** "Another device seen" is true of the account. Clearing it can block steps that count only with another device, such as "a copy sent". Leave it alone.
- **Steps that depend on the OS** (notification permission granted, a system toggle on) stay done after a reset. That is expected: say it on the page and do not try to fake it.

Also verified on the same device: "Show onboarding" while signed in, "Like a new install" reopening the guide with only the steps left, and the Home checklist coming back after the reset.
