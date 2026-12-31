---
name: flutter-share-widget-as-image
description: Share a Flutter widget as a PNG (a result card, a score, a streak) with share_plus and no other package. Covers drawing a widget off screen at a fixed pixel size, the line of text and link sent with it, the iOS photo permission that Save Image needs, browsers that refuse files, long languages, and how to test it all in widget tests. Use when adding a "share as picture" or "share result" button, or when Save Image in the iOS share sheet closes the app.
---

# Share a widget as an image (Flutter)

Checked 2026-12-22 with Flutter 3.50.1 and `share_plus` 13.3.1: widget tests, and the share sheet and Save Image on an iOS 27 simulator. Not verified yet: Android on a device, Safari and Firefox.

## Draw it

`RepaintBoundary.toImage` is enough: no screenshot package.

1. Give the card a fixed logical size and one pixel ratio, whatever the screen: 360×450 at 3x is a 1080×1350 (4:5) PNG.
2. Insert an `OverlayEntry` in the root overlay with the card in a `Positioned` left of the screen (`left: -2 * width`). It inherits the app's theme, language and scopes. `Offstage` does not work: it is never painted.
3. Around the card: `ExcludeSemantics`, `MediaQuery.withNoTextScaling`, `RepaintBoundary(key)`, `Material(type: transparency)`.
4. `await WidgetsBinding.instance.endOfFrame`, then `toImage`, `toByteData(format: png)`. Dispose the image, remove and dispose the entry in `finally`.
5. Images from the network or assets must be loaded before (`precacheImage`): only one frame is waited for.

## Send it

- `ShareParams(files: [XFile.fromData(bytes, mimeType: 'image/png')], fileNameOverrides: ['name.png'], text: ...)`. share_plus writes the temp file.
- Keep the text to one line and the link. Some apps drop the text next to a picture, so print the site's host on the picture too.
- iPad: `sharePositionOrigin` from the button's own `RenderBox`, so wrap the button in a `Builder`.
- Read everything from `context` before the first `await`.
- Web: `downloadFallbackEnabled: false` makes share_plus throw when the browser refuses files; catch it and send the text. Chrome on a Mac accepts PNG files.
- Guard double taps while drawing, not until the sheet answers: one that never answers would leave the button dead.
- `ShareResultStatus.unavailable` is normal on Android (it cannot tell): count it as shared, `dismissed` as not.

## iOS: Save Image

The share sheet offers Save Image as soon as an image is shared. Add `NSPhotoLibraryAddUsageDescription` to `Info.plist` and every `<lang>.lproj/InfoPlist.strings`: iOS closes an app that touches Photos with no usage text.

An app that has only `NSPhotoLibraryUsageDescription` (it picks photos for something else) does not close: Save Image asks for the whole library, with that unrelated reason. Seen on an iOS 27 simulator, 2026-12-31. Add the `Add` key too.

## Offer it after a screenshot

People take a screenshot of a result card instead of pressing Share. On that page, a screenshot can show a snack bar with a Share action (checked in widget tests, 2026-12-31; not on a device).

- If the app already answers screenshots with something else (a bug report), let the page register itself as the share target and give it priority while its route is current.
- Close the offer when the page is disposed, after the frame. Left open, its action points at a page that is gone and does nothing.

## Card layout

- A long language must not overflow: each one-line text in `FittedBox(fit: scaleDown)`, the body in `Expanded` > `FittedBox(scaleDown)` > `SizedBox(width: ...)`.
- A soft glow behind an object looks dirty on a light background: leave it bare.
- Results saved by an older app may miss the new data: give the card a simpler form for them.

## Tests

- `toImage` and file writes need `tester.runAsync`; inside it, `tester.pump()` in a loop so `endOfFrame` completes.
- Mock `plugins.flutter.io/path_provider` (a temp folder) and `dev.fluttercommunity.plus/share`. The channel's method is `share` for files and for text alike: tell them apart by the `paths` argument.
- PNG size without decoding: `ByteData.getUint32(16)` is the width, `(20)` the height.
- Show every card in every language and expect `tester.takeException()` null.
- To look at the cards, write the PNGs out from a test behind a `--dart-define`, with the app font and `MaterialIcons` loaded by `FontLoader`. Scripts the font lacks show as boxes there, not on a phone. So do emoji.
