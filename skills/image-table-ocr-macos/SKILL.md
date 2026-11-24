---
name: image-table-ocr-macos
description: Turn a table that only exists as images or a scanned PDF (schedules, price lists, notices) into typed rows on macOS, with the built-in Vision OCR and a grid-line cell split, then verify the rows. Use when a source publishes a dense table as pictures, when tesseract has no data for the language, or when OCR output must be checked before it goes into a data file.
---

# Table images to rows with macOS Vision

Verified 2026-11-24 on macOS 26 (Darwin 25.6), Swift 6, Python 3 with numpy and Pillow, on Vietnamese tables of 60 to 130 rows.

## Rules that decide the result

- **OCR is a check, not the source.** Type or clean the rows, then compare them with the image by eye, page by page. OCR catches what the eye skips (a quantity, a date), the eye catches what OCR breaks (diacritics, look-alike letters).
- **Use Vision, not tesseract, for languages tesseract lacks.** A default tesseract install often has no data for the language. `VNRecognizeTextRequest` ships with macOS: `.accurate`, set `recognitionLanguages` (for example `["vi-VT", "vi"]`), and turn `usesLanguageCorrection` off so codes and numbers are not "corrected" into words.
- **Split ruled tables into cells.** Whole-page OCR merges neighbouring columns and drops short cells. Find the dark grid lines, crop each cell, upscale it 3x on a white margin and OCR it alone (`scripts/grid.py`).
- **Expect these misreads** and fix them with a small replace list per job, never by guessing:
  - digits flipped or swapped in short numbers (600 read as 009, 900 as 006)
  - `1` read as `l`, `I` or `L` inside codes (A1, C1), `0` read as `O` (B01)
  - Cyrillic look-alikes (С, Е, В) inside Latin words
  - dropped or wrong diacritics, and accents on the wrong vowel
- **Short single-token cells go missing.** A cell holding only "A" or "A1" may not be returned at all. Align OCR cells with typed rows with `difflib.SequenceMatcher` on normalized values, not by position, so one gap does not shift every row after it.
- **Cross-check totals.** Compare the row count, the sum of numeric columns and the list of dates between the OCR output and the typed rows. Equal sums with a different order still need a look.

## Pipeline

1. Get the largest image the source has. Convert a PDF page at about 200 dpi.
2. Build the OCR tool once: `swiftc -O scripts/ocr.swift -o scripts/ocr`. `scripts/ocr <image>` prints `x y w h<TAB>text` per line, normalized, origin top-left.
3. Ruled table: `python3 scripts/grid.py <page.png> <workdir>` prints `{rows, cols, cells}`. If it finds no lines, lower the darkness threshold (`< 110`) or the line length share (`0.6`). Without rules, OCR the whole page and group lines by their `x` into columns.
4. Clean the cells into rows: join wrapped lines, apply the replace list, normalize separators the way the target data already writes them.
5. Verify: totals and dates against a second OCR pass, an aligned diff of each short column, then every row against the image by eye. Crop and zoom the image for small print.

## Notes

- Merged cells (one date spanning several rows) come back empty for the lower rows. Carry the value down.
- Header rows and page totals are not data rows. Drop them by pattern, then recheck the count.
- Not verified: tables without any ruled lines on photos taken at an angle. Straighten them first.
