---
name: flutter-pdf-export
description: Make and share a PDF from a Flutter app with the `pdf` and `printing` packages, fonts downloaded from Google Fonts at runtime instead of bundled, a preview drawn as page images, and tests that need no network or platform. Covers which scripts the `pdf` package can draw and drawing the others (Arabic, Hebrew, Devanagari, Thai) with Flutter's text engine as images, loading CJK or Cyrillic Noto fonts only when the text needs them, Helvetica's Latin-1 limit, rasterizing pages for an in-app preview, sharing the bytes with share_plus, and checking the real layout from a test. Use when adding a "export as PDF" or report feature to a Flutter app.
---

# Flutter PDF export

Checked 2026-12-01 on Flutter 3.50.1, `pdf` 3.13.1, `printing` 5.15.1, `share_plus` 13. Verified: building, fonts from Google Fonts, Cyrillic through a Noto fallback, the widget tests below, and on a low-end Android phone (Galaxy A22): fonts download, build and `Printing.raster` of page 1 at 144 dpi took a few seconds. Share on that phone: the share sheet gets the file with its name, and the file is a valid PDF. Shaped text images (section 3) checked in a `flutter test` with Noto fonts registered: Devanagari conjuncts and pre-base vowels, Thai stacked marks, Arabic joining, Hebrew right to left all correct. Same on the Android phone with system font fallback (Devanagari, Arabic, Thai, Hebrew in a name, quotes and a table cell). Save to the phone with `file_picker` checked on the same phone (section 4). Not verified yet: the size of CJK font downloads over mobile data, iOS.

## 1. Packages

| Need | Package | Notes |
|---|---|---|
| Lay out pages | `pdf` (pure Dart) | Widgets like Flutter's under `package:pdf/widgets.dart` as `pw`. `pw.MultiPage` splits tables and columns across pages, with header and footer per page |
| Fonts, preview, print | `printing` | `PdfGoogleFonts.*` downloads a font and keeps it in memory; `Printing.raster` draws pages as images; `networkImage(url)` for a remote image |
| Share the file | `share_plus` | `XFile.fromData(bytes, mimeType: 'application/pdf', name: n)` plus `fileNameOverrides: [n]` |
| Save the file on the phone | `file_picker` | `FilePicker.saveFile(fileName: n, bytes: b, mimeType: 'application/pdf')`, see section 4 |

`printing`'s `PdfPreview` widget is a full viewer with its own toolbar. For a preview that matches the app's design, rasterize and show `Image.memory` instead.

## 2. Fonts at runtime, not bundled

```dart
final fonts = await Future.wait([
  PdfGoogleFonts.<family>Regular(),
  PdfGoogleFonts.<family>Bold(),
  if (needsCyrillic) PdfGoogleFonts.notoSansRegular(),
  if (needsJapanese) PdfGoogleFonts.notoSansJPRegular(),
  if (needsKorean) PdfGoogleFonts.notoSansKRRegular(),
  if (needsChinese) PdfGoogleFonts.notoSansSCRegular(),
]);
final theme = pw.ThemeData.withFont(
  base: fonts[0], bold: fonts[1], fontFallback: fonts.sublist(2),
);
```

- Every family on Google Fonts has a generated method (static instances such as `...ExtraBold()`), so a variable font is not an issue.
- CJK Noto files are large (several MB each): scan the text first and load only the scripts it uses. Kana means Japanese, Hangul means Korean, Han alone means Chinese.
- A failed font download throws: show a retry, not a broken PDF.

## 3. Scripts the `pdf` package cannot draw

The package has no general shaping engine (no HarfBuzz). It only has:

- Arabic letter forms (`src/pdf/font/arabic.dart`, mapped to Presentation Forms) and bidi reordering (`bidi_utils.dart`), used only when the text widget has `textDirection: pw.TextDirection.rtl`. So Arabic and Hebrew can work per text block with an RTL direction and a font that has those glyphs. Not verified visually yet.
- Nothing for Devanagari, Bengali, Tamil and other Indic scripts (vowel signs that move before the consonant, conjuncts), or for Thai and Khmer mark stacking: they come out wrong even with the right font.

Options for unsupported scripts: leave such user text out (say so in the report), or draw it with Flutter's text engine (HarfBuzz) as an image. The image is not selectable text, which is fine for a name, a note or a quote. Emoji have no color font: strip them.

### Drawing a text as an image

```dart
Future<(Uint8List png, double width, double height)> shapeText(
  String text, {required double maxWidthPt, required double fontSizePt, String? fontFamily}) async {
  const scale = 4.0; // pixels per point: 288 dpi
  final rtl = Bidi.detectRtlDirectionality(text); // package:intl
  final p = (ui.ParagraphBuilder(ui.ParagraphStyle(
            textDirection: rtl ? ui.TextDirection.rtl : ui.TextDirection.ltr,
            fontFamily: fontFamily, fontSize: fontSizePt * scale))
          ..pushStyle(ui.TextStyle(color: const ui.Color(0xFF000000),
              fontFamily: fontFamily, fontSize: fontSizePt * scale))
          ..addText(text))
        .build()
      ..layout(ui.ParagraphConstraints(width: maxWidthPt * scale));
  final w = math.max(1, (rtl ? maxWidthPt * scale : p.longestLine).ceil());
  final pad = (fontSizePt * scale * .3).ceil(); // stacked marks
  final h = p.height.ceil() + 2 * pad;
  final rec = ui.PictureRecorder();
  ui.Canvas(rec).drawParagraph(p, ui.Offset(0, pad.toDouble()));
  final img = await rec.endRecording().toImage(w, h);
  final png = (await img.toByteData(format: ui.ImageByteFormat.png))!.buffer.asUint8List();
  img.dispose();
  p.dispose();
  return (png, w / scale, h / scale);
}
// In the PDF: pw.Image(pw.MemoryImage(png), width: w, height: h)
```

