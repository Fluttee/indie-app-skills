---
name: flutter-fast-encrypted-unlock
description: Opening a Flutter app with client-side encryption (PIN or password derived key, data on a backend such as Supabase) without waiting for the network at launch. Covers the local-first unlock with a background server check, single-flight reads keyed by user, a 2x faster pure-Dart PBKDF2-HMAC-SHA256, why cryptography_flutter was not a drop-in, starting auth behind the splash with a minimum set by its animations, and read-only checks alongside the reconnect pull. Use when launch or the first screen after sign-in waits on key checks, when PBKDF2 is slow, or when reviewing such code.
---

# Fast unlock for client-side encrypted apps

Checked 2026-11-22 on a Flutter 3.x app (Riverpod, Supabase, flutter_secure_storage, package:crypto). Launch time measured on a mid-range Android phone (release build): from 1.9 to 4.7 s online and about 15 s offline, down to about 1.7 s in every run, which was then the splash minimum.

## Local-first unlock

Typical slow launch: "does this account have a PIN?" and "can the cached key open it?" each fetch the security row from the server. Two round trips before Home, and offline each waits for its timeout.

Open from what the device already keeps, then check the server after Home shows:

1. Read in parallel: the security data saved on this device, the cached key, and the user id that key belongs to.
2. Require all three, and the owner to equal the signed-in user. A key cached for another account must never open this one.
3. Decrypt the stored verification blob with the cached key. Only a match opens Home.
4. Start the server check unawaited (`isPinCurrent`). If it later says the PIN was reset on another device, run the same path as a live reset (drop the key, ask for the PIN). If it fails (offline), stay open.
5. Guard the late answer: skip it when the provider is disposed or a newer build or sign-out has happened since.

Safe only when the server enforces the current key too. Here an RLS insert policy compares the row's key id with a hash of the current salt, so a device on an old key cannot upload while the check is pending, and refused uploads go to the normal retry queue.

Any miss (no local data, no key, wrong owner, decrypt fails, storage throws) falls back to the old server path, so the change can only speed up the normal case.

## Single-flight the security read, keyed by user

Launch, the realtime catch-up and settings screens may all ask for the security row at once. Share one in-flight future, but key it by user id so a sign-out and new sign-in never share or keep an old read:

```dart
(String?, Future<Data?>)? _inFlight;

Future<Data?> read() {
  final userId = currentUserId;
  if (_inFlight case (final owner, final f) when owner == userId) return f;
  final f = _read(userId);
  _inFlight = (userId, f);
  f.whenComplete(() {
    if (identical(_inFlight?.$2, f)) _inFlight = null;
  }).ignore();
  return f;
}
```

Inside `_read`:

- If the user changed during the fetch, return the server data without writing anything locally.
- If the key changed meanwhile (a counter bumped on every key set), re-read the local data until the counter is stable before comparing.

## PBKDF2-HMAC-SHA256 twice as fast in pure Dart

`Hmac(sha256, password).convert(u)` in a loop hashes the padded key (ipad, opad) again every round: 4 compressions per round. Precompute the two states once, then each round costs 2 compressions on reused `Uint32List` buffers:

- Inner state = compress(IV, key XOR ipad), outer state = compress(IV, key XOR opad). Hash the key first when it is longer than 64 bytes.
- U1 can still use package:crypto `Hmac`, since it takes the salt plus the block index.
- From U2 on, U is always 32 bytes. Pad it once to one 64-byte block (0x80, then the bit length 768 for the inner and outer hash), compress from the inner state, then pad that digest and compress from the outer state.
- XOR into the result as you go. Return `Uint8List.sublistView` to avoid a copy.

Measured: 300k rounds went from 663 ms to about 315 ms on an Apple Silicon Mac (AOT). Not measured on phones, expect a similar ratio.

Pin it with vectors made by another implementation, e.g. Python `hashlib.pbkdf2_hmac('sha256', ...)`: RFC 7914 vectors, a password longer than 64 bytes, and edge password lengths (0, 55, 56, 63, 64, 65 bytes). A fuzz run of 280 random cases against hashlib matched.

## Why not cryptography_flutter (checked 2.3.4)

- Native PBKDF2 only on Android. iOS and desktop still run the Dart one.
- The native call runs on the platform main thread.
- Its `dartPluginClass` replaces `Cryptography.instance` for the whole app on registration, so other code using `package:cryptography` (AES-GCM, for example) silently switches backend too. Test that before adopting it.

## Splash minimum and the first screen

Once the unlock no longer waits, the splash sets the launch time. Measure before changing it: log the time since the splash appeared when startup is done, when the first screen is ready, and after its first frame (temporary `print`, which shows in logcat in a release build).

Measured 2026-11-22 on a mid-range Android phone (release build): startup was done at about 170 ms, but the first screen began only after the 1 s minimum and was ready about 150 ms later.

- **Start the auth state behind the splash.** In the bootstrap, read the auth provider (`container.read(authProvider)`) when a session exists, so its async init runs during the minimum. The first screen is then ready as soon as the splash may go. Skip it without a session, so a signed-out start makes no server calls. Keep the provider non-autoDispose, or it is disposed with no listener.
- **Set the minimum to the end of the splash's own animations** (here a 250 ms delay plus a 500 ms fade gives 750 ms), not to a round number. A recording should show the text fully visible before the fade.
- Together, the first screen was ready at about 820 ms instead of about 1150 ms.

## Run read-only checks alongside the catch-up pull

After a reconnect, checks that run one after another after the pull (is this session still accepted, is the PIN still current) delay the rows and the "live again" cue. Measured: 110 to 380 ms each, sometimes 2 s.

- Start a read-only check together with the pull and await its result where it ran before. Make the started future swallow its own errors (return null for "can't tell"), or a pull that throws leaves an unhandled async error.
- Keep any check with side effects after the pull. A PIN check that drops the key and clears local data must not race the pull's writes.
- Test it by holding the pull on a `Completer` and verifying the check was already called. That test fails on the sequential code.
