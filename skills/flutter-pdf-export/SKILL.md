---
name: flutter-pdf-export
description: Make and share a PDF from a Flutter app with the `pdf` and `printing` packages, fonts downloaded from Google Fonts at runtime instead of bundled, a preview drawn as page images, and tests that need no network or platform. Covers which scripts the `pdf` package can draw (no Arabic, Devanagari or Thai shaping), loading CJK or Cyrillic Noto fonts only when the text needs them, Helvetica's Latin-1 limit, rasterizing pages for an in-app preview, sharing the bytes with share_plus, and checking the real layout from a test. Use when adding a "export as PDF" or report feature to a Flutter app.
---

# Flutter PDF export

Checked 2026-12-01 on Flutter 3.50.1, `pdf` 3.13.1, `printing` 5.15.1, `share_plus` 13. Verified: building, fonts from Google Fonts, Cyrillic through a Noto fallback, the widget tests below, and on a low-end Android phone (Galaxy A22): fonts download, build and `Printing.raster` of page 1 at 144 dpi took a few seconds. Not verified yet: share on a device, the size of CJK font downloads over mobile data, iOS.

## 1. Packages

| Need | Package | Notes |
|---|---|---|
| Lay out pages | `pdf` (pure Dart) | Widgets like Flutter's under `package:pdf/widgets.dart` as `pw`. `pw.MultiPage` splits tables and columns across pages, with header and footer per page |
| Fonts, preview, print | `printing` | `PdfGoogleFonts.*` downloads a font and keeps it in memory; `Printing.raster` draws pages as images; `networkImage(url)` for a remote image |
| Share the file | `share_plus` | `XFile.fromData(bytes, mimeType: 'application/pdf', name: n)` plus `fileNameOverrides: [n]` |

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

Options for unsupported scripts: leave such user text out (say so in the report), or draw it in Flutter (`dart:ui` paragraph, shaped by the engine) and embed it as an image. Emoji have no color font: strip them.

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

## 5. Gotchas

- `math.min(17, x)` is `num`; pdf sizes want `double`: write `17.0`.
- `pw.CustomPaint` painter gets `(PdfGraphics canvas, PdfPoint size)`: dashed lines with `canvas.setLineDashPattern([3, 2])`, rounded rects with `drawRRect(x, y, w, h, rx, ry)`. Origin is bottom left.
- `PdfColor.toHex()` returns `#rrggbbaa`, which matters when building SVG strings for `pw.SvgImage` (icons from an SVG icon set).
- Dates in the PDF in a fixed language need `initializeDateFormatting('<locale>')` in tests.

## 6. Tests

- Put the renderer (fonts, build, raster) behind a provider or interface; widget tests override it with a fake that returns `%PDF` bytes and a tiny PNG per page. `Printing.raster` needs the platform and fonts need the network.
- Unit-test the PDF builder with Helvetica fonts and ASCII data: check the bytes start with `%PDF-`.
- To see the real layout, a throwaway `flutter test` can download the real fonts: call `TestWidgetsFlutterBinding.ensureInitialized()`, then `HttpOverrides.global = null` (the binding blocks HTTP), build, and write the bytes to a file to open. Delete the test afterwards.
