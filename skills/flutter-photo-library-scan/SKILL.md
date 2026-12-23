---
name: flutter-photo-library-scan
description: Scan a phone's photo library from Flutter with photo_manager (list, thumbnails for similar photos, hashes for exact duplicates, on-device vs iCloud, batch delete) and measure it before building on it. Covers what each plugin call costs, which calls download from iCloud, temp file growth, and filling an iOS Simulator with thousands of test photos. Use before building a photo cleaner, a gallery scan, duplicate detection, or any feature that walks the whole library.
---

# Photo library scan in Flutter

Checked 2026-12-23 with `photo_manager` 3.12.0, Flutter 3.50, on an iOS 27.0
simulator with 20,000 small JPEGs. Phone numbers are not measured yet: run
the same spike on a real iPhone and Android phone before sizing the feature.

## Measure first

Build a debug-only page (or an integration test without UI) that runs each
step on its own and prints timings: access, enumerate, thumbnail hash,
on-device check, original hash, batch delete of images it created itself.
Keep the plugin behind an interface in the data layer.

## Costs seen (iOS Simulator, per call, not per byte)

| Call | Cost | Note |
|---|---|---|
| `getAssetListPaged` (500 per page) | about 10,000 assets/s | listing is cheap |
| `thumbnailDataWithSize(64x64)` + decode to 9x8 | 9.9 ms each, 5.4 ms with 8 in flight | run concurrently |
| `isLocallyAvailable(isOrigin: true)` | 11 ms each, concurrency barely helps | too slow for every asset |
| `originFile` + SHA-256 (7 KB files) | 24 ms each | the plugin copies the file first |

Plan around per-call cost: batch, run a few calls at once, and only make
expensive calls on candidates (for exact duplicates, group by file size and
dimensions first, hash only groups with more than one asset).

## iCloud and temp files (read in the plugin's iOS source, 3.12.0)

- `originFile` and `file` ask Photos with network access allowed: an
  iCloud-only original is downloaded. Guard each call.
- `isLocallyAvailable` makes no network call, but checks the asset's
  current resource: for an edited photo that is the render, so the original
  can still be in iCloud. Pass `withSubtype: true` for Live Photos. Treat
  it as best effort; a strict check needs native `PHAssetResource` with
  network access off.
- `thumbnailDataWithSize` also allows network: thumbnails may come from
  iCloud (small).
- `originFile` copies each original into the app's temp or cache folder and
  never deletes it. Call `PhotoManager.clearFileCache()` when the pass ends.

## Test library on the iOS Simulator

- `xcrun simctl addmedia <udid> <files...>` in batches of 500: about 19
  minutes for 20,000 small JPEGs. Generate them with a script (unique,
  exact copies, slightly resized copies).
- Grant access before each test run, or `requestPermissionExtend` waits on a
  system dialog nobody answers (one run hung for hours):
  `xcrun simctl privacy booted grant photos <bundle id>`.
- Never add test photos to a person's real phone. On a real device, measure
  their library as it is, and delete only images the test created, by id.

## Not verified yet

- Real iPhone and Android numbers, and libraries with videos and iCloud
  "Optimize iPhone Storage".
- How many system dialogs a batch `deleteWithIds` shows, and its wording on
  Android 11+ (trash vs delete).