- Detect what needs it from the code points (anything not Latin, Cyrillic, Greek or CJK) and pre-render before building the document: `pw` widgets build synchronously.
- Give each text the width its slot has in the layout (page width less margins and padding), and look the image up by (text, width, size) so the builder and the pre-render agree.
- Right to left text: lay out at the full slot width so it lines up on the right; left to right text can be cut to `longestLine`.
- Pad above and below: Thai tone marks and Arabic marks go past the line box and are cut off without it (seen in a test, 0.3 em fixed it).
- Same look as the PDF: register the downloaded Google Font with Flutter once, `FontLoader('<family>')..addFont(Future.value((font as pw.TtfFont).data))`, then `load()`. Letters the font lacks fall back to the system fonts on a device.

`pw.Font.helvetica()` (the default) covers Latin-1 only: curly quotes, `…` and most Unicode print "Unable to find a font to draw" and draw nothing. Fine for tests, never for output.

## 4. Preview and share

```dart
final pages = await Printing.raster(bytes, pages: onlyFirst ? const [0] : null, dpi: 144)
    .asyncMap((page) => page.toPng())
    .toList();
```

- 144 dpi is sharp enough on a phone for an A4 page shown full width.
- A teaser (for a locked feature) can raster page 1 only and blur its lower part with `BackdropFilter` inside a `ClipRRect`.
- Put the PDF page on white whatever the app theme: it is paper.
- On iPad the share sheet needs `sharePositionOrigin` from the button's `RenderBox`.

### Save to the phone (Android)

The Android share sheet often has no "save to device" target, so a share button alone cannot keep the file. Checked 2026-12-01 with `file_picker` 13.4.1 (`android_file_picker` 2.2.2) on a Galaxy A22:

- `FilePicker.saveFile(fileName:, bytes:, mimeType:)` opens the system "save as" screen (`ACTION_CREATE_DOCUMENT`, Storage Access Framework) with the name filled in; the plugin writes the bytes itself. No storage permission or manifest change in the app.
- It returns `null` when the user backs out and a URI when saved: say "saved" only for a URI, nothing on cancel.
- A second call while the screen is open throws `PlatformException` code `already_active`: treat it as a cancel, not a failure.
- Put it behind a provider (true saved, null cancelled, false failed) so widget tests override it.
- Layout: a Save and a Share button side by side do not fit 17 px labels on a 360 dp phone (about 97 px per label). A full width Share with a text button "Save" under it fits every language.
- Not verified: iOS (Files has "Save to Files" in the share sheet already).

## 5. Gotchas

- `math.min(17, x)` is `num`; pdf sizes want `double`: write `17.0`.
- `pw.CustomPaint` painter gets `(PdfGraphics canvas, PdfPoint size)`: dashed lines with `canvas.setLineDashPattern([3, 2])`, rounded rects with `drawRRect(x, y, w, h, rx, ry)`. Origin is bottom left.
- `PdfColor.toHex()` returns `#rrggbbaa`, which matters when building SVG strings for `pw.SvgImage` (icons from an SVG icon set).
- Dates in the PDF in a fixed language need `initializeDateFormatting('<locale>')` in tests.

## 6. Tests

- Put the renderer (fonts, build, raster) behind a provider or interface; widget tests override it with a fake that returns `%PDF` bytes and a tiny PNG per page. `Printing.raster` needs the platform and fonts need the network.
- Unit-test the PDF builder with Helvetica fonts and ASCII data: check the bytes start with `%PDF-`.
- To see the real layout, a throwaway `flutter test` can download the real fonts: call `TestWidgetsFlutterBinding.ensureInitialized()`, then `HttpOverrides.global = null` (the binding blocks HTTP), build, and write the bytes to a file to open. Delete the test afterwards.
- `dart:ui` rendering (`toImage`) in a widget test needs `tester.runAsync`.
- The test engine has no system fonts, so shaped text in other scripts draws boxes unless you register a Noto face for it with `FontLoader`. One family per script: several fonts loaded into the same family do not fall back to each other.
- The test font draws every glyph as a square as wide as the font size, so it is much wider than a real font: a "label stays on one line" check in a widget test fails for labels that fit on a phone. Use widget tests to catch overflow only, and check wrapping on a device.
- To look at every page on macOS without poppler, render with PDFKit from a Swift script: `PDFDocument(url:)`, `page.thumbnail(of:for: .mediaBox)`, then write a PNG. `qlmanage -t` shows page 1 only.
