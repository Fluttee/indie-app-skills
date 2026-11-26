---
name: android-clipboard-sensitive-flag
description: ClipDescription.EXTRA_IS_SENSITIVE (Android 13+) makes keyboards (Gboard, the Xiaomi keyboard) show a copied text as **** in their clipboard strip and suggestions, while a paste still gives the full text. Set it only for secrets (passwords, codes), not for ordinary copies. Use when users report that a copy from the app shows as stars in the keyboard, or when deciding whether a clipboard write should be marked sensitive.
---

# The clipboard "sensitive" flag on Android

Checked 2026-11-22 on Xiaomi HyperOS 1.0 (Android 13) with Gboard and the Xiaomi keyboard.

## What it does (verified)

```kotlin
val clip = ClipData.newPlainText(label, text)
clip.description.extras = PersistableBundle().apply {
    putBoolean(ClipDescription.EXTRA_IS_SENSITIVE, true) // Android 13+ (API 33)
}
clipboard.setPrimaryClip(clip)
```

- The system copy preview hides the text.
- Gboard's clipboard strip and the Xiaomi keyboard's paste suggestion show `****`.
- A paste still inserts the full text. Users read the stars as "the copy failed" or "something is wrong".
- Not every keyboard honors it. Samsung Keyboard on One UI with Android 13 (Galaxy A22, checked 2026-11-27) shows the full text in its paste suggestion and keeps it in its clipboard panel, though `primaryClipDescription.extras` had the flag. Samsung also shows a "copied" toast, not the system preview. So a keyboard showing the text does not prove the flag is missing: read the extras from the app to check.

## When to set it

- Yes: passwords, one-time codes, keys, card numbers.
- No: ordinary text, links, notes, or a clipboard sync app's copies. If the same text is already visible elsewhere (a notification, a list in the app), the flag hides nothing useful.

To drop it, write the clip without extras: `ClipData.newPlainText(label, text)`, or `ClipData(ClipDescription(label, arrayOf(mime)), ClipData.Item(uri))` for a URI.

Not verified yet on the device: that the keyboards show the text again once the flag is gone (expected, recheck).

## Test (verified, Robolectric 4.17)

```kotlin
@Test @Config(sdk = [33])
fun copyIsNotSensitive() {
    writeText(context, "hello")
    val d = context.getSystemService(ClipboardManager::class.java).primaryClipDescription!!
    assertFalse(d.extras?.getBoolean(ClipDescription.EXTRA_IS_SENSITIVE) == true)
}
```

See `flutter-plugin-kotlin-unit-tests` for the Robolectric setup.

To read the flag other apps set, and the marks on other platforms, see `clipboard-private-mark`.
