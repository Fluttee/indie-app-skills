---
name: apple-xcstrings-scripted-edits
description: Rename, add or remove keys in an Apple String Catalog (Localizable.xcstrings) with a script instead of the Xcode editor, without a noisy diff or stale keys. Covers the exact JSON format Xcode writes, where to insert new keys, renaming keys when Swift literals are the keys, keys looked up through a runtime wrapper (marked stale but still compiled), and how to check the built .lproj tables. Use when shortening or rewording many UI strings across several languages, or when a catalog diff is much larger than the change.
---

# Scripted edits to a String Catalog

Checked 2026-12-01 with Xcode on the macOS 27.0 SDK, `sourceLanguage` en, 7 extra locales. Python 3 standard library only.

## 1. Round-trip format

- `json.dumps(data, indent=2, separators=(",", " : "), ensure_ascii=False)` with **no trailing newline** gave a byte-identical copy of the Xcode-saved file. Check this first on your file: load, dump, `diff`. If it is not identical, fix the dump options before editing anything.
- Python dicts keep insertion order, so loading and dumping keeps Xcode's key order.

## 2. Key order

- Xcode's order is **not** `sorted()`, and not a plain case-insensitive sort either: keys starting with punctuation or symbols (`%@ …`, `· %@`) sit in places Python does not predict.
- Do not re-sort the whole `strings` dict: it moves hundreds of unrelated entries.
- Insert each new key before the first existing key that **starts with an ASCII letter** and compares greater (`casefold()`). Comparing against every key failed: the first key in the file started with `·`, which compares greater than letters, so all new keys landed at the top.
- After the edit, check that the old keys kept their relative order (list of shared keys before == after) and print each new key with its neighbours.

## 3. Swift literals as keys

- With `Text("…")`, `Button("…")` and similar, the English text is the key. Changing the English means: remove the old entry, add the new key with every locale, keep the old `extractionState` if the key is only used at runtime (see 4).
- Placeholders follow the interpolated type (`\(intValue)` gives `%lld`). Translations that move arguments need `%1$lld`, `%2$lld` (see the `apple-localized-format-arguments` skill).
- Removing a footer or a string from code: delete its catalog entry too, or it stays as a stale key forever.
- Two strings that will show at the same time and collapse to the same text after a rewrite (for example two different "Loading … data…" lines both becoming "Loading…") show the same word twice. Hide one when merging them.

## 4. Keys used through a runtime wrapper

- Keys passed as a `String` variable to a custom lookup (`Bundle.localizedString`, a wrapper such as `AppLocalization.string(key)`) are not extracted by the compiler, so the catalog marks them `"extractionState" : "stale"`.
- Stale entries **are still compiled** into `<lang>.lproj/Localizable.strings` and work at runtime (verified in the built app). Do not delete them as unused without searching the code for the key.
- New runtime-only keys were marked `"manual"` (a hand-added key) and compiled fine; the build left the marker as is. Not verified: whether Xcode would mark them stale on its own if left without a state.
- A key that becomes a literal (`Text("Loading…")`) can drop its stale marker.

## 5. Verify

1. `xcodebuild … build` or `test`. In this check the build did not rewrite the catalog (git status unchanged afterwards); if it does on your setup, commit what Xcode wrote.
2. Read the built tables: `plutil -convert json -o - <App>.app/Contents/Resources/<lang>.lproj/Localizable.strings`. Check each new key has the right value and no old key is left.
3. Search the code for every removed key (`rg -n "old text"`) and the tests that assert the old text.
4. Run the format-argument test from `apple-localized-format-arguments` if the project has it.
