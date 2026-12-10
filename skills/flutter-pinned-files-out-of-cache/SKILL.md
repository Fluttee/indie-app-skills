---
name: flutter-pinned-files-out-of-cache
description: Keep files a user pins, favorites or saves for offline use on the device when the server copy expires. Covers why the OS cache directory loses them, moving a file between the cache and the app support directory, downloading on pin, a catch-up pass at sync start, and what never to release. Use when a pinned or favorited item (image, attachment, audio) shows "no longer available" while its list row is still there.
---

# Pinned files out of the OS cache

Checked 2026-12-10 in a Flutter app (`path_provider` 2.x, iOS, Android, macOS, Windows) that syncs encrypted blobs through a server that deletes them after a fixed number of days.

## The trap

A list row and its file live in two places. Pinning protects the row (history limits skip it), not the file:

- Downloaded files usually sit in `getApplicationCacheDirectory()`. iOS empties it when storage runs low, Android clears the app cache under pressure or from Settings. The code then downloads again.
- Once the server copy has expired, that download returns 404 and the pinned item shows as gone, with its thumbnail still in the list.
- Items another device sent and this device never opened were never downloaded at all.

## The fix pattern

1. **Two folders.** Cache dir for files the server still has. `getApplicationSupportDirectory()/<own folder>` for files that may be the only copy: the user's own unsent files, and pinned ones. Exclude the support folder from backups (iOS `NSURLIsExcludedFromBackupKey` via a small native call, Android backup rules). A reader looks in the support folder first, then the cache.
2. **Move, do not copy.** `File.rename`, and on a `FileSystemException` (different volumes) copy to `<target>.<random>.tmp`, rename the temp onto the target, then delete the source. A missing source is fine (deleted or moved meanwhile). On a failure, the source stays put.
3. **On pin:** move the cached file to the support folder. If it is not on the device, download it now while the server still has it, then move it. Run this after the pin is saved, fire-and-forget, so the pin button does not wait on the network. If the server says it is gone, mark the row as gone right away.
4. **Every way to pin.** Pin, pin-many, and "move to folder" (which pins too) all trigger it.
5. **Catch-up at sync start:** for every pinned file, move any cached copy (no network). Download the ones still missing only if they were copied within the server's retention plus a margin (for example 7 days retention, 8 day window), so long-gone ones are not asked for on every launch.
6. **Keep first, download second.** Do the no-network moves for all items before any download, and catch each download's error separately (rethrow the first at the end). Otherwise one offline failure leaves the remaining pinned files in the cache.
7. **Upload path:** after the user's own file is uploaded, it normally moves back to the cache. Skip that while it is pinned. If the pins cannot be read, treat it as pinned (fail safe).
8. **Opening a pinned file:** after a download caused by a tap, move it to the support folder too, after checking the session/key is still the same.
9. **On unpin:** move only other devices' files back to the cache. Leave this device's own files where they are, because you cannot cheaply tell whether one was ever sent. They go when their row goes.
10. **Size-based trim** lists only the cache folder, so pinned files are never evicted. The orphan sweep covers both folders, keyed by the ids still in the history.

## Accepted limits

- Files already gone from the server before the fix cannot be recovered.
- There is a narrow race: a pin check passes, then the user re-pins, so a file can land back in the cache. The next sync-start pass fixes it.

## Test gotcha (mocktail)

`any(named: 'x')` and `captureAny(named: 'x')` also match calls where `x` is `null`. When a method is called both with and without that argument, the later stub wins for both and the capture collects both calls. Use `any(named: 'x', that: isNotNull)` and `captureAny(named: 'x', that: isNotNull)`.
