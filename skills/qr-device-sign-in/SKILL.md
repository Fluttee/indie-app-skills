---
name: qr-device-sign-in
description: Design or review a "sign in with another device" flow (a signed-out device shows a QR and a typed code, a signed-in device of the same account allows it), optionally handing over an end-to-end encryption key, on Supabase or any backend with an admin API that can mint a one-time sign-in token. Covers binding the typed code to the new device's one-time public key, an account confirm step on the new device, the one-time claim of the token, rate limiting anonymous starts by client IP behind Supabase Edge Functions, and the key wrap. Use when a user asks to "add QR login", "sign in from my phone", "link a device", "WhatsApp-style device pairing", or "send the encryption key to a new device".
---

# QR device sign-in

Two devices, one account. The **new device** (signed out) makes a one-time key pair and shows a QR plus a short code to type. The **approving device** (signed in, holding the encryption key if any) scans or types it, checks a match number, and allows it. The new device then gets its own session, never a copy of the other device's.

This skill is project-agnostic. Names like `<function>`, `<links table>` and `<LinkScreen>` are placeholders.

## Flow

1. New device: makes an X25519 key pair, calls `start` (anonymous, rate limited). The server stores a row: id, hash of a poll secret, public key, device name, platform, a 2 digit match number, a short expiry (about 2 minutes). It returns id, poll secret, code, match.
2. New device shows the QR (holding id and public key) and the code, and polls with the secret every couple of seconds.
3. Approving device scans (id plus public key) or types the code, calls `lookup` with its session, shows the device name and platform and three numbers to pick the match from. A wrong pick refuses the request for good, so a QR shown by an attacker cannot be guessed through.
4. Approve: optionally wraps the encryption key for the new device's public key, calls `approve`. The server keeps only the wrapped key.
5. New device's next poll: the server **claims** the row atomically (status `claimed`, wrapped key dropped) before it mints the token, so two polls cannot both sign in; if minting fails, put the claim back.
6. New device shows **"Sign in as <full email>?"** with Sign In and Cancel before it uses the token (see below). Sign In exchanges the token for its own session, then uses the key.
7. A scheduled job deletes old rows. Clients never read the table (RLS on, no policy; only the function's service role).

Why not hand over the signed-in device's session: refresh tokens rotate, so two devices on one session sign each other out.

## Bind the typed code to the key (decided 2026-11-06)

A random typed code lets a malicious or compromised server answer `lookup` with its own public key: the approving device then wraps the encryption key for the server. A QR carries the real key, a typed code does not.

- Make the code **from the public key**: the first 40 bits of SHA-256 of the raw 32 key bytes, in Crockford base32 (8 characters, alphabet `0123456789ABCDEFGHJKMNPQRSTVWXYZ`). Read typed `O` as `0`, `I` and `L` as `1`, drop spaces and dashes, on both sides.
- The approving device recomputes the code from the key `lookup` returns and refuses on a mismatch, before wrapping anything. For a QR, compare the returned key with the QR's.
- The code column stays unique: a clash answers 409, and the new device retries with a fresh key pair (a few tries).
- 40 bits means a swapped key with the same code takes about 2^40 tries inside a 2 minute window. Write a shared test vector for both implementations (for example, the code of 32 zero bytes), so a server and a client port cannot drift.

## Confirm the account on the new device (decided 2026-11-06)

Without it, someone can allow your new device from **their** account, and your device then syncs your clipboard, files or notes into it.

- The poll's approved answer includes the account email; the new device shows it in full (masking makes look-alike accounts harder to spot) and waits for Sign In.
- Refuse an approved answer without an email (fail closed), do not show a confirm screen without a name.
- Cancel, or leaving the screen, drops the token. The request is already claimed, so a new code is needed.
- Tell the approving device's user to look at the new device ("Now confirm on <device>.").
- Keep the token only in memory, and separate "server refused the token" (used or expired: new code) from "offline" (keep the token, let Sign In retry).

## Client IP for the rate limit on Supabase Edge Functions (verified live 2026-11-06)

- `x-forwarded-for` from the caller reaches the function **unchanged**: a limit keyed on its first entry is bypassed with made-up values.
- `x-real-ip` holds the real address.
- A client-sent `cf-connecting-ip` is refused by Cloudflare (error 1000), and the header does not reach the function otherwise.
- Order that works: `cf-connecting-ip`, then `x-real-ip`, then the first `x-forwarded-for` entry, then a constant.
- Store an HMAC of the address keyed by a server secret, not the address or a plain hash (an IPv4 hash is reversible by brute force).

## Minting the sign-in token on Supabase

- Auth admin `generate_link` with type `magiclink` sends no email and returns a hashed token; the new device calls `verifyOTP(tokenHash:, type: magiclink)` and gets its own session.
- The function needs `verify_jwt = false` for the anonymous `start` and `poll`; it checks the session itself for `lookup` and `approve`.
- Verified live 2026-11-08 (`supabase_flutter` 2.18): reading `hashed_token` at the top level or under `properties` works, and `verifyOTP(tokenHash:, type: magiclink)` signs the new device in.
- Verified live 2026-11-08: minting the token **voids** a pending email code (OTP) of that user; the code then fails with "Token has expired or is invalid". Each new `generate_link` replaces the last one. Mention it if the app also signs in or confirms with emailed codes.
- Verified live 2026-11-08: `signInWithOtp` to an email with no account sends the Confirm signup template, not Magic Link (with "Confirm email" on). `verifyOTP` type `email` should take both (the server checks the confirmation token first) **(not verified live)**.

## Key wrap

- Ephemeral X25519 on the approving device, HKDF-SHA256 with both public keys as salt and a versioned context plus the request id as info, AES-256-GCM with the request id as AAD. Send base64url of sender public key, nonce, ciphertext and tag.
- The new device checks the unwrapped key against the account's key check data (as the PIN screen would) before using it; a key that does not open is dropped and the PIN is asked.
- A low-order X25519 public key gives an all-zero shared secret, and some libraries throw on it. Derive the wrapping key inside the same `try` as the decrypt, so a bad key in a wrap means "no key", not a crash.

## Bind the key to the QR (decided 2026-11-21)

The key check above does not stop a server that answers with its own wrapped key and its own key check data: the new device then encrypts with a key the server knows. And a typed code proves the public key, not that the user stands at the new device: an attacker can send a link or read a code to the victim ("pick 42 to confirm") and receive the key.

- The new device makes 32 random bytes, the link secret, and puts them only in the QR's URL fragment (never sent to the server). Mix them into the HKDF input key material (shared secret then link secret) and bump the context version.
- The new device unwraps only with its own link secret, so a wrap the server made does not open.
- A typed code carries no secret: it signs in only, and the new device asks for the PIN. An older app's QR without the secret: the same.
- Reverse flow (the signed-in device shows an invite QR): the invite's MAC key is already a secret only the QR carries. Use it as the link secret.
- The "Send Encryption Key" switch on the approving device starts **off**, also for a link opened from a message. The user turns it on for each link.
- Not verified on a device yet: the full scan with the key on, both directions.

## Device link and re-authentication

- Read in the GoTrue source on 2026-11-21 (`verify.go`, not tested live): every `POST /verify` type (`magiclink`, `email`, `signup`, `recovery`) records the amr method `otp`. A session from a device link looks like a fresh email-code sign-in, with a new timestamp.
- So "signed in within N minutes" cannot stand in for a proof on account deletion, email change or similar: anyone at a device left signed in can link a device of their own and get a fresh session. For an account with an email, always ask for a fresh emailed code (or a fresh sign-in with an identity provider whose user the server matches to the account), and count the tries per account (for example 10 in 10 minutes). Keep the recent sign-in path only for accounts with no email, which cannot use a device link.
- The password is no proof either. Read in the GoTrue source on 2026-11-21 (`user.go`, `UserUpdate`, not tested live): with "Secure password change" on, a reauthentication nonce is asked only when the session is over 24 hours old, and the current password only when "Require current password" is on and the user has one. A device-link session is new, so it can set a password of its own choosing and then pass a password check. Verify the code server-side by calling `POST /verify` with the raw code and the account's email: a device link only hands its client a hashed token, so it cannot mint that code.
- The emailed code is only as strong as the email: keep "Secure email change" on (a change confirmed at both addresses), or a session moves the email to one it reads and gets the code there. Reasoned from the setting, not tested live.

## Checklist

- [ ] Typed code derived from the public key, checked on the approving device; shared test vector in both test suites
- [ ] Match number out of three; a wrong pick refuses the request for good
- [ ] Atomic claim before minting the token; claim restored if minting fails
- [ ] Full email confirm on the new device; no email means refuse
- [ ] Key wrap mixes in a secret only the QR carries; a typed code sends no key; key switch off by default
- [ ] Sensitive actions ask for an emailed code, not a password or a recent sign-in, on accounts with an email
- [ ] Anonymous `start` rate limited by `x-real-ip` (Supabase), keyed hash stored
- [ ] Rows expire and are deleted by a job; table unreadable by clients
- [ ] Widget tests: confirm view, Cancel, leaving the screen, offline retry, refused token

## QR opened by the system camera

Put the QR in a link of your own domain (`https://<domain>/l#...`): the phone camera then opens the app through App Links, and without the app a page says where to scan it. Setup and routing: `flutter-app-links-page-host`.
