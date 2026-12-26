---
name: flutter-release-install-keep-data
description: Put a new release build of a Flutter app on a tester's phone or tablet without wiping its data (saved progress, purchases kept on the device, settings). `flutter install` uninstalls the old app first. Also how to put a test build beside a Google Play install that no local build can replace. Use when installing a fresh build over an app someone already uses, on an iPhone, iPad or Android device, outside the stores.
---

# Install over an app without losing its data

## The trap

`flutter install` removes the app before installing: it prints `Uninstalling old version...`. On iOS, uninstalling deletes the app's container, so saved games, settings and anything kept only on the device are gone. Checked 2026-12-11 with Flutter 3.50.1 on an iPad (iOS 17). On Android it prints the same line (the data loss there was not checked yet).

## Install in place instead

iOS (a device already registered in the team):

```sh
flutter build ios --release
xcrun devicectl device install app --device <device-id> build/ios/iphoneos/Runner.app
xcrun devicectl device process launch --device <device-id> <bundle-id>
```

`devicectl device install app` replaces the app and keeps its container, as an App Store update does (not yet checked by reopening the app after it). Get the id from `flutter devices` or `xcrun devicectl list devices`.

Android:

```sh
flutter build apk --release
adb install -r build/app/outputs/flutter-apk/app-release.apk
```

`-r` replaces the app and keeps its data. The signing key must match the installed one, or the install fails with `INSTALL_FAILED_UPDATE_INCOMPATIBLE` (then only uninstalling helps, which wipes the data). Checked 2026-12-11 on Flutter 3.50.1 with a release APK signed by the same upload key.

## Before installing over a tester's app

- Check the signing: a debug build over a release build (or the reverse) has a different key on Android, and a different team or profile can fail on iOS. On Android, `adb shell dumpsys package <app-id> | grep pkgFlags` shows `DEBUGGABLE` when a debug build is installed: install a debug build over it (`flutter build apk --debug`, same Mac's debug key), which keeps the data. Checked 2026-12-12 on Flutter 3.50.1.
- See where the installed app came from: `adb shell pm list packages -i <app-id>` prints `installer=com.android.vending` for a Play install (signed by Play, so no local build can replace it) and `installer=null` for a sideloaded one. A profile APK (`flutter build apk --profile`) is signed with the debug key: `adb install -r` of it over a sideloaded debug-key build succeeded and kept the data (checked 2026-12-18, Flutter 3.50.1, Android 13 phone).
- If the data matters and you are not sure, ask first: a wipe cannot be undone.

## The Play build is on the phone: test beside it

No local build can replace a Play install, so give the test build its own ID and leave the real app alone (checked 2026-12-24, Flutter 3.50.4, Android 17, debug APK next to a Play install):

1. Work in a temporary `git worktree`, so none of this reaches the branch.
2. Change `applicationId` in `android/app/build.gradle.kts` (e.g. add `.sample1`) and `android:label`, so the owner can tell the icons apart. `namespace` stays.
3. The Google Services plugin then stops with `No matching client found for package name`. Put placeholder values for the new ID in `google-services.json`: the build passes, and the test build cannot write to the real Firebase project. The API key must keep the real format (`AIza` + 35 characters, e.g. all zeros): any other text builds fine but crashes at start in `FirebaseInitProvider` with "Please set a valid API key" (seen 2026-12-25).
4. Run it on fake data (a `--dart-define`). Real sign-in, push and anything tied to the real ID cannot be tested this way: use an internal testing release for those.
5. `flutter build apk --debug --target-platform android-arm64 --build-name <new version>`, then `adb install`. One ID per state to show (one build each) lets the owner look around without adb. The second build took 44 s against 128 s for the first.
6. When tapping by `adb`, check `dumpsys window | grep mCurrentFocus` before every tap: Back on the first screen leaves the app, and the next tap lands in whatever app is behind it. A black screenshot usually means the phone is locked.
7. `adb shell cmd locale set-app-locales <id> --locales vi` sets the language of that app only (Android 13+). `pm clear <id>` resets it, so set it again after each clear (seen 2026-12-26, Android 17).
