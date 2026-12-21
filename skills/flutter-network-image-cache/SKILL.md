---
name: flutter-network-image-cache
description: Flutter network images that look like they reload, on relaunch or when a list item scrolls back into view. Covers which widgets cache on disk, a stable cache key for presigned (signed) URLs, clearing private images on sign-out, the memory-eviction flag that causes in-session flashes, a delayed placeholder with fade-in, and disk cache cleanup. Use when images flash a placeholder or are downloaded again.
---

# Flutter network image cache

Checked 2026-11-09 with Flutter 3.x stable and `extended_image` 10.1.0 / `extended_image_library` 5.0.1.

## Which widget caches what

| Widget / provider | Memory (`ImageCache`) | Disk across relaunch |
| --- | --- | --- |
| `Image.network` / `NetworkImage` | yes | **no**, downloads again after the app is killed |
| `ExtendedImage.network(cache: true)` / `ExtendedNetworkImageProvider(url, cache: true)` | yes | yes, `<getTemporaryDirectory()>/cacheimage/<md5(url)>` |
| `CachedNetworkImage` | yes | yes, `flutter_cache_manager` |

The memory cache is gone after a cold start, so even a disk-cached image goes through "read file, decode" again and shows its loading state for a moment. That looks like a reload but makes no network call.

Quick check on a device: load the screen once, kill the app, turn on airplane mode, open it again. Images that still show come from the disk cache.

## extended_image_library defaults (5.0.1)

- No `cacheMaxAge`: a file is reused until the OS clears the temp dir. An image replaced on the server at the same URL stays stale.
- `cacheMaxAge` deletes the expired file **before** downloading again, using `FileStat.changed` (not refreshed by reads). Offline at that moment means the image is gone. Avoid it for icons and logos that must show offline.
- Bound the disk cache instead with `clearDiskCachedImages(duration: Duration(days: 30))` (same library) once after startup, delayed a few seconds, skipped on web. Same offline trade-off, but only once per period.
- Disk key is `md5(url)` only, while the memory key also includes the resize width. Two widths of the same URL that both miss the disk download twice.
- `retries: 3` and `printError: true`: a dead URL is requested 3 times and logged. `Image.network` tries once.
- The web build has no disk cache, keep `NetworkImage` there.

## Disk cache with a plain `Image` widget

When `ExtendedImage` is avoided on purpose (for example it flickered on icons that change color), keep `Image` and swap only the provider. This is what `Image.network(cacheWidth:)` does inside:

```dart
ImageProvider networkProvider(String url) =>
    kIsWeb ? NetworkImage(url) : ExtendedNetworkImageProvider(url, cache: true);

Image(
  image: ResizeImage.resizeIfNeeded(cacheWidth, null, networkProvider(url)),
  gaplessPlayback: true,
  loadingBuilder: ...,
  errorBuilder: ...,
);
```

Declare the return type: a ternary of the two providers infers `Object`, which `ResizeImage` rejects.

Give only one side (`cacheWidth, null`) or pass `policy: ResizeImagePolicy.fit`. With both sides set, the default `ResizeImagePolicy.exact` decodes the image into exactly that box, so a user's portrait upload shown in a square icon comes out squashed, and `BoxFit.cover` cannot undo it because it only sees the decoded image (found 2026-12-22 with `ResizeImage.resizeIfNeeded(size, size, ...)` on uploaded app icons). With `fit`, the image keeps its shape inside the box and `cover` crops it.

## Signed URLs (`cached_network_image`)

Checked 2026-12-12 with `cached_network_image` 4.1.1 and `flutter_cache_manager` 3.x.

- A presigned link changes every time it is signed, so the URL is a bad cache key. Pass `cacheKey:` the URL without its query: `CachedNetworkImageProvider(url, cacheKey: url.split('?').first)`. A re-signed link then finds the same disk copy.
- `CachedNetworkImageProvider ==` compares `cacheKey ?? url` (plus scale and size), so a provider built from a new link equals the old one: no reload and no blink when a state swaps in fresh links. The flip side: an image already shown in an error state is not retried by swapping the link.
- `ResizeImage.resizeIfNeeded(w, h, CachedNetworkImageProvider(...))` works; the disk keeps the full file, the resize is in memory.
- Private images stay on disk keyed by path. Call `DefaultCacheManager().emptyCache()` on sign-out and account deletion. `DefaultCacheManager` comes from `flutter_cache_manager`: add it to `pubspec.yaml` directly (it is not exported by `cached_network_image`).
- Widget tests have no disk plugins (`path_provider`, `sqflite`). Use a static switch the test config turns off (for example `AppImages.diskCache = false` in `flutter_test_config.dart`) that returns a plain `NetworkImage`, which the test HTTP client answers with 400.

## Flash when a list item scrolls back (in-session)

`ExtendedImage(clearMemoryCacheWhenDispose: true)` evicts the decoded image from `ImageCache` when the widget is disposed (extended_image 10.1.0, `dispose()`). In a lazy `ListView`/`GridView`, items are disposed when scrolled off, on tab switch or page pop, so coming back re-reads the file and flashes the placeholder. Remove the flag: `ImageCache` already caps memory (default 1000 images / 100 MB, LRU), and `cacheWidth` keeps each decoded image small.

## Stop the skeleton flash on relaunch

- `Image.loadingBuilder` gets `loadingProgress == null` until the first chunk event. A disk-cache hit emits no chunk events, so a placeholder built only when progress is non-null never shows there.
- `ExtendedImage(loadStateChanged:)` reports `LoadState.loading` for disk reads too, so a skeleton returned there flashes on every relaunch.
- Fix: keep the placeholder invisible for about 200 ms, then fade it in. Disk reads usually finish first. When the placeholder did become visible, fade the image in instead of popping it in; when it did not, show the image at once.
- Do it with one small `StatefulWidget` (for example `<ImageLoadSwitcher>`) returned from **every** state: `loadStateChanged` for loading, completed and failed, or `loadingBuilder` with `isLoading: progress != null`. Its `State` survives loading to completed because `ExtendedImage.build` and `Image.build` put the callback result at the same tree position for every state (checked in extended_image 10.1.0). Inside:
  - loading: a `Timer(200ms)` flips `placeholderVisible`, the placeholder sits in `AnimatedOpacity`
  - loading ended: cancel the timer; if the placeholder was visible, `AnimationController.forward(from: 0)` drives a `FadeTransition` on the image
  - create the controller lazily, most images load from memory and never fade
- A custom placeholder the caller passes on purpose can skip the delay.
- `gaplessPlayback: true` keeps the state at completed on a resize, so no fade on rotation.

Widget test notes:
- `AnimatedOpacity` builds a `FadeTransition`, not an `Opacity`. Read `.opacity.value`.
- Inside `MaterialApp`, the route also has `FadeTransition`s: take the nearest with `find.ancestor(...).first`.
- `Timer` and animations are faked, so `tester.pump(delay)` is enough, no real waits.

## Not verified yet

- How long a disk read takes on low-end Android for large images (whether 200 ms is enough).
- Memory use of a long product grid after removing `clearMemoryCacheWhenDispose` on a low-end Android device.
