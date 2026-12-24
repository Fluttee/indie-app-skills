---
name: flutter-android-share-many-images
description: Take several images shared at once into a Flutter Android app (ACTION_SEND_MULTIPLE) without running out of Java heap or losing images. One event per image, one background task per share, addresses kept instead of bytes until Dart listens. Use when adding SEND_MULTIPLE, when a share of many photos crashes with OutOfMemoryError, or when two shares close together lose images.
---

# Several shared images on Android

Written 2026-12-24. The Dart side is unit tested and the Kotlin compiles; not yet tried on a phone.

- Manifest: `SEND_MULTIPLE` beside `SEND` in the `image/*` filter. Read the list with `IntentCompat.getParcelableArrayListExtra(intent, EXTRA_STREAM, Uri::class.java)`, drop nulls, and fall back to `clipData`: some apps fill only that. One image in the list: treat it as a plain `SEND`.
- Do not read ten photos into one event: their bytes sit in the Java heap together, and the codec copies them again. Send **one event per image**, `{pick, images, skipped, more}`, and join them in Dart at `more: false`.
- Read the whole share in **one** task of a single-thread executor. After each image, post the event to the main thread as a `FutureTask` and `get()` it before reading the next. If each image queues the next one instead, two shares close together mix their events, and a joiner that starts over at a new `pick` loses images without a word (found in review).
- Shared before Dart listens: keep the `Uri`s, not the bytes. The read access lives as long as the activity that got the intent.
- Catch `OutOfMemoryError` per image and count it as skipped. Cap the count, each image and the total, and tell the user how many were left out.
- After a sign-out, drop what is pending and stop the read (a generation counter checked in the posted task), so nothing goes to the next account.
- Apps that clear the start intent on recreate or from Recents need `ACTION_SEND_MULTIPLE` in that check too, or the share runs twice.
