---
name: flutter-android-clipboard-image-as-text
description: On Android, Flutter's Clipboard.getData can return an image's raw bytes as text (starting with "�" then "PNG") when the copy is a content URI, as Samsung Gallery's "Copy to clipboard" is. Check the clip's MIME types before reading text. Use when a Flutter app that reads or syncs the clipboard sees garbage text after an image copy on Android, or must tell image clips from text clips.
---

# Android image clips read as text in Flutter

Checked on 2026-11-19 with Flutter 3.50, on a Samsung Galaxy A22 (One UI, Android 13), Samsung Gallery "Copy to clipboard". Other gallery apps and phones are not checked. Chrome's "Copy image" was not affected on the same phone.

## Why it happens

- `Clipboard.getData(Clipboard.kTextPlain)` goes to `PlatformPlugin.getClipboardData` in the Flutter engine (Android).
- When the clip item has no text but has a `content://` URI, the engine asks the provider for a `text/*` stream (`openTypedAssetFileDescriptor(uri, "text/*", null)`), then calls `item.coerceToText()`.
- A provider that serves the image bytes for that request (Samsung Gallery does) makes `getData` return the image file as a string: `"�PNG\r\n..."`. The app then treats an image copy as text.
- A provider that refuses `text/*` (Chrome's) makes `getData` return null, so the usual "no text, try the image" logic works.

## Fix

Before reading text on Android, check the clip's types without reading its data. If it is an image, skip the text read and go to the image path.

```kotlin
// In a small plugin method, e.g. hasImage(): reads no data, so no Android 13+ "pasted from" toast.
val description = clipboardManager.primaryClipDescription ?: return null
return description.hasMimeType("image/*")
```

```dart
Future<String?> readText() async {
  if (!kIsWeb && defaultTargetPlatform == TargetPlatform.android) {
    try {
      if (await native.hasImage() ?? false) return null; // an image clip
    } catch (_) {
      // Cannot tell: read the text as before.
    }
  }
  final data = await Clipboard.getData(Clipboard.kTextPlain);
  return (data?.text?.isEmpty ?? true) ? null : data!.text;
}
```

- `primaryClipDescription` returns null while the app is in the background (Android 10+), so fall back to the old read in that case.
- Trade-off: a clip with both a real text item and an image type loses its text. This is rare, and the image path still runs. To keep the text, check `!description.hasMimeType("text/*")` too, but only if the app's image reader handles every image type that can be on the clip.
- Do not detect the bytes after the read: `coerceToText` has already pulled the whole file over the channel, and a check like "starts with �" is a guess.

## Testing

- Unit test: mock the plugin's method channel to answer `hasImage` with true, set the mocked `Clipboard.getData` text to `'\u{FFFD}PNG'`, and expect no text and no `Clipboard.getData` call. Set `debugDefaultTargetPlatformOverride = TargetPlatform.android` in the test body with `addTearDown` (in `setUp` the binding's invariant check fails).
- Device: push a PNG with `adb push x.png /sdcard/Pictures/` and run a media scan. Open it in Samsung Gallery, then More options > Copy to clipboard. The image should go through the image path, not reach the app as text.
