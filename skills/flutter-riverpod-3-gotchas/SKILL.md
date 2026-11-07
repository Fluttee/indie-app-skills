---
name: flutter-riverpod-3-gotchas
description: Traps of Riverpod 3's automatic retry of failed providers in a Flutter app. A FutureProvider whose read throws is retried for about 38 seconds, `ref.read(provider.future)` waits through all of it, and the UI shows loading with an error underneath. Use when a write path (delete, upload, send) awaits a settings provider, when a test hangs or times out after a provider read fails, when a screen shows "Loading…" forever after an error, or when moving from Riverpod 2 to 3. Also covers a mocktail trap when a method gains a named parameter with a default.
---

# Riverpod 3 gotchas

Riverpod 3 retries a provider whose build throws. That is good for a screen that reads from the network. It is a trap for a write path that awaits a provider to read a setting, and for UI code written for Riverpod 2.

Checked on riverpod 3.4.3 and flutter_riverpod 3.4.3 (2026-11-07), against the source and in tests.

## Retry rules (verified in the source)

- `ProviderContainer.defaultRetry`: at most 10 retries, delays of 200 ms doubling up to 6.4 s. That is about 38 s in all before the provider settles on an error.
- No retry when the error is an `Error` (`TypeError`, `StateError`, ...) or a `ProviderException`. An `Exception` (I/O, platform channel, keychain) is retried.
- While retrying, the state is `AsyncLoading` that carries the error: `isLoading` and `hasError` are both true.
- Per provider: `FutureProvider(..., retry: (count, error) => null)` turns it off. Per container: `ProviderContainer(retry: ...)` or `ProviderScope(retry: ...)`.

## 1. A write path must not await `provider.future` for a setting

Seen: a delete use case read an on/off setting with `await ref.read(settingProvider.future)`. When the storage read threw an `Exception`, the delete waited about 38 s, and a test timed out at 30 s.

Fix, one of:

- Read the source directly in the closure the use case gets: `() => ref.read(storageProvider).getSetting()`, and treat a failure as the safe default (usually off). The provider stays for the settings screen, which invalidates it after a save.
- Or give that provider `retry: (_, _) => null`, if nothing else needs it retried.

Also check any `await ref.read(x.future)` in code that runs on a user action or in the background: upload, send, sync, dispose.

## 2. UI: check `hasError` before `isLoading`

A screen written as `if (isLoading) spinner else if (hasError) message` shows the spinner for the whole retry window, and again on each retry. Check the error first:

```dart
final value = async.asData?.value;
if (value != null) {
  // show it
} else if (async.hasError) {
  // "Not available right now", also while it is tried again
} else {
  // loading
}
```

A widget test that overrides the provider with a failing future sees this at once: it expects the error text and finds the loading text.

## 3. Tests

- A test that hangs right after a provider read fails: look for an awaited `.future` (rule 1) before raising the timeout.
- Not verified: a retry timer left pending when a widget test ends may fail it with "A Timer is still pending". Override providers that touch platform channels (secure storage, preferences) in widget tests, so they do not throw and retry in the first place.

## 4. Related mocktail trap: a new named parameter with a default

Not Riverpod, but it bites in the same change. When a repository method gains `{bool flag = false}`, mocktail records each call with the default filled in. So:

- An old stub `when(() => repo.delete(any()))` still matches calls that pass `flag: false`, but not `flag: true`. Calls with `true` then return null and fail in odd ways.
- Stub with `flag: any(named: 'flag')` where the value does not matter, and verify with the exact value where it does: `verify(() => repo.delete('id', flag: true))`.

Checked with mocktail 1.x (2026-11-07).
