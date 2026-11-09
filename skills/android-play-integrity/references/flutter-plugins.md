# Flutter plugins for Play Integrity (source read 2026-11-09)

Latest Android library: `com.google.android.play:integrity` 1.6.0 (Google Maven, updated 2025-11-20).

| Plugin | Version, date | Standard API | Notes | Verdict |
|---|---|---|---|---|
| `app_attest` | 0.2.1, 2026-08-03, MIT | Yes, `requestHash` required | Maps every Standard error code to a string code, caches the provider per project number, clears it on `INTEGRITY_TOKEN_PROVIDER_INVALID` (the app re-prepares). Empty manifest, no permissions. Needs Flutter 3.44+, minSdk 21. Ships library 1.4.0. Also wraps iOS App Attest | Recommended |
| `compliance_integrity` | 0.1.0-beta.1, 2026-10-19 | Yes | Pigeon + coroutines, mutex, re-prepares once on provider expiry, library 1.6.0, minSdk 24. Beta, very few users | Backup |
| `app_attest_integrity` | 1.0.0, 2025-08-25 | Yes | Hashes the input itself (SHA-256, base64 no padding), so the server must hash the same way. Retries provider expiry up to 3 times. Library 1.4.0, not updated for over a year | Skip |
| `device_integrity` | 1.0.3, 2026-09-04 | Yes | Pulls in Huawei SafetyDetect and the Huawei Maven repo; errors are class names; no provider-expiry handling | Skip |
| `app_device_integrity` | 1.1.0, 2024-12-11 | No, Classic only | Library 1.3.0 | Skip |

None of them expose Google Play remediation dialogs. If you need them, write a small native channel.

## Using `app_attest`

- Force the newer library by adding `implementation 'com.google.android.play:integrity:1.6.0'` to the app module; Gradle resolves to the highest version. Not build-tested yet.
- Flow: `preparePlayIntegrityTokenProvider(cloudProjectNumber: ...)` once per session when first needed, then `requestStandardPlayIntegrityToken(requestHash: ...)`.
- On a `PlatformException` with code `INTEGRITY_TOKEN_PROVIDER_INVALID`, prepare again and retry once.
- Treat `TOO_MANY_REQUESTS`, `NETWORK_ERROR`, `GOOGLE_SERVER_UNAVAILABLE`, `CLIENT_TRANSIENT_ERROR`, `INTERNAL_ERROR` as retryable with backoff (5s, 10s, 20s). After three failures treat the result as failed.
