---
name: flutter-photo-library-scan
description: Scan a phone's photo library from Flutter with photo_manager (list, thumbnails for similar photos, hashes for exact duplicates, on-device vs iCloud, batch delete) and measure it before building on it. Covers what each plugin call costs, which calls download from iCloud, temp file growth, and filling an iOS Simulator with thousands of test photos. Use before building a photo cleaner, a gallery scan, duplicate detection, or any feature that walks the whole library.
---

# Photo library scan in Flutter

Checked 2026-12-23 with `photo_manager` 3.12.0, Flutter 3.50, on an iOS 27.0
simulator with 20,000 small JPEGs and a Pixel 7a (Android 17) with its real
library (538 photos and videos). A real iPhone is not measured yet.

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

## Costs seen (Pixel 7a, real photos of about 3 MB)

| Call | Cost | Note |
|---|---|---|
| `getAssetListPaged` | about 1,800 assets/s | fine |
| `thumbnailDataWithSize(64x64)` | 105 ms each | decodes the full photo: the bottleneck |
| decode to 9x8 with `dart:ui` | 20 ms each | GPU path |
| `isLocallyAvailable` | 0.3 ms each | no iCloud on Android |
| `originFile` + SHA-256 | 82 ms per photo, 3.9 MB/s | |

- 8 `dart:ui` decodes at once (`instantiateImageCodec` then `toByteData`)
  crashed the app natively in the Mali GPU driver (`libGLES_mali.so`). For a
  scan, decode on the CPU (for example the `image` package), not `dart:ui`.
