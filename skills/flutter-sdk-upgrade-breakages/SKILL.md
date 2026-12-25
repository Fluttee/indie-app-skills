---
name: flutter-sdk-upgrade-breakages
description: What to do when a Flutter app stops building right after a Flutter or Dart SDK upgrade with a compile error inside a package in the pub cache (`~/.pub-cache/hosted/...`), such as `Member not found` or `Method not found` for an SDK API. Covers finding the release that fixes it, why `flutter pub upgrade` may not reach it (retracted versions, the caret range), raising the SDK floor, and checking the bump. Also lists known breakages per SDK version, starting with Flutter 3.50 / Dart 3.14: `nativeapi` / `nativeapi_flutter`, the `material_ui` / `cupertino_ui` migration, and the Android Gradle 9 / AGP 9 minimums.
---

# Flutter SDK upgrade breakages

After a Flutter upgrade, `pubspec.lock` still pins the old package versions. A package that used an SDK API the new SDK removed then fails to compile, even when the app never calls that API: importing the library is enough.

## Steps

1. Read the error path: `~/.pub-cache/hosted/pub.dev/<package>-<version>/...` names the package and the locked version. Check the app does not use the broken symbol itself (`rg -n "<symbol>" lib`).
2. List the newer releases with their SDK floor and retracted flag:
   ```sh
   curl -s https://pub.dev/api/packages/<package> | python3 -c "import json,sys;d=json.load(sys.stdin);[print(v['version'],v.get('published','')[:10],v['pubspec'].get('environment'),'retracted' if v.get('retracted') else '') for v in d['versions'][-6:]]"
   ```
   Read the CHANGELOG of the candidate release (download `https://pub.dev/api/archives/<package>-<version>.tar.gz` into a scratch folder) and grep its `lib/` for the broken symbol.
3. Dry-run before touching files:
   - Same major range: `flutter pub upgrade --dry-run <package> ...`
   - New range: `flutter pub add --dry-run '<package>:^X.Y.Z' ...`
4. Pub never picks a retracted version and stays inside the caret range. If the fix is in a retracted patch and was re-released as a new minor (`0.5.x` to `0.6.0`), `pub upgrade` stops at the last good patch that still has the bug: bump the constraint in `pubspec.yaml`.
5. If the fixed release needs the new SDK, raise `environment` (`sdk:` and `flutter:`) to match, so `pub get` fails early with a clear message on a machine with an older Flutter. Tell the team they must upgrade Flutter.
6. Check: `flutter analyze` (errors and warnings), the full test suite, and a build of each affected platform. If `analysis_options.yaml` has a YAML parse error, `flutter analyze` reports only that error and silently skips the lint rules (seen 2026-11-30, Flutter 3.50.1: `directives_ordering` showed up only once the file parsed). Fix the file, or analyze a copy of `lib`/`test` with a valid config, before trusting "No issues".
7. To align the platform folders (`android/`, `ios/`, `macos/`, `web/`) with the new SDK, generate a fresh template and diff against it: see "Platform folders" in [references/flutter-3.50-material-ui-and-android.md](references/flutter-3.50-material-ui-and-android.md).
8. To tell an SDK regression from an old failure, run the failing test on the base branch with the old SDK (keep older SDKs under `fvm`) in a separate git worktree, then remove that worktree.

## Known breakages

### Flutter 3.50.0 / Dart 3.14.0 (checked 2026-11-12)

