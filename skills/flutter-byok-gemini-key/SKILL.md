---
name: flutter-byok-gemini-key
description: Let users bring their own Gemini API key (BYOK) in a Flutter app, so the app needs no backend for AI calls. Covers storing the key with flutter_secure_storage and why to turn off Android backup, checking a key with a cheap Gemini call, mapping Gemini HTTP errors to user messages with a "Set key" action, a debug-only `.env` fallback, a one-time upload consent, what the Gemini API terms say about data use, age and end-user apps, and the `win32` version conflict between Flutter plugins. Use when the user asks for "bring your own key", "user pastes their API key", "BYOK", "ship a Gemini app without a backend", or "store an API key on the device".
---

# Flutter BYOK for the Gemini API

Checked 2026-11-16 with Flutter 3.50.0 / Dart 3.14, `flutter_secure_storage` 10.3.4, `http` 1.x, `url_launcher` 6.3.3 and `package_info_plus` 9.0.1. A release build ran on an Android 13 phone: the upload consent and the "Set key" action with no key saved. Key checks and the error mapping were tested with unit and widget tests and with real HTTP status codes. **A successful image generation was not seen: the test key had no image quota (429).**

## Why BYOK

A key passed with `--dart-define` (or any key in the binary) can be extracted. Without BYOK the app needs a backend to hold the key. With BYOK each user pays Google for their own usage, and the key never leaves the device except to Google.

## 1. Storage

- `flutter_secure_storage` on Android encrypts with a Keystore key (AES-GCM, with the AES key wrapped by RSA OAEP in the Keystore). iOS uses the Keychain.
- Set `android:allowBackup="false"` in the manifest. The package README advises it: a restored backup holds data encrypted with a Keystore key that does not exist on the new device, so reads fail.
- Trim the key before saving. Treat an empty stored value as no key.
- Tests: `FlutterSecureStorage.setMockInitialValues({})` gives an in-memory store. Any widget test that builds a screen reading the key needs it.

## 2. Check a key before saving

- `GET https://generativelanguage.googleapis.com/v1beta/models?pageSize=1` with the header `x-goog-api-key: <key>`. Send the key in the header, not in the `?key=` query, so it stays out of URL logs.
- 200 means valid. 400 (`API_KEY_INVALID`, also for an expired key), 401 and 403 mean the key cannot be used. Anything else: "couldn't check, try again".
- Map timeouts, `IOException` (which includes `SocketException` and `HandshakeException`) and `http.ClientException` to "no connection".
- **A valid key can still fail on image models:** a free-tier key got 429 with an image quota of 0 (November 2026). Tell the user that image models need billing on.

## 3. Errors on the real call

| Status | Meaning | Message idea | Offer "Set key" |
| --- | --- | --- | --- |
| no key saved | | "Add your API key." | yes |
| 400 with `API_KEY_INVALID` in the body | wrong or expired key | "Your API key isn't valid." | yes |
| 400 without it | bad request | generic | no |
| 401 | | "Your API key isn't valid." | yes |
| 403 | API disabled, key restricted, region blocked | "This key can't use this model." | yes |
| 429 | free tier with no quota, or a rate limit | "Key quota used up. Check billing or try later." | yes |
| other | | generic | no |

- Carry a `needsKeyFix` flag on the exception into the UI state, and show a SnackBar action that opens the key screen. See `flutter-snackbar-actions` for the stale-context trap.
- Never log the key. Logging the status code and the error body is safe: Google's error body does not echo the key.

## 4. Debug fallback

Debug builds may fall back to a key from `--dart-define-from-file=.env` when none is saved (`kDebugMode && Env.key.isNotEmpty`). Release builds must never read it, and the release build command must not pass `.env`.

## 5. Consent and policy

- Ask once before the first upload ("Your photo is sent to Google Gemini to translate. Don't send private info.") and store the answer. If saving the answer fails, continue anyway: the user agreed this time.
- Gemini API Additional Terms of Service (page effective 2026-03-23, read 2026-11-16):
  - Unpaid (free) services: Google uses submitted content and responses to improve its products, and human reviewers may read them. Google says not to submit sensitive or personal information.
  - Paid services: not used to improve products. Logged for a limited time to detect abuse (no number of days given).
  - Users must be 18 or older. Apps made for users in the EEA, Switzerland or the UK may use only paid services.
  - The terms say the API is "for developers building with Google AI models for professional or business purposes, not for consumer use". With BYOK each user creates their own key, but this is a gray area: say in the app's Terms that users must follow Google's terms.
- Put the free versus paid data use, the 18+ age and the key storage in the Privacy Policy.

## 6. Package versions

`flutter_secure_storage` 11.x and `package_info_plus` 10.x need `win32` ^6, while `share_plus` 12 needs `win32` ^5, so `pub get` fails to resolve. Use `flutter_secure_storage` 10.x and `package_info_plus` 9.x, or upgrade `share_plus` once a release allows `win32` 6 (not checked).

## 7. Links

`launchUrl(url, mode: LaunchMode.externalApplication)` needs no `<queries>` entry on Android 11+. `<queries>` is only for `canLaunchUrl` (url_launcher README). Read the `ScaffoldMessenger` before the `await`, catch exceptions, and show "Couldn't open the link." when it returns false or throws.

## Not verified yet

- A successful image response with a billed key.
- How the Play review treats an app that does nothing without the user's own key. A demo mode with bundled samples may help reviewers.
