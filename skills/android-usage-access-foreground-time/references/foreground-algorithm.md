# Foreground time from raw usage events

Input: events in [from, to], each with package, activity class, type and time. Output: per package, whole seconds in the foreground and the first time it came to the foreground. Verified with unit tests and one real phone (Android 13) on 2026-11-10.

A package is in the foreground while at least one of its activities is resumed.

## Steps

1. Keep types 1, 2, 23 (activity) and 16, 17, 26 (close-all). Sort by time with a stable tie-break on input order: Android returns equal-time events in a meaningful order (resume then pause).
2. Pre-pass, per (package, class): if its first activity event in the window is a pause (2), the activity was already resumed at `from`. Mark it open and start the package's time at `from`.
   - If the first event is a stop (23), it was paused before the window: add nothing.
3. Main loop:
   - Resume (1): if the package had no open activity, start its time at this event. Add the class to its open set.
   - Pause or stop (2, 23): remove the class. If the set became empty, add (t - start) to the package.
   - Close-all (16, 17, 26): add (t - start) for every open package, then clear all open sets. A pause that arrives after it adds nothing. Without this, an app killed without a pause counts until `to`.
4. After the loop, add (to - start) for packages still open.
5. Clamp every time to [from, to]. Round the total down to whole seconds.

## Edge cases to test

- Resume then pause: the gap.
- First event is a pause: counts from `from`.
- Still open at the end: counts until `to`.
- Two activities of one app overlapping: not counted twice.
- An activity open before the window, closed after another one of the same app opened and closed.
- A stop whose pause was before the window: nothing.
- Equal times keep input order.
- Each close-all type ends every open app; a later pause adds nothing; counting restarts on the next resume.
- First open is the first resume, or `from` when already open.
- 29.999 s rounds to 29.

## Window

For a "day" shared by users in many time zones, use a fixed UTC day: [00:00 UTC, min(now, next 00:00 UTC)]. The server should use the same window when clamping.
