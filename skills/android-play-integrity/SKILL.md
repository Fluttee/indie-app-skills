---
name: android-play-integrity
description: Add Google Play Integrity (Standard API) to an Android or Flutter app with server-side verification, for example in a Supabase Edge Function or another serverless backend. Covers choosing a Flutter plugin, the prepare/request flow and provider expiry, requestHash binding, decoding tokens with a service account, the 10,000 per day quota and when to call the API, a tiered verdict policy, optional labels, device recall for repeat-account abuse, and Play Console setup. Use when a user asks "how do I block emulators / rooted phones", "add Play Integrity", "verify the device on the server", "why are verdicts empty", "will we hit the Play Integrity quota", or "how do I stop one person making many accounts on one phone".
---

# Android Play Integrity (Standard API)

Play Integrity tells your server whether a request comes from your genuine app, installed from Google Play, on a device that passed Android's integrity checks. It is one signal in an anti-abuse strategy, not a gate on its own.

Checked against the Android developer docs and the Play Integrity discovery API (revision 20261106) on 2026-11-09. Library and plugin versions are as of that date.

## Activation triggers

- "Block emulators / rooted devices", "add Play Integrity", "SafetyNet replacement".
- "Verify the integrity token on the server / in an Edge Function".
- "Verdict is empty / UNEVALUATED", "INTEGRITY_TOKEN_PROVIDER_INVALID", "TOO_MANY_REQUESTS".
- "Will we run out of Play Integrity quota".
- "One user creates many accounts on the same phone to farm sign-up rewards".

Not for: iOS App Attest or DeviceCheck, Firebase App Check setup (it wraps Play Integrity but has its own console flow), or license checks for paid apps only.

## Key facts (verified 2026-11-09)

- **Standard vs Classic.** Use Standard for frequent checks: `prepareIntegrityToken(cloudProjectNumber)` warms up a provider (a few seconds, most under 10s, at most 5 prepares per minute per app instance), then `provider.request(requestHash)` is fast and can repeat. Classic is for rare, high-value actions.
- **Provider expiry.** A request can fail with `INTEGRITY_TOKEN_PROVIDER_INVALID`. Prepare again and retry once.
- **requestHash.** Any string up to 500 bytes. Hash the request content plus a server nonce, then compare with `requestDetails.requestHash` on the server.
- **Decode on Google's server only** for Standard tokens: `POST https://playintegrity.googleapis.com/v1/{packageName}:decodeIntegrityToken` with an OAuth token from a service account in the **linked** Cloud project, scope `https://www.googleapis.com/auth/playintegrity`.
- **Replay protection is automatic.** Decoding the same token twice returns cleared verdicts (empty device labels, app and licensing `UNEVALUATED`).
- **Quota per Cloud project per day:** 10,000 token requests (Classic requests **plus Standard prepares**) and 10,000 decodes. Increases need the app on Google Play and can take a week.
- **Default verdicts:** `requestDetails`, `appIntegrity.appRecognitionVerdict` (`PLAY_RECOGNIZED`, `UNRECOGNIZED_VERSION`, `UNEVALUATED`), `deviceIntegrity.deviceRecognitionVerdict` (`MEETS_DEVICE_INTEGRITY`), `accountDetails.appLicensingVerdict` (`LICENSED`, `UNLICENSED`, `UNEVALUATED`).
- **Optional (enable in Play Console, effective immediately):** `MEETS_BASIC_INTEGRITY`, `MEETS_STRONG_INTEGRITY`, device attributes (`sdkVersion`), recent device activity (`LEVEL_1` to `LEVEL_4`), app access risk (capturing, overlay, controlling apps), Play Protect verdict. Optional labels are only returned when the app is licensed.
- **Android 13+ labels (since May 2025, checked 2026-11-10 on [Improved verdicts](https://developer.android.com/google/play/integrity/improvements)):** `MEETS_DEVICE_INTEGRITY` needs a locked bootloader, a certified factory image and a hardware-backed verified boot. An unlocked bootloader or custom ROM gets only `MEETS_BASIC_INTEGRITY`, and so can a rooted device with key attestation. Seen on a real phone from Play: BASIC only. So if the policy demands DEVICE, some real users are blocked; decide up front what BASIC still unlocks.
- **Device recall (beta, needs an interest form):** three custom bits per device that survive reinstall and factory reset. Written with `POST .../v1/{packageName}/deviceRecall:write` and a verified token up to 14 days old. Does not count against the token quota but has its own rate limits.
- **Play Console path:** app > Protected with Play > Play Integrity API > Get started > Link Cloud project (enables the API on that project).

## Workflow

1. **Pick the client plugin.** See [references/flutter-plugins.md](references/flutter-plugins.md). Prefer an existing plugin. Write a MethodChannel only if you need something no plugin has (for example Google Play remediation dialogs).
2. **Budget the quota before writing code.** Do not prepare on every app start: with 3 opens per user per day, 10,000 prepares cover only about 3,300 daily users. Prepare just before you need a token and keep the provider for the session. Check once per device at registration and once per device per day (or per high-value action), and let other requests ride on that result for a grace window (for example 48 hours).
3. **Bind the token.** `requestHash = base64url(SHA-256(userId | installId | day | serverNonce))`. The server rebuilds it, and checks `requestPackageName` and that `timestampMillis` is recent.
4. **Decode on the server.** See [references/server-decode.md](references/server-decode.md).
5. **Apply a tiered policy,** not one threshold:

   | Verdict | Action |
   |---|---|
   | Wrong package, hash or stale timestamp | Reject the request |
   | `UNRECOGNIZED_VERSION` or `UNLICENSED` | Ask the user to install from Google Play |
   | No device label | Block the protected feature (emulator, rooted, uncertified) |
   | Only `MEETS_BASIC_INTEGRITY` | Allow, flag, keep out of the highest-trust roles |
   | `MEETS_DEVICE_INTEGRITY` or better | Normal |
   | Activity `LEVEL_3` / `LEVEL_4`, controlling apps present | Flag for review |
   | Transient error or `UNEVALUATED` | Retry 5s, 10s, 20s; then keep the last good result if still inside the grace window |

6. **Ship in observe mode first.** Log verdicts without enforcing, measure how many real users land in each tier, then turn on blocking. Google recommends this.
7. **Store labels, not tokens.** Keep the label list, recognition, licensing, activity level and check time on the device row.
8. **Repeat accounts on one device.** An install ID resets on reinstall. Use device recall: set one bit when a device has claimed a one-time reward, read it on the next account. Without device recall, a hashed `ANDROID_ID` survives reinstall but not factory reset; see `reward-points-abuse-guards` for that, a claims table that survives account deletion, and Play's rules on rewards.

## Testing

A build from `flutter run` or a sideloaded APK is not recognized by Play. Test from the Internal testing track. Expected results:
- Real phone from Play: `PLAY_RECOGNIZED`, `LICENSED`, `MEETS_DEVICE_INTEGRITY`.
- Debug build: `UNRECOGNIZED_VERSION` or `UNEVALUATED`.
- Emulator with Play: no label or only BASIC.
- Same token decoded twice: second result cleared.

Not verified yet: Play Console fixed test responses for license testers, real prepare and request latency on mid-range phones, and the `jose` approach on Supabase Edge Runtime.
