---
name: flutter-supabase-apple-sign-in
description: Add "Continue with Apple" to a Flutter app on Supabase Auth, with Apple's sheet on iOS (sign_in_with_apple, ID token plus nonce) and the browser with a loopback redirect on macOS outside the Mac App Store, Windows and Linux. Covers why a Developer ID macOS build cannot use the sheet, the Services ID and its 6-month secret, Hide My Email relay mail, and revoking the Apple token on account delete with a fresh authorization code in an Edge Function (guideline 5.1.1(v), TN3194). Use when adding Apple sign-in or Apple-aware account delete to a Flutter app with Supabase.
---

# Sign in with Apple for Flutter on Supabase

Built 2026-11-18 on Flutter 3.50.0, `sign_in_with_apple` 8.2.0 (needs Dart SDK ^3.12, Flutter >= 3.44), `supabase_flutter` 2.x. Items marked **(not verified)** were not tried with a real Apple ID yet. Pairs with `flutter-supabase-google-sign-in` (same loopback browser flow) and `apple-app-transfer` (Sign in with Apple moves by transfer identifiers).

Placeholders: `<bundle id>`, `<services id>` (for example `<bundle id>.web`), `<project-ref>`, `<team id>`.

## Which way on which platform

| Platform | Way | Why |
|---|---|---|
| iOS | Apple's sheet: `SignInWithApple.getAppleIDCredential`, then `signInWithIdToken(provider: apple, idToken, nonce)` | Native, no secret needed: the client ID is the bundle ID |
| macOS, Mac App Store build | The sheet **(not verified)** | An App Store profile should carry the capability; not tried |
| macOS, Developer ID (zip, notarized) | The browser, as Google on desktops | **Verified 2026-11-18:** `xcodebuild -exportArchive` with `method developer-id` fails with "The Sign In with Apple capability is not available for Developer ID provisioning profiles". Drop `com.apple.developer.applesignin` from the macOS entitlements |
| Windows, Linux | The browser: `getOAuthSignInUrl(provider: OAuthProvider.apple, redirectTo: http://127.0.0.1:<port>/auth, scopes: 'email')`, then `exchangeCodeForSession` | Needs a Services ID and its secret in Supabase |
| Android | Not built here | The same browser flow would work (not verified) |

## Nonce

- Make a random raw nonce, pass `sha256(raw)` as hex to `getAppleIDCredential(nonce:)`, and the raw one to Supabase. Apple puts the hash in the ID token; Supabase hashes the raw one to compare. A new nonce per request.
- Scopes: `[email]` only. Apple sends the email (and name) on the first authorization alone.
- Exceptions: `SignInWithAppleAuthorizationException` with `AuthorizationErrorCode.canceled` is a closed sheet (not an error); other codes fail; `SignInWithAppleNotSupportedException` means not set up.

## Dashboard

1. Apple Developer, Identifiers, the App ID: Sign in with Apple on, as a primary App ID. `com.apple.developer.applesignin = [Default]` in `Runner.entitlements` (iOS). Xcode with `-allowProvisioningUpdates` turns the capability on.
2. Supabase, Auth, Providers, Apple: on, Client IDs `<bundle id>` (enough for iOS).
3. Hide My Email: Apple forwards mail to a relay address only from a registered sender (Services, Sign in with Apple for Email Communication). Without it, an emailed code or a reset never reaches such an account. Apple checks SPF on the address's own domain: a provider that keeps SPF on a bounce subdomain (Resend: `send.<domain>`) shows a red SPF there until the From domain gets a TXT like `v=spf1 include:send.<domain> ~all`; then re-verify (checked 2026-11-18).
4. The browser: a Services ID `<services id>`, configured with the primary App ID, domain `<project-ref>.supabase.co`, return URL `https://<project-ref>.supabase.co/auth/v1/callback`. A Sign in with Apple key (`.p8`, downloads once). In Supabase add `<services id>` to Client IDs as the **first** entry (the browser flow uses the first; the native flow accepts any, per Supabase's Apple guide, read 2026-11-18) and the Secret Key: an ES256 JWT from the key, key ID and team ID, valid 6 months at most. Set a reminder to renew it.

## Account delete: revoke the Apple token

Guideline 5.1.1(v) and TN3194: an app with Sign in with Apple revokes the user's tokens on account delete. Apple's docs say to still delete the account when there is no token. Supabase keeps no Apple token you can revoke (its community answer, read 2026-11-18), so get one at delete time:

1. Client (iOS): at Confirm, call the sheet again and take `credential.authorizationCode`. A new code on every try: a code works once. A closed sheet deletes nothing.
2. Edge Function, after checking the user's JWT:
   - `POST https://appleid.apple.com/auth/token`, form-urlencoded `client_id=<bundle id>`, `client_secret`, `code`, `grant_type=authorization_code`. A 400 with `invalid_grant` is a used or expired code: refuse (403), do not delete.
   - Read the `id_token` from that answer (it came straight from Apple over TLS): check `iss == https://appleid.apple.com` and `aud == <bundle id>`, then that its `sub` is one of the user's Apple identities (`GET /auth/v1/user` with the user's token, `identities[]` with `provider == 'apple'`, `identity_data.sub` or `provider_id`). Another Apple ID: refuse.
   - Delete the user's data, then `POST https://appleid.apple.com/auth/revoke` with `client_id`, `client_secret`, `token` (the refresh token, else the access token), `token_type_hint`. It answers 200 with an empty body, also for a token already revoked. Best effort: a failed revoke still deletes the account.
   - Then delete the auth user.
3. Client secret in the function: ES256 JWT, header `{alg: ES256, kid: <key id>}`, claims `iss=<team id>`, `iat`, `exp` (a few minutes is enough; at most 6 months), `aud=https://appleid.apple.com`, `sub=<bundle id>`. WebCrypto `importKey('pkcs8', ..., {name: 'ECDSA', namedCurve: 'P-256'})` and `sign({name: 'ECDSA', hash: 'SHA-256'})` give the raw r||s signature JWT wants. Accept a PEM with literal `\n` (a secret set on one line). In Deno, type the DER bytes `Uint8Array<ArrayBuffer>` or `importKey` does not type-check.
4. Secrets: `APPLE_TEAM_ID`, `APPLE_KEY_ID`, `APPLE_PRIVATE_KEY="$(cat AuthKey_<key id>.p8)"`. Without them, answer 503 and let the client fall back. An existing APNs key can take Sign in with Apple too (edit the key, configure the primary App ID); it then serves both, so revoking it later stops push as well. To check a key before deploying, exchange a fake code: `invalid_grant` means Apple accepted the client secret, `invalid_client` means the key, key ID, team or client ID is wrong (checked 2026-11-18). Native-only apps leave Supabase's Apple Secret Key empty.
5. Where the sheet is not available (desktops, Android) or the user picks an email code or password, delete as usual and tell the user in one line to remove the app in their Apple ID settings.

The authorization code's lifetime is not stated in the pages read: do not cache it, get it at Confirm. **(not verified)** against Apple with a real Apple ID.

Sources: TN3194 (handling account deletions and revoking tokens), Sign in with Apple REST API "Revoke tokens" and "Generate and validate tokens", "Creating a client secret".
