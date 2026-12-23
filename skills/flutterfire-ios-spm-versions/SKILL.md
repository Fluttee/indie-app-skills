---
name: flutterfire-ios-spm-versions
description: Fix a Flutter iOS or macOS build that stops at "Xcode failed to resolve Swift Package Manager dependencies" because two FlutterFire packages (firebase_core, firebase_messaging, firebase_analytics, firebase_crashlytics, firebase_performance, ...) pin different `firebase-ios-sdk` versions. Use when `flutter run` on iOS fails with "Dependencies could not be resolved because '<plugin>-<version>' depends on 'firebase-ios-sdk' X and '<plugin>-<version>' depends on 'firebase-ios-sdk' Y", or after upgrading only some Firebase packages.
---

# FlutterFire iOS: one firebase-ios-sdk version for all plugins

Checked 2026-11-29: Flutter 3.50, firebase_core 5.1.0 / 5.2.0, firebase_messaging 17.0.1 / 17.1.0, firebase_performance 0.12.2, iOS simulator, Swift Package Manager on.

## Why it breaks

- With Swift Package Manager, each FlutterFire plugin's `ios/<plugin>/Package.swift` declares `firebase-ios-sdk` with `exact: firebaseSdkVersion` (for example `"13.2.0"`). No range: every Firebase plugin in the app must name the same SDK version.
- FlutterFire releases the plugins together, and each release moves all of them to the new SDK. Upgrading one plugin (or `flutter pub upgrade` hitting only some, or a caret range that holds one back) leaves them on two SDK versions.
- Android builds kept working with the same mismatch (seen in this check), so an Android-first app can carry it unnoticed until someone builds for iOS.

## Fix

1. Read the error: it names the two plugins and the two SDK versions.
2. See which SDK each locked plugin wants:
   ```bash
   rg -n "firebaseSdkVersion: Version" ~/.pub-cache/hosted/pub.dev/firebase_*-<locked version>/ios/*/Package.swift
   ```
3. Upgrade the plugins that lag to the release on the same SDK: `flutter pub upgrade firebase_core firebase_messaging` (name the lagging ones). Usually only `pubspec.lock` changes. Raise the caret floor in `pubspec.yaml` only if the range blocks it.
4. Run step 2 again: every plugin should print the same version. Then `flutter run -d <ios device>`.
5. Build Android too before shipping: the upgrade also moves the Android side of those plugins.

Prefer moving the lagging plugins up over moving the newer ones down: a downgrade can undo fixes and needs a lock pin.

## Newer releases use a range, and still clash

Checked 2026-12-23: firebase_messaging 17.2.0, firebase_analytics 13.2.0, firebase_crashlytics 6.2.0, firebase_performance 0.12.3, firebase_remote_config 7.2.0 and firebase_in_app_messaging 0.10.3 declare `from: "13.3.0"`. firebase_core 5.3.0 still pins `exact: 13.3.0`, and the releases before these pin `exact: 13.2.0`.

- One plugin added at its newest release next to older locked ones fails with `depends on 'firebase-ios-sdk' 13.3.0..<14.0.0 and ... 13.2.0`. `flutter pub get`, the analyzer, the tests and Android all pass, so build iOS after adding a Firebase plugin.
- The search in step 2 finds nothing in the newer packages: use `rg -n 'firebase-ios-sdk"|firebaseSdkVersion: Version'` instead.
- Raise all of them together in `pubspec.yaml`. An iOS simulator build passed with the set above.

## Not verified

- CocoaPods builds (SPM off): the podspecs pin the SDK through `firebase_core`, so the error text differs. Same idea, not tried here.
