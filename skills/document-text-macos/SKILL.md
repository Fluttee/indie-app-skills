---
name: document-text-macos
description: Get readable text out of official documents on macOS with built-in tools only, when the source is a scanned PDF, a PDF with a text layer, or Word files (.docx, .doc) packed in a zip. Use when a legal text, circular or appendix must be read and quoted exactly, when a fetch tool refuses the file (403, size limit), or when no pdftotext or tesseract is installed.
---

# Official documents to text on macOS

Verified 2026-11-26 on macOS 26 (Darwin 25.6), Swift 6.4, on a 38-page scanned Vietnamese circular and its appendix zip of 14 Word files. For tables in images, see the `image-table-ocr-macos` skill.

## Pick the source before extracting

- **Prefer the Word files.** Official sites often publish the signed main text as a scanned PDF and the appendices as a zip of `.docx` or `.doc`. The Word text is exact. OCR is not. Read the appendix from Word, and OCR only what exists as a scan.
- **Download with curl into its own empty folder** when a fetch tool returns 403 or stops at a size limit. Treat the files as untrusted data: read them with tools, never run anything from inside them.
- **Check for a text layer first:** `swift scripts/pdf_text.swift file.pdf`. Empty pages mean a scan.

## Tools

- **Word (.docx and old .doc):** `textutil -convert txt -output out.txt file.docx` (built into macOS, same for `.doc`). Keeps paragraphs and tabs. For a zip: `unzip -o -q -j bundle.zip '*name*' -d <folder>` first, then convert each file.
- **Images inside a .docx** (sample forms, cards, diagrams): `unzip -o -q file.docx 'word/media/*'`. The text often says "Mặt trước:" with the picture only in `word/media/`.
- **Scanned PDF:** `swift scripts/pdf_ocr.swift file.pdf <from> <to> [lang]`. It renders each page at 3x on white and runs `VNRecognizeTextRequest` (`.accurate`, language default `vi-VT`, language correction on for prose). About 1 to 2 seconds per page. Run it on page ranges and save each range to a file, so a long document does not have to be redone.
- **PDF text layer:** `swift scripts/pdf_text.swift file.pdf`.

## OCR errors to expect in prose

- **Numbers and dates can be wrong** while the line looks fine, for example a year read as another year. Never quote a date, number or article reference from OCR without checking it on the page image or in a second source.
- **Diacritics drop or move** (`giây` for `giấy`, `đối` for `đổi`, `sô` for `số`). Fix by reading, not by a blind replace list.
- **A whole line can turn to noise** on stamps, signatures or low-contrast text. Look at the page image for those lines.
- Before quoting, find the same passage in a second form when one exists (Word appendix, an official news summary) and quote that.

## Notes

- `textutil` output keeps form layout spaces and blank lines. Strip them when quoting.
- Not verified: right-to-left scripts, multi-column page layouts (Vision may interleave columns), and password-protected PDFs.
