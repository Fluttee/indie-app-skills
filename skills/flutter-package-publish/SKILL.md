---
name: flutter-package-publish
description: Get a Flutter or Dart package ready to be public and published on pub.dev. Covers what to check before a private repo becomes public (secrets and emails in the git history, team ids), the pana score, required pubspec and LICENSE fields, names that cannot change after the first publish, the example app on every platform, a CI job on the oldest Flutter version, and widget traps (a request on every rebuild, const widgets that miss a global setting). Use when the user says "publish to pub.dev", "make the package public", "prepare the package", or asks why the pana score is low.
---

# Publish a Flutter package on pub.dev

Checked 2026-12-26 with Flutter 3.50.4 and pana 0.23.20, up to the dry run. A real update of an existing package was published on 2026-12-29 with `flutter pub publish --force` (no prompt, uses the saved login). The API showed the new version within a minute. Tag the commit only after that.

A package moved to a verified publisher cannot go back to a personal account. Ask the owner before the move.

A publish is permanent: a version can be retracted, not deleted or replaced. Making the repo public and publishing each need the owner's yes.

## Before the repo is public

- The whole history becomes public, not only the last commit. Search it: `git log --all -p | rg -i "AIza|BEGIN .*PRIVATE|password\s*[:=]"` and the file names for `.env`, `.jks`, `google-services`.
- Commit author emails become public too (`git log --format=%ae | sort -u`). Tell the owner.
- Remove `DEVELOPMENT_TEAM` from `example/ios`.

## Measure first

```sh
dart pub global activate pana
git clone . <temp> && cd <temp> && dart pub global run pana --no-warning --flutter-sdk <sdk> .
flutter pub publish --dry-run
```

Run pana on a copy, it writes into the folder. What cost points or blocked the publish:

- `homepage: none` blocks it. Use an https URL, and add `repository`, `issue_tracker`, `topics` (5 at most).
- A LICENSE with "TODO" gives 0 of 10. Use the plain text of an OSI license.
- `screenshots` takes a GIF. The first frame is the thumbnail: start on a finished state.
- README images need an absolute https URL. They stay broken while the repo is private.

## Fix before the first version

- Spelling in public names: a rename later is a breaking change.
- `flutter: ">=x"` must hold the Flutter version that ships the Dart version in `sdk:`. Flutter 3.24.0 has Dart 3.5.0, so `sdk: ^3.5.3` cannot be resolved there. The same line in `example/pubspec.yaml` counts: `flutter pub get` in the package resolves the example too.

## Widgets that load something

- A `FutureBuilder` with the call inside `build` asks again on every rebuild. Keep it in `State`, ask again in `didUpdateWidget` only when an input changes, and drop late answers with a request counter.
- A `const` widget is not rebuilt when a global setting changes. Listen to the setting (`ValueListenable`) in `State`.
- Do not pass the outer `key` on to the inner widget: a `GlobalKey` would be there twice.
- Retry: `RetryClient` in `package:http` does it. With a `.timeout()` around it, it still sends one more request when the timeout comes during its delay: throw in `onRetry` when the caller has gone (http 1.7.0, checked 2026-12-28).
- A callback inside the `try` hides the caller's own errors. Call it after.
- `find.text` also finds a widget that extends `Text`, with its original data. In tests, look for the `RichText`.

## Example app

- Android: `INTERNET` is only in the debug and profile manifests of the template. Add it to `main`.
- macOS: add `com.apple.security.network.client` to both entitlements files.
- Replace the template README and the counter test.
- pana and widget tests do not build the platform folders. Run `flutter build` for each platform. An Android project made with Flutter 3.24 (Gradle 8.3, AGP 8.1) fails on 3.50.4 with "Android Gradle Plugin Version Incompatible with Kotlin Gradle Plugin". Delete `example/android`, run `flutter create --platforms=android --org <org> --project-name example .`, then put back the label and `INTERNET`.
- `flutter create --platforms=windows,linux` makes no folders, without an error, when `flutter config --list` has them off (checked 2026-12-28, Flutter 3.50.4 on a Mac). `FLUTTER_LINUX=true` does not win over that. Without a change of the owner's config: run it in a temp folder with `XDG_CONFIG_HOME=<empty folder> FLUTTER_LINUX=true FLUTTER_WINDOWS=true`, then copy `linux/` and `windows/` and add both to `example/.metadata`.
- `material_ui` 1.14.0 needs Flutter 3.47. Only the example needs it when the package imports `widgets.dart` alone, but `flutter pub get` in the repo then fails on an older Flutter.
- For iOS and macOS, `flutter build` migrates the project itself. Commit those changes. An older Flutter may then not build the example.

## Notes in the repo

pub.dev warns about a top-level folder named `docs` (it wants `doc`). To keep `docs/` on GitHub only, add `docs/.pubignore` with `*`. A `.pubignore` in the root replaces the root `.gitignore`, so do not put it there.

## CI, only if the owner wants it

Ask before adding a workflow. Two jobs: the oldest Flutter in `pubspec.yaml`, and the latest stable. Tests of the package and of the example, and `dart pub publish --dry-run --ignore-warnings` (`pub get` can change `example/pubspec.lock`, and a changed file is a warning that fails the command).
