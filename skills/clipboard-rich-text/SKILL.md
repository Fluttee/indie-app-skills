---
name: clipboard-rich-text
description: How to read and write formatted text (HTML) beside plain text on the macOS and Windows clipboards, and how to add it to an app that already syncs or stores plain text without breaking older builds. Covers RTF to HTML on macOS, the charset mark that keeps accents, the CF_HTML byte offsets on Windows, one write for both formats, size limits, and Paste as Text. Use when a clipboard, notes or sync app should keep bold, links, lists or tables of a copy.
---

# Formatted text on the clipboard

Written 2026-12-24. "Verified" means run on macOS 26 on that date. The Windows part was only syntax-checked, not built or run.

## Packages (sources read 2026-12-24)

- `pasteboard` 0.6.2: reads HTML on Windows, Android and web, not macOS. Writes it nowhere
- `super_clipboard` 0.9.1: reads and writes everywhere, through Rust (precompiled files at build time, or a toolchain)
- `rich_clipboard` 1.0.1: needs Dart below 3
- With a native clipboard plugin of your own already, two formats are a small addition

## macOS

- Read `public.html`; if missing, `public.rtf` through `NSAttributedString` (TextEdit, Pages and Notes give RTF)
- Write `.html` and `.string` in one `declareTypes`, then both `setString`
- **Put `<meta charset="utf-8">` first in the HTML you write** (verified): without it apps read the bytes as Windows-1252, and "chào" pastes broken. First, so it wins over another charset further in

## Windows

- Format name `HTML Format` (CF_HTML), UTF-8, with a header of byte offsets: `StartHTML`, `EndHTML`, `StartFragment`, `EndFragment`. Offsets count bytes, not characters
- Read by the offsets, not by the `<!--StartFragment-->` comments: some apps leave the comments out. Check every offset against the block size first
- Write `CF_UNICODETEXT` and CF_HTML between one `EmptyClipboard` and `CloseClipboard`
- Not verified: how long the source app takes to render a large table when asked for it

## Rules

- Plain text stays the main content: search, dedupe and previews use it. HTML is an extra that may fail, and a failure means plain text, never an error
- Read the HTML only for a new copy that is not marked private, then check the change count again, so it never belongs to another copy
- Set a limit in bytes (256 KiB here), before compression, and stop unpacking at the same limit
- Never render copied HTML to show it: it can load remote images
- Give "paste without formatting" a key. `Shift+Enter` is what other pickers use

## A global "Paste as Text" shortcut

Written 2026-12-24. Built on macOS and covered by Dart tests; the key handling is not checked by hand on either system.

- Check paste access first (`CGPreflightPostEventAccess` on macOS). Without it, ask, and leave the clipboard alone
- Save the formatted copy to the history, write the text back alone, tell your own monitor to ignore that write, then send the paste keys. Keep the private mark
- A copy made while this runs is overwritten and lost (added 2026-12-29, unit tests only). Read the change count before the save, compare it right before the write, and start over when it moved. Reading the count after the save misses a copy made during it
  - Bound the tries and write nothing when they run out. Allow more than three: on Windows an app that renders on request (Excel) can move the count once for the text and once for the HTML
  - A tiny gap between the last compare and the write stays
- The shortcut's keys are still down when it fires. Wait for all modifiers to be up (`CGEventSource.flagsState`, `GetAsyncKeyState`), with a limit, or the app sees another shortcut
- Remember the app in front at the press, and paste only while it is still in front
- Ignore it while your own picker is open: the paste would land in its search field
- The formatting is lost for good when the app does not save copies by itself, and copied files turn into their names: say so in the docs

## Adding it to synced rows

- A new nullable column, not a new format inside the old one: builds that do not know the column go on with the text
- With end-to-end encryption, seal it apart and bind it to the row and to a keyed hash of the text, so a server cannot move it beside another text
- PostgREST answers `PGRST204` when the column does not exist: match it by the column's name, send again without it, and remember it
- Count its bytes in every quota path (insert, delete, replace oldest), and test that a full delete returns the count to 0