- For thousands of photos on Android, the plugin's thumbnail is too slow
  (30 minutes for 20,000). What worked (measured): a MethodChannel that
  takes a batch of 100 MediaStore ids, calls `ContentResolver.loadThumbnail`
  (API 29+, the system's cached thumbnails) on a 4-thread pool, scales each
  to 9x8 with `Bitmap.createScaledBitmap` and returns the gray bytes:
  4.4 ms per asset, 20 to 40 times faster, about 90 s for 20,000. Images and
  videos are separate MediaStore collections: pass the media type with
  each id. Keep the pool in a companion object, not per activity.
- On the iOS simulator the same native idea (`PHImageManager` sync request,
  64x64, network off, drawn into a 9x8 DeviceGray context, 4 threads) was
  only about 25% faster than 8 plugin calls in flight. Photos added with
  `simctl addmedia` have no cached thumbnail, so `.fastFormat` fails (error
  3303) and a `.highQualityFormat` fallback is needed there.
- Native and plugin thumbnails crop and scale differently, so their dHash
  values differ: never compare hashes made by different paths.

Plan around per-call cost: batch, run a few calls at once, and only make
expensive calls on candidates (for exact duplicates, group by file size and
dimensions first, hash only groups with more than one asset).

## Size and "only in iCloud" on iOS (measured 2026-12-30)

- `PHAssetResource.assetResources(for:)` is the cost: 6 to 7 ms per asset on
  the simulator, whether you read the size, the local flag or both. 8 threads
  gave almost nothing and asking again was not faster. Read both in one
  native call, never in two passes.
- Both come from KVC keys that are not public API (`fileSize`,
  `locallyAvailable`): check `responds(to:)` first, an unknown key raises an
  exception Swift cannot catch.
- Optimize Storage can move an original without a new modification date, so
  a cached flag goes stale. Asking for every asset on every scan would cost
  minutes for 20,000. What worked: cache the flag, on a later scan ask again
  only for a bounded number of the assets offered for deletion (the biggest,
  plus some by chance), and ask for the marked ones on the confirm screen
  (100 before it shows, the rest in batches). Second scan of 20,000: 4.3 s.
- A deleted asset answers with no size: keep the last known flag then, or it
  flips to "on the device" in the middle of a delete.
- A reload that awaits these calls while the user can still tap must build
  its state from the current marks after the last await, or a photo the user
  just kept is marked for deletion again.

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

## Running the measurements

- Pipe `flutter test` output to a file, not through `rg` or `grep`: piped
  output is block buffered and shows nothing until the end.
- An Android run once stayed on "Test starting..." for 10 minutes with no
  log; stopping it and running again worked. Cap each run with a timeout.

## Test library on the iOS Simulator

- `xcrun simctl addmedia <udid> <files...>` in batches of 500: about 19
  minutes for 20,000 small JPEGs. Generate them with a script (unique,
  exact copies, slightly resized copies).
- Grant access before each test run, or `requestPermissionExtend` waits on a
  system dialog nobody answers (one run hung for hours):
  `xcrun simctl privacy booted grant photos <bundle id>`.
- Never add test photos to a person's real phone. On a real device, measure
  their library as it is, and delete only images the test created, by id.

## Batch delete (checked 2026-12-23)

- Android 17, Pixel 7a: `deleteWithIds` on 5 ids shows one system dialog
  ("Allow <App> to delete 5 photos?", previews, Deny and Allow) and deletes
  for good: no `.trashed-` file is left. For the system trash on Android
  11+, use `PhotoManager.editor.android.moveToTrash`: on the same Pixel it
  shows one dialog, "Allow <App> to move 5 photos to trash?" (Deny, Allow);
  after Allow all ids come back and Google Photos lists them in its Trash
  for 30 days. Trashed items vanish from normal MediaStore queries and from
  `adb shell ls` of their folder.
- What the plugin returns as deleted (read in the 3.12.0 source, not all
  tried on devices): Android 11+ `moveToTrash` and `deleteWithIds` reply
  every id on OK and none on cancel. Android 10 (API 29) tries each item and
  shows one RecoverableSecurityException dialog per photo the app does not
  own. Android 9 and older call `ContentResolver.delete` and reply every id
  even when nothing was deleted, and need `WRITE_EXTERNAL_STORAGE`
  (maxSdkVersion 28) in the manifest. iOS replies every id asked for once
  `performChanges` succeeds, also ids that were already gone. So check
  existence (`AssetEntity.fromId`) before and, on Android 10 and older,
  after the call, and count only what really went.
- One id that no longer exists makes the Android call throw for the whole
  batch ("Failed to find asset"): drop missing ids first.
- Android 11+ packs every URI into one `PendingIntent`; send a few hundred
  ids per call (about 500) to stay under the binder transaction limit. Each
  call is one dialog.
- iOS 17.7, iPad: one system dialog for 5 assets. It says the photos are
  removed from iCloud Photos on all devices and stay in Recently Deleted for
  30 days, with previews and Delete or Deny.
- To see a dialog on a device, capture it yourself: Android with `adb
  exec-out screencap -p` and `adb shell uiautomator dump` (gives the texts
  and button bounds to tap with `adb shell input tap`); a physical iOS
  device with `xcrun devicectl device capture screenshot` in a loop that
  starts before the step (screen-record is not supported on iOS 17). Ask
  the person to wait a few seconds before tapping.
- On a physical iOS 17 device `flutter test integration_test/...` failed to
  connect to the app (WebSocket connection refused); `flutter drive
  --driver=test_driver/integration_test.dart --target=...` worked. One
  `flutter drive` run stuck at "Dart VM Service was not discovered": stop it
  and run again.

## Other plugin traps (3.12.0 source)

- Android `createTimeCond` / `DateTimeCond` filter on MediaStore
  `DATE_ADDED`, while `createDateTime` comes from `DATE_TAKEN`. Restored,
  downloaded or received photos then fall in the wrong month: filter by
  month in Dart on `createDateTime`. On iOS the filter uses `creationDate`
  and matches.
- iOS thumbnails (`thumbnailDataWithSize`, `AssetEntityImageProvider`) set
  `networkAccessAllowed = YES` with no option to turn it off: a preview of
  an iCloud-only photo may download a small derivative. Native code is the
  only way to keep the network off.
- `isFavorite` comes with the listing (iOS `favorite`, Android 11+
  `is_favorite`, always false before), so preferring favorites as the
  keeper costs no extra call.

## Not verified yet

- Real iPhone numbers, and libraries with videos and iCloud
  "Optimize iPhone Storage".
- `moveToTrash` on Samsung Gallery: whether its trash shows the items.

## Remembering a choice per photo (swiped, kept, marked)

Checked 2026-12-30 (iPad, update over an older install; Android by tests only).

- Keep one history for the whole library, keyed by asset id. A history per month or album asks about the same photo again and leaves dead ends once one group is done. A month is a filter on top.
- Save the capture time with the id and compare both. Android ids are MediaStore row ids: after a restore or a new phone the same number can mean another photo (from how MediaStore works, not reproduced here).
- Do not drop choices about photos missing from a listing: access may be limited or a sync running.
- Store it as an append log in parts (500 per key), so one swipe never rewrites tens of thousands of entries. Write the version marker last when moving old data over, leave the old keys for one release, and let "keep" win a conflict: it can never delete a photo.
- Counts: listed photos with no choice, never "total minus choices". After a delete take the ids out of the last listing at once; a rescan is too slow for the number on screen.
- On resume compare the asset count and the first listed id with the last scan, and scan only when they differ. The first id catches one added and one deleted.
