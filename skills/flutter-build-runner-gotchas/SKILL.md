---
name: flutter-build-runner-gotchas
description: Run build_runner in a Flutter or Dart project without losing generated files that are committed to git. Use when regenerating one adapter or model file (Hive, freezed, json_serializable) with --build-filter, or when generated .g.dart / .freezed.dart files disappear after a build.
---

# build_runner gotchas

Verified 2026-12 with build_runner 2.16.1, hive_ce_generator 1.11, freezed in a Flutter app that commits its generated files.

## `--build-filter` with `--delete-conflicting-outputs` deletes other outputs

`dart run build_runner build --delete-conflicting-outputs --build-filter='lib/<path>/<model>.g.dart'` regenerated that file, and also deleted every other committed generated file (`*.g.dart`, `*.freezed.dart`, the Hive registrar). The likely cause (not confirmed): outputs outside the filter count as stale and are cleaned. Either way the result was the same.

- After any build_runner run, check `git status`. Restore the files it should not have touched with `git ls-files --deleted | xargs git checkout --`.
- To change one model, prefer a full `dart run build_runner build --delete-conflicting-outputs`, then keep only the diff you meant. Or run `--build-filter` without `--delete-conflicting-outputs`.
- `git diff` the regenerated file. When you add one nullable Hive field, expect only the new read line, the field count byte and the new write pair.

## The build script does not compile in a package without `pubspec.lock`

Verified 2026-12-28 with build_runner 2.16.1, json_serializable 6.14.1, Flutter 3.50.4, in a package that ignores `pubspec.lock`.

Without a committed lock, `flutter pub get` takes the newest allowed transitive versions, and build_runner fails before generating anything:

- analyzer 14.x: `The setter 'contextFeatures' isn't defined for the type 'AnalysisOptionsImpl'` in build_runner.
- source_helper 1.6.0: `'constructorByName' is imported from both ...` and `defined in multiple extensions` errors in json_serializable.

Copying the host app's lock file did not help: pub still picked the newer versions. What worked, without changing the committed `pubspec.yaml`:

```bash
flutter pub add 'override:analyzer:<version of the working app>' 'override:source_helper:<version of the working app>'
dart run build_runner build --delete-conflicting-outputs
git checkout pubspec.yaml && flutter pub get
```

- Take the versions from the lock file of an app where build_runner still runs (13.3.0 and 1.3.12 in the case above).
- `git diff` the outputs: a regenerated `di.config.dart` (injectable) can differ only in import alias numbers, which is not a change in behavior.
- For good, commit the lock file or pin these packages in `dev_dependencies` (not verified which the generators accept).
- With `flutter: generate: true`, `flutter pub get` also regenerates the `flutter gen-l10n` output, so a newer Flutter shows a diff in the generated localizations file even when no ARB changed.
