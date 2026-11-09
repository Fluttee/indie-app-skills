---
name: flutter-network-image-cache
description: Flutter network images that look like they reload on every app launch. Covers which widgets cache on disk, why a skeleton still flashes when the file is cached, and how to keep a plain Image widget while caching on disk. Use when images flash a placeholder after relaunch or are downloaded again.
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

- No `cacheMaxAge`: a file is reused until the OS clears the temp dir. An image replaced on the server at the same URL stays stale. Pass `cacheMaxAge` if URLs are reused.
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

## Stop the skeleton flash on relaunch

- `Image.loadingBuilder` gets `loadingProgress == null` until the first chunk event. A disk-cache hit emits no chunk events, so a placeholder built only when progress is non-null never shows there.
- `ExtendedImage(loadStateChanged:)` reports `LoadState.loading` for disk reads too, so a skeleton returned there flashes on every relaunch.
- Fix: keep the skeleton invisible for about 200 ms, then fade it in. Disk reads usually finish first. Framework only, no timer:

```dart
TweenAnimationBuilder<double>(
  tween: Tween(begin: 0, end: 1),
  duration: const Duration(milliseconds: 350),
  curve: const Interval(200 / 350, 1),
  builder: (context, opacity, child) => Opacity(opacity: opacity, child: child),
  child: const Skeleton(),
)
```

The animation does not restart on chunk rebuilds as long as the widget type and position stay the same.
In widget tests, opacity at exactly the delay is about `1e-16`, so use `moreOrLessEquals(0)`.

## Not verified yet

- How long a disk read takes on low-end Android for large images (whether 200 ms is enough).
