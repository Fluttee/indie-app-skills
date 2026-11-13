---
name: apple-localized-format-arguments
description: Keep translated format strings safe on Apple platforms (String(format:), NSString stringWithFormat, String Catalogs .xcstrings, .strings). A translation that moves arguments without %n$ positions makes String(format:) read the wrong argument and can crash (SIGSEGV in _NSDescriptionWithStringProxyFunc / __CFStringAppendFormatCore). Covers how to write reordered translations, a unit test that catches the mistake in every built .lproj, and how to recognise the crash in a report. Use when adding or reviewing translations of strings with %@, %lld, %d and similar, or when a crash log shows those frames.
---

# Argument order in localized format strings

Checked 2026-11-12 on macOS 26.6, Xcode 27.1, Swift 6.4, with a String Catalog (`Localizable.xcstrings`) and `String(format:locale:arguments:)`.

## 1. The bug

- `String(format:)` takes arguments in the order the code passes them. A specifier without a position (`%@`, `%lld`) takes the next argument.
- Languages often reorder a sentence. If a translator writes `"在最近 %lld 个样本中 %@ 增加了 %@"` for the key `"%@ grew by %@ over the last %lld samples"`, the first `%lld` reads a string pointer (prints a garbage number) and the last `%@` reads an integer as an object pointer.
- Result: `SIGSEGV` with `_NSDescriptionWithStringProxyFunc` and `__CFStringAppendFormatCore` on the stack, called from app code. Verified by formatting the bad string with `("name", "1.20 GB", Int64(5))`.
- It only crashes in the affected languages, and only when that string is shown, so it rarely shows up in testing.

## 2. The fix

- Number every argument in a translation that changes the order: `"在最近 %3$lld 个样本中 %1$@ 增加了 %2$@"`. Positions refer to the order in the code, not in the sentence.
- Keep the length modifier and type the same as in the key (`%3$lld`, not `%3$d`).
- Numbering the source key too (`%1$@ … %3$lld`) is allowed and makes the intent clear to translators. If one specifier in a string is numbered, number all of them.
- Do not try to fix it in code by reordering arguments per language.

## 3. A test that catches it

In a test target hosted in the app, read each built `.lproj/Localizable.strings` (String Catalogs compile to it) and compare, for every key that contains `%`, the map "argument position -> length modifier + conversion" of the key and the translation:

- Regex per specifier: `%(?:(\d+)\$)?[-+ #0']*\d*(?:\.\d+)?(hh|h|ll|l|q|L|z|t|j)?([@dDiuUxXoOfFeEgGcCsSpaA%])`.
- Skip `%%`. A specifier without a position gets the next sequential index.
- Fail with the language, key and translation in the message.
- Also format the riskiest strings in every language (`AppLocalization.formatted(...)` or your wrapper) and check the arguments appear. Skip the "System" language there: its locale can print digits in another script (`ar-EG` gives `٧`), so `contains("7")` fails on such machines.
- Require the `.lproj` of every supported language with `#require`, instead of skipping missing ones, so the test cannot pass silently. The source language can get an `.lproj` too (it did: `en.lproj` was built), so do not count on it being absent.
- Prove the test once: run it against the old, wrong translations and see it fail with exactly the broken strings.

Not covered by that regex (add them if the app uses them): `*` width or precision, plural variations (`.stringsdict` or catalog variations).

## 4. Reading a crash report

- `String(format:)` frames plus `_NSDescriptionWithStringProxyFunc` almost always mean a `%@` got a non-object. Check translations before the code: the code may be right in the source language.
- Ask the reporter for their macOS language (System Settings > General > Language & Region) and the `.ips` file.
