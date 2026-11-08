---
name: flutter-bundled-json-assets
description: Load large JSON files shipped in a Flutter app's assets (question banks, catalogs, dictionaries, content packs) without janking the UI. Covers why `unawaited` preloading still blocks frames, parsing on a background isolate with `compute`, what `rootBundle.loadString` already does off the main thread and what it caches, why switching bundled JSON to a binary format (Protobuf, MessagePack, FlatBuffers) rarely pays off, and how to measure the load on real devices. Use when startup or the first screen stutters while a bundled JSON loads, when someone proposes converting bundled JSON to binary for speed or size, or when adding a new large data file to assets.
---

# Flutter bundled JSON assets

Checked 2026-11-07 on Flutter 3.47.7 (Dart AOT and `flutter test`). Items marked **(not verified)** were not measured or tested.

## Decide first: binary format or not

The common advice "JSON is slow, use Protobuf/MessagePack/FlatBuffers" comes from server APIs, where every request serializes again. A bundled asset is read once per app run and then cached in memory, so the trade-offs differ:

| Concern | Bundled JSON reality |
|---|---|
| Download size | App packages are zip archives. A release AAB stores `flutter_assets` JSON deflated: 4 pretty-printed files of 1.98 MB took 126 KB inside the bundle (checked with `unzip -v`, 2026-11-08). Binary saves very little after compression. **(IPA not checked)** |
| Parse time | Binary decodes maybe 2 to 3 times faster, but if it still runs on the UI isolate it still drops frames. Moving the parse off the UI isolate removes the jank entirely. |
| Editing and review | JSON diffs are readable in git and content can be proofread. Binary needs a schema, codegen and a build step, and loses both. |

Recommendation: keep JSON, parse it on a background isolate. Consider binary only after the parse is already off the UI isolate and a measured cold load is still too slow.

Cheaper size and speed wins that keep JSON:
- Drop repeated data. A field that repeats the same few values on every record (for example a long list of category IDs with only 3 distinct sets across 600 records) can be replaced by a reference to a shared group. It shrinks the file and the parse.
- Minifying is rarely worth a build step. In the measured case it took the raw files from 1.98 MB to 1.13 MB but the deflated size only from 123 KB to 103 KB, and `jsonDecode` was not measurably faster (run-to-run noise was larger than the difference). It mainly shrinks the installed size where the bundle is stored uncompressed on the device. **(iOS installed size not verified)**

## The jank trap: `unawaited` is not background

```dart
// Still runs jsonDecode on the UI isolate, during the first frames.
unawaited(repository.preload());
```

`unawaited` only means "do not wait for the result". The parse still runs on the UI isolate, so a preload started at launch competes with the splash animation and the first screen.

Measured: a 1 MB JSON with 600 records of non-ASCII text takes 12 to 80 ms for `jsonDecode` alone in Dart AOT on an Apple Silicon Mac, depending on machine load. On real phones, load + decode + model building measured about 380 ms p50 (production performance trace, 92 samples). That is about 20 dropped frames at 60 Hz.

## What `rootBundle.loadString` already does

From the Flutter source (`packages/flutter/lib/src/services/asset_bundle.dart`):
- For assets of 50 KB or more, the UTF-8 decode runs in an isolate via `compute`. Below 50 KB, and always on web, it decodes on the calling isolate.
- `rootBundle` is a caching bundle: `loadString(key)` keeps the decoded `String` in memory by default (`cache: true`). If the app keeps its own parsed copy anyway, pass `cache: false` so the raw string is not held twice. **(memory effect not measured)**
- `loadStructuredData` takes a parser callback, but the callback runs on the calling isolate. It does not move `jsonDecode` off the UI isolate.

So the part left on the UI isolate is `jsonDecode` plus building model objects. That is the part to move.

## Parse on a background isolate

Use Flutter's `compute` (`package:flutter/foundation.dart`). On native it is `Isolate.run`. On web, where isolates are not available, it runs the callback directly, so the same code works everywhere.

Put the call on a parser object that has no fields, not inside a repository method:

```dart
class ItemsAssetParser {
  const ItemsAssetParser();

  ItemsData parse(String source, {int? schemaVersion}) { /* jsonDecode + models */ }

  /// Same as [parse], run on a background isolate so a large asset does not
  /// block frames.
  Future<ItemsData> parseInBackground(String source, {int? schemaVersion}) =>
      compute((source) => parse(source, schemaVersion: schemaVersion), source);
}

// In the repository:
final source = await assetLoader.loadString(assetPath);
final data = await parser.parseInBackground(source, schemaVersion: version);
```

Why on the parser: a closure sent to another isolate carries the variables it captures. A closure written inside a repository method can end up capturing `this`, which drags along services, futures or platform handles that cannot be sent, or are expensive to copy. A `const` parser with no fields captures nothing heavy.

Checklist for what crosses the isolate boundary:
- **Inputs and outputs must be sendable.** Plain data models (including Freezed or `json_serializable` classes), lists, maps and strings are fine. Fields that hold closures, `ReceivePort`, `Pointer`, open files or sockets are not.
- **No global state inside `parse`.** A singleton, static cache or registry written during parsing is written in the background isolate's copy and is lost. Do registrations (for example "remember these names globally") on the main isolate after `await`.
- **Errors keep their type.** If `parse` throws a plain exception class, `Isolate.run` rethrows the same type on the caller, so `on MyAssetException` handlers keep working. Verified with a test. An error object that cannot be sent becomes a `RemoteError`.
- **Keep `return await` inside `try`.** `return parser.parseInBackground(...)` inside a `try` lets the async error escape the `catch`. Write `return await ...`.
- **The result is handed back without a deep copy.** `Isolate.run` exits the worker with the result, so the main isolate does not rebuild the object graph. **(cost of the hand-off on a phone not measured)**

## Tests

- Plain `test()` runs a real isolate. Verified: a 1170-test suite passed unchanged after the switch.
- Add one test that `parseInBackground` returns the same data as `parse`, and one that a malformed source still throws the asset exception type.
- Inside `testWidgets` (fake async), a real isolate may never complete. Wrap such loads in `tester.runAsync`, or inject a fake repository. **(not verified)**

## Measure on real devices

Wrap the load in a custom performance trace (Firebase Performance or similar) that covers `loadString` + parse, with a metric such as the record count. Compare the p50 before and after, and watch the frame metrics (slow and frozen frames) of the first screen. The trace duration stays about the same after moving the parse off the UI isolate. The win shows up in the frame metrics, not in the trace.