- Dart 3.14 removed the experimental `Isolate.create`, `runSync` and `runEventLoopSync`.
- `nativeapi` up to 0.5.10 exports `runNativeApp()` from `package:nativeapi/nativeapi.dart`, so any app importing it fails with `Error: Member not found: 'Isolate.create'` and `Target kernel_snapshot_program failed` (macOS build: `Command PhaseScriptExecution failed`).
- Fixed in `nativeapi`, `nativeapi_flutter` and `cnativeapi` 0.6.0 (`runNativeApp` moved to `package:nativeapi/standalone.dart`, which still does not compile on Dart 3.14). 0.5.11 has the same fix but is retracted, so a `^0.5.x` constraint upgrades only to 0.5.10.
- 0.6.0 needs `sdk: ^3.14.0` and Flutter `>=3.50.0`. For an app using only the Flutter plugin APIs (window, tray, shortcuts, `DragToMoveArea`), the bump needed no Dart code change: the other breaking change (native callbacks get `Pointer<Void>`) is internal.
- `package:flutter/material.dart` / `cupertino.dart` are deprecated in favor of `package:material_ui` / `package:cupertino_ui` (after 3.47.0-0.0.pre). Their types are distinct, so packages still on `flutter/material` need legacy-typed values. Migration steps, packages already migrated, and the Android Gradle 9 / AGP 9 errors (`resValues`, `proguard-android.txt`, `jcenter()`), runtime-only breakages (dotfile assets dropped; in release, resources read by `getIdentifier` removed by the R8 resource shrinker, e.g. Google sign-in `serverClientId`), Flutter AGP thresholds and the Android Studio each AGP needs: see [references/flutter-3.50-material-ui-and-android.md](references/flutter-3.50-material-ui-and-android.md).
- `flutter run` on macOS may regenerate `macos/Flutter/GeneratedPluginRegistrant.swift` with `firebase_core` moved first, and bump `test_api` in `pubspec.lock`. Both are generated changes: commit them with the upgrade.

- macOS minimum is 13 for native assets (checked 2026-12-25, 3.50.1 and 3.50.4): the tool hardcodes `targetMacOSVersion = 13`, so a framework such as `objective_c.framework` requires macOS 13 even when the app targets 12. The build succeeds, only a check of each Mach-O's minimum version (`vtool -show-build <binary>`) shows it. Raise the app to 13 everywhere: `platform :osx` and any `MACOSX_DEPLOYMENT_TARGET` override in the `Podfile`, every `MACOSX_DEPLOYMENT_TARGET` in `project.pbxproj`, and scripts that pass `-target ...-apple-macos12.0`. Tell users that macOS 12 is dropped.
- With Swift Package Manager turned off on the machine (`flutter config`), a macOS build of a project set up for it deletes the `Package.resolved` files, adds a "[CP] Copy Pods Resources" phase to `project.pbxproj`, and resolves native SDKs through CocoaPods, so versions can differ from the pins (seen: GoogleSignIn 10.1.0 instead of 9.2.0). Do not commit those changes, and compare the built versions with the pins.

## GeneratedPluginRegistrant errors that are not an upgrade problem

Seen 2026-12-23 (Flutter 3.50, AGP 9.3), `cannot find symbol` in `GeneratedPluginRegistrant.java`:

- It names `integration_test` or another dev plugin: a `flutter test` or `flutter pub get` ran in the same project during the release build and rewrote the file. Run nothing else there while it builds.
- It names Kotlin plugins that did build before: an interrupted build left their Kotlin output empty (no `.class` under `build/<plugin>/tmp`). Recompile only those: `./gradlew :<plugin>:compileReleaseKotlin --rerun`, then build again. No `flutter clean` needed.

## Caches wiped by a disk cleaner

Seen 2026-12-24 (Flutter 3.50, Gradle 9.5) after `~/.pub-cache` and `~/.gradle/caches` were emptied while the project was open. No code is wrong:

- `dart analyze` suddenly reports thousands of issues (`uri_does_not_exist`), or every test fails at `loading`: package folders are missing. `flutter pub get --enforce-lockfile` downloads them again at the locked versions.
- `NoClassDefFoundError: com/android/build/gradle/BasePlugin`: likely a Gradle daemon started before the wipe still points at deleted jars. A fresh process built fine: `GRADLE_OPTS="-Dorg.gradle.daemon=false" flutter build appbundle --release`. `./gradlew --stop` also ends other projects' daemons of that Gradle version.
- After a failed build, an older `.aab` or `.ipa` is still in `build/`. Check its version before uploading.
