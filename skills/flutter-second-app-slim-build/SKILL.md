---
name: flutter-second-app-slim-build
description: Ship a second, smaller Flutter app from the same repo and lib/ without the plugins and assets of the main app. Use when a second entry point (a desktop edition, a lite or paid edition) still bundles Firebase, ads, purchases or big assets it never calls, or when one pubspec.yaml feeds two store apps.
---

# A second Flutter app without the main app's plugins

Verified 2026-12-16 with Flutter 3.50.1 on macOS and Windows. A macOS release went from 129 MB to 72 MB.

## Why it is needed

Plugins and assets follow `pubspec.yaml`, not the imports. Another `-t lib/main_x.dart` still links every native plugin and bundles every asset. A path dependency on the main package does not help, as it brings the same dependencies. Splitting into packages works but moves a lot of code.

## The way that needs no move

1. Write a small `pubspec.yaml` for the second app in its own folder: the same `name:` (so `package:` imports resolve), its own `version:`, only the packages and assets it uses, versions as `any`
2. A Dart script with only `dart:io` (it runs on every OS before `pub get`) copies `lib`, the platform folders and the assets into `build/<app>`, then lays that pubspec and the main `pubspec.lock` over it
3. `flutter pub get` there drops what is unused and keeps the locked versions. Compare both lock files once to be sure
4. Build in that folder. Keep its `build/` between runs and the file times on copy, so the next build is quick. Do not copy `ephemeral` or `Package.resolved`

Keep `flutter run` on the real repo for hot reload.

## Finding what it uses

- Walk the imports from the entry point and list the `package:` names. Files outside that set may stay in the copy: an import that does not resolve only fails when it is reached
- One constant can pull in the whole main app. A route string on the home page class brought in settings, sharing and reviews. Move such constants to a file of their own
- Check the result: `Contents/Frameworks` and `GeneratedPluginRegistrant.swift` on macOS, the `*_plugin.dll` files on Windows
