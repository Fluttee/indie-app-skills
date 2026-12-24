---
name: flutter-web-image-cors
description: Network images that show on mobile but are blank or a red error box on Flutter web, because the image host sends no CORS header. Covers how to confirm it, why only some images fail, loading through an image proxy, and applying that proxy to Remote Flutter Widgets (rfw) templates that build a plain NetworkImage. Use when images are missing only on web, or before showing images from users' own servers on web.
---

# Flutter web images blocked by CORS

Checked 2026-12-24 with Flutter 3.50.4 (CanvasKit) and `rfw` 2.0.0.

## Recognise it

- The debug build shows a red crossed box with `HTTP request failed, statusCode: 0`-style text. A release build shows nothing.
- `curl` and mobile get a normal 200. Check the header instead:

```bash
curl -sI -H 'Origin: https://x.test' "$url" | grep -i access-control-allow-origin
```

- Only some images fail: it depends on the host. `raw.githubusercontent.com` and `images.unsplash.com` send the header, a default WordPress uploads folder does not. Tally the hosts in the demo data before choosing one to reproduce with, or the bug looks random.
- Chrome's CORS message is not in the page's own console log. Look at the network requests.

## Fix

Load the image through a proxy that adds `Access-Control-Allow-Origin`, on web only. Check the proxy with a URL that has a query string and with a 404.

Look for a second image path: an app often has the proxy in its own image widget, while a package builds `NetworkImage` by itself.

## rfw templates

`ArgumentDecoders.imageProvider` reads the argument `source` and returns `NetworkImage` (or `AssetImage` when there is no scheme). `Image` and the `image` of a decoration both go through it, and no other core or material argument is called `source`.

`imageProviderDecoders` matches a whole string, not a prefix, so it cannot catch every URL. Wrap the library instead: `LocalWidgetLibrary.widgets` exposes the builders, so give each one a `DataSource` that forwards everything and rewrites only `v()` for a key ending in `source` with an http(s) value.

```dart
LocalWidgetLibrary({
  for (final MapEntry(key: name, value: build) in library.widgets.entries)
    name: (context, source) => build(context, ProxySource(source, proxy)),
});
```

- This covers URLs from data, bindings and literals in the template, without editing any template.
- Skip URLs that already start with the proxy, assets, and custom decoder names.
- Pass the proxy as a parameter (default from `kIsWeb`), so a VM test can cover it.
