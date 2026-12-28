---
name: flutter-image-compress
description: Resize and compress images in a Flutter app on every platform (Android, iOS, macOS, Windows, Linux) before upload or sync. Covers why `dart:ui` alone cannot make JPEG, the `image` package as a pure Dart JPEG encoder on a background isolate, why `flutter_image_compress` does not cover desktop, how to tell a truly transparent image from a PNG with an unused alpha channel, and how EXIF rotation affects target sizes, and how to take a photo with `image_picker` without leaking its place or time, or losing it when Android closes the app. Use when images take too much storage or bandwidth, when a "make it smaller" step makes photos larger, or when picking an image compression package.
---

# Flutter image compress

Checked 2026-11-07 on Flutter 3.47.7, `image` 4.12.0, `flutter_image_compress` 2.5.1.

## 1. `dart:ui` encodes only PNG

`ui.Image.toByteData` gives `png`, `rawRgba`, `rawStraightRgba`, `rawUnmodified`. There is no JPEG or WebP. So a step that "halves a too large image" with `dart:ui` alone turns a photo into PNG, and a photo as PNG takes 3 to 4 times its JPEG size. Measured: a 2048 px photo was 3.9 to 5.3 MB as PNG, 0.5 to 0.7 MB as JPEG at quality 80.

`dart:ui` is still the right tool to decode and scale (native, fast): `ui.instantiateImageCodec(bytes, targetWidth: w)` (or `targetHeight`) keeps the aspect ratio.

## 2. Packages

| Package | Platforms | Notes |
|---|---|---|
| `image` (pure Dart) | All, including Windows and Linux | JPEG, PNG, and WebP (lossy and lossless) encoders. Slow on the UI isolate: run it on a background isolate |
| `flutter_image_compress` | Android, iOS, macOS, web, OHOS (from its pubspec `flutter.plugin.platforms`) | Native and fast, HEIC too. No Windows, no Linux |

`image`'s `WebPEncoder` is lossless by default: `quality` does nothing unless `lossless: false`.

## 3. Pattern: decode with `dart:ui`, encode JPEG with `image` on an isolate

```dart
final codec = await ui.instantiateImageCodec(bytes, targetWidth: width);
final image = (await codec.getNextFrame()).image;
codec.dispose();
final rgba = await image.toByteData(format: ui.ImageByteFormat.rawRgba);
final pixels = TransferableTypedData.fromList([
  rgba!.buffer.asUint8List(rgba.offsetInBytes, rgba.lengthInBytes),
]);
final (w, h) = (image.width, image.height);
image.dispose();
final jpeg = await Isolate.run(() {
  final data = pixels.materialize().asUint8List();
  for (var i = 3; i < data.length; i += 4) {
    if (data[i] != 255) return null; // transparent: keep PNG instead
  }
  return img.encodeJpg(
    img.Image.fromBytes(width: w, height: h, bytes: data.buffer, numChannels: 4),
    quality: 80,
    chroma: img.JpegChroma.yuv420,
  );
});
```

- `rawRgba` is premultiplied. That does not matter here: at alpha 255 premultiplied and straight values are equal, and JPEG is only made when every pixel is opaque
- `Image.fromBytes(numChannels: 4)` defaults to RGBA order and a row stride of `width * 4`, which matches `rawRgba`
- `TransferableTypedData` moves the pixels to the isolate without a second copy; `Isolate.run` returns its result without a copy too
- Keep the result only when it has fewer bytes than the input: a small PNG of few colors can be smaller than its JPEG
- A `.timeout()` on the caller does not stop `Isolate.run`: the work finishes and is dropped

## 4. Transparency: read the pixels, not the format

Many PNGs (screenshots, exported banners) carry an alpha channel with every pixel opaque. Checking "has alpha channel" or "is PNG" keeps them as PNG for nothing. Scan the alpha bytes: any value below 255 means transparent.

## 5. EXIF rotation

Verified: `ui.ImageDescriptor.encoded(...)` reports the size after the EXIF rotation, the decode is rotated, and `targetWidth` applies to the rotated width. A 400×100 JPEG with orientation 6 reads 100×400 and decodes 100×400. So picking the long side from the descriptor and passing it as `targetWidth` or `targetHeight` is safe. The re-encoded JPEG has no EXIF, the rotation is in its pixels.

## 6. Choices worth making explicit

- Off by default when the image is a user's copy: JPEG blurs text in screenshots a little, and many users expect the image exactly as it was
- A long side of 2048 px and quality 80 gave 2 to 4 times smaller files on photos and screenshots (measured with `sips`, not with `image`; the `image` encoder's sizes may differ a little)
- Not verified: JPEG encode time of `image` on a slow phone at 2048 px. Measure before relying on it with a short timeout

## 7. Photos from the camera with `image_picker`

Checked 2026-12-28 in the sources of `image_picker` 1.2.4 (`image_picker_android` 0.8.13+3, `image_picker_ios` 0.8.13+8) and with unit tests. On an Android 17 phone the photo came back after the app's process was ended with the camera open (`settings put global always_finish_activities 1`, then `adb shell am kill <id>`; set it back to 0). A real photo drawn again had no EXIF, IPTC or XMP segment left (the camera had no location access, so GPS is covered by a unit test only). **Not checked on an iPhone.**

- **Details stay in the file.** On Android the picker's own resize (`maxWidth`, `imageQuality`) copies the EXIF, GPS included. `requestFullMetadata: false` does not remove it
- **Replacing the EXIF is not enough.** `injectJpgExif` of `image` replaces only the first EXIF segment. ImageIO, which the iOS picker writes with, repeats the capture date and time in an APP13 (IPTC) segment (seen on macOS). Decode and encode again (section 3): that drops every segment and bakes the rotation in. Test with a JPEG that has GPS and an APP13 segment
- **Android may close the app while the camera is open.** Read `retrieveLostData()` at the next start. It does not say which screen asked, so an image picked elsewhere (a feedback screenshot) comes back too. Save a flag before opening the camera, clear it after, and use the lost file only when the flag is set. Call `retrieveLostData()` either way, so an old result is cleared
- Set `maxWidth` and `maxHeight` when the app has a pixel limit: 48 MP cameras go over it. 4096 keeps a 12 MP photo at its size
- Error codes (`PlatformException`): `camera_access_denied`, `camera_access_restricted` (iOS), `no_available_camera` (Android)
