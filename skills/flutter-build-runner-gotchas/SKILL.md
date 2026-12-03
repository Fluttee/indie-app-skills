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
