---
name: flutter-app-rename
description: Rename a copy of a Flutter app or template into a new app (Android applicationId and namespace, iOS and macOS bundle ids, display names, the Dart package name and its imports) with the package_rename tool, and the gaps it leaves. Covers Apple ids that cannot hold "_", MainActivity moving with override_old_package, package_rename rewriting all of web/index.html, a failed platform still exiting 0, the stale package config the analyzer reads after the Dart rename, import order after the rename, and app names that break native files. Use when starting a new app from a template, when writing a rename script, or when "package_rename did nothing on iOS" or "analyze shows hundreds of errors after the rename".
---

# Flutter app rename

Checked 2026-11-30 with package_rename 1.10.1 and Flutter 3.50.1 on macOS (Android debug build and `dart analyze` of the renamed copy). The iOS build of a renamed copy was not run.

## Activation triggers

- A new app from a template repo: new ids, name and Dart package.
- Writing or fixing a `new_app` style rename script.
- After a rename: the analyzer shows hundreds of `uri_does_not_exist`, or one platform kept the old id.

## Tool choice

- `package_rename` (pub.dev) changes the platform files: Android `build.gradle(.kts)` applicationId and namespace, the MainActivity folder, `AndroidManifest` label, iOS and macOS bundle ids and display names, Linux and Windows ids. Pin the version and run it as a global tool so the app does not keep it as a dependency:
  ```sh
  dart pub global activate package_rename 1.10.1
  dart pub global run package_rename --path <config.yaml>
  ```
  The config is a YAML file with a top `package_rename_config:` key and one block per platform (`android`, `ios`, `macos`, `web`, ...). List only the platforms to change.
- It does **not** rename the Dart package (`name:` in `pubspec.yaml`) or the `package:` imports. Do those in the script.

## Gaps and fixes

1. **Apple ids and `_`.** package_rename does not reject `_` in the iOS or macOS `package_name`, but a bundle id may only hold letters, digits, `-` and `.`. Use the Android id with the Dart name in camelCase for Apple (`com.example.habit_log` on Android, `com.example.habitLog` on iOS).
2. **MainActivity.** On Android set `override_old_package: <old applicationId>` and `lang: kotlin` (or `java`), or the activity stays in the old package folder. With the namespace changed, `.MainActivity` in the manifest then points to a class that does not exist (expected to crash on launch; not run).
3. **Web.** Its `web` block rewrites the whole `web/index.html` from its own template, dropping your edits. Skip the `web` block and replace the title in `web/index.html` and `web/manifest.json` yourself.
4. **Exit code.** A platform that fails is only logged; the tool still exits 0. After it, grep the tree for the old ids, name and title (camelCase form too) and fail the script on any hit outside docs.
5. **Stale package config.** After changing `name:` and the imports, the analyzer still resolves `package:<new_name>/` through `.dart_tool/package_config.json` from the last `pub get`, so everything looks broken. Run `flutter pub get` before `dart analyze`. The same applies to any release script that analyzes: run `pub get` first.
6. **Import order.** The new package name sorts the `package:` imports into another place: `dart fix --apply --code=directives_ordering` after `pub get`.
7. **App name checks.** The display name goes into XML, plist, HTML and JSON. Reject `" \ & < > { }`, control characters and a leading `@` or `?` (Android string resources read `@` and `?` as references). An apostrophe was checked to build on Android. Pass the name to `perl -pi` through `$ENV{...}` rather than inside the expression, so `$`, `/` and `'` need no escaping.
8. **Reserved words.** Reject Dart, Java and Kotlin keywords (`new`, `class`, `fun`, `in`, `is`, `object`, `val`, `when`, ...) in every id part and in the Dart name: they break the Kotlin package or the Dart import.
9. **Tests that hold the name.** A test that expects the app title in a Dart string breaks when the title has `'` or `$`. Read the title from the l10n lookup in the test (`lookupAppLocalizations(const Locale('en')).appTitle`) instead of rewriting tests.

## Script shape

- Require a clean git tree, and check the package is still the template's name, so a second run stops. On failure print the undo: `git restore . && git clean -fd`.
- Refuse a Dart name that is already a dependency in `pubspec.yaml`.
- Use `git grep -l -F` to find files, then `perl -pi`, so ignored and build files are not touched. Exclude placeholder docs that should keep their placeholders (pathspec `':!path/README.md'`).
- End with `flutter pub get`, `dart fix`, the leftover grep, then `dart analyze` and the tests by hand.

## Checklist

- [ ] Android id `org.dart_name`, Apple ids `org.dartName`
- [ ] `override_old_package` and `lang` set for Android
- [ ] No `web` block; web title replaced by the script
- [ ] Leftover grep fails the script
- [ ] `flutter pub get`, then `dart fix --apply --code=directives_ordering`
- [ ] `dart analyze`, tests, an Android build; iOS build not verified here
