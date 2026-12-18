---
name: flutter-release-install-keep-data
description: Put a new release build of a Flutter app on a tester's phone or tablet without wiping its data (saved progress, purchases kept on the device, settings). `flutter install` uninstalls the old app first. Use when installing a fresh build over an app someone already uses, on an iPhone, iPad or Android device, outside the stores.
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
