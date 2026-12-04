---
name: flutter-upgrade-path-check
description: Check before a store release that a Flutter app still reads the data its last released version saved (Hive boxes, JSON in a box or prefs, saved sessions) after an update. Covers unit tests that write the old shape (a legacy Hive adapter, an old JSON map) and a device run that installs the released commit, makes data, then installs the new build over it. Use when a release adds a field to a stored model, changes a saved JSON shape, or the owner asks to "test update from the old version", "nâng cấp từ bản cũ có mất dữ liệu không".
---

# Upgrade path check (released build to new build)

A store update keeps the app's data. The new build must read what the released build wrote: a saved session without the new key, a Hive record without the new field. Tests that only round-trip the new model never write the old shape, so they pass even when the upgrade breaks.

Checked 2026-12-04, Flutter 3.50.1, hive_ce 2.20, iOS 27 simulator.

## 1. Unit tests that write the old shape

**JSON saved in a box or prefs:** put the exact map the released build wrote (no new key) into the store, close and reopen it, then read with the new code. Assert the new field falls back to its default.

**Hive type adapter with a new field:** register a test-only adapter with the same `typeId` that writes only the old fields, write a record, then register the real adapter again and read it.

```dart
final legacy = _LegacyThingAdapter();           // writes fields 0..2 only
Hive.registerAdapter(legacy, override: true);    // hive_ce: override replaces the registered one
addTearDown(() => Hive.registerAdapter(ThingAdapter(), override: true));
// open box, put a record, close
expect(legacy.writtenIds, [1]);                  // proves the old writer ran
Hive.registerAdapter(ThingAdapter(), override: true);
// reopen and read: the new field is null or its default
```

- Assert the legacy adapter really wrote (a `final` list it fills in `write`). If the app's storage setup re-registers adapters on open, the override is silently replaced and the test proves nothing.
- A nested type (a list of `<Item>` inside `<Parent>`) is written through the registry, so overriding only the nested adapter is enough.
- Keep the class immutable for the analyzer (`must_be_immutable` on `TypeAdapter`): use a `final` list, not an `int` counter.
- A saved value that refers to positions (an order, an index list) must be checked against the current data on read and dropped when it no longer fits. Test that drop too.

## 2. Device run: released build, then the new build over it

1. `git worktree add --detach <path> <release commit>` and copy the ignored files the build needs (`.env`).
2. **If the release commit has no `pubspec.lock`**, a fresh `pub get` can resolve a newer, broken set (seen: two Firebase plugins pinning different `firebase-ios-sdk` versions, so Xcode failed to resolve Swift packages). Copy today's lock in when `pubspec.yaml` dependencies are unchanged: `git show HEAD:pubspec.lock > <path>/pubspec.lock`.
3. `flutter run` the old build on an existing device or simulator, make the data the release cares about (a session left in progress, a finished record), and leave the in-progress screen open.
4. Stop `flutter run`, then `flutter run` the new build on the same device. It installs over the old one and keeps the data, like a store update.
5. Check that each saved thing shows and resumes with its values (answers, time left, counts), then finish it once.
6. Remove the worktree with `git worktree remove` (no `--force`) and `git worktree prune`.

Driving the app by script: see the `flutter-vm-drive` skill. Before calling an error a bug, repeat the step through the app's own buttons on a fresh run: a scripted `router.go()` right after closing a bottom sheet threw root `Navigator` assertions and "Duplicate GlobalKey", while the same flow through the app's buttons had no error (2026-12-04).
