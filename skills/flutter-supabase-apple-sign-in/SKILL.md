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

Guideline 5.1.1(v) and TN3194: an app with Sign in with Apple revokes the user's tokens on account delete. TN3194 also says to still delete the account when no token can be had. Supabase keeps no Apple token you can revoke (its community answer, read 2026-11-18), so get one at delete time. Apple's "Generate and validate tokens" page (read 2026-11-30): the authorization code is single use and valid five minutes, and the token answer has a `refresh_token`.

1. Client (iOS), when the user has an Apple identity (`identities[].provider == 'apple'` or `app_metadata.providers` has `apple`):
   - At Confirm, call the sheet again (no scope, no nonce) and send `credential.authorizationCode` with the delete call. A code works once, so a new one on every try.
   - The code from an Apple sign-in in the last ~4 minutes is unused (Supabase only takes the ID token): keep it in memory, drop it on sign-out, and use it once instead, so "sign in again, then delete" does not open the sheet twice. Inject the clock to test it.
   - A closed sheet deletes nothing: let the delete method return `false` and stop. Another sheet error: delete without a code (the server's sign-in age check decides, the token stays).
2. Edge Function, after checking the user's JWT:
   - `POST https://appleid.apple.com/auth/token`, form-urlencoded `client_id=<bundle id>`, `client_secret`, `code`, `grant_type=authorization_code`.
   - A 4xx (`invalid_grant`: used, expired or another client's code; `invalid_client`: the key, key ID, team or client ID is wrong) or a key that does not load: log it and go on without a token. A retry would not help, and the user must still be able to delete. A 5xx, a 429 or a network error: answer 502 so the client can retry.
   - Read the `id_token` from that answer (it came straight from Apple over TLS): check `iss == https://appleid.apple.com` and `aud == <bundle id>`, then that its `sub` is one of the user's Apple identities. From `GET /auth/v1/user` with the user's token, `identities[]` with `provider == 'apple'`: the Apple `sub` is in `id` (and `identity_data.sub`); `identity_id` is Supabase's own uuid (gotrue-dart `UserIdentity.fromMap`, checked 2026-11-30). With manual identity linking (`enable_manual_linking`) on, review what a linked identity proves before trusting it.
   - A matching `sub` is proof of a sign-in a moment ago: let it stand for the "signed in recently" check, so an Apple user is not sent to sign in again. Without a token, or with another Apple ID, revoke nothing and apply the usual age check.
   - Delete the user's data and the auth user, then `POST https://appleid.apple.com/auth/revoke` with `client_id`, `client_secret`, `token` (the refresh token, else the access token), `token_type_hint`. After the delete, so a failed delete keeps a working Apple sign-in. It answers 200 with an empty body, also for a token already revoked. Best effort: a failed revoke does not fail the delete.
3. Client secret in the function: ES256 JWT, header `{alg: ES256, kid: <key id>}`, claims `iss=<team id>`, `iat`, `exp` (a few minutes is enough; at most 6 months), `aud=https://appleid.apple.com`, `sub=<bundle id>`. WebCrypto `importKey('pkcs8', ..., {name: 'ECDSA', namedCurve: 'P-256'})` and `sign({name: 'ECDSA', hash: 'SHA-256'})` give the raw r||s signature JWT wants, so no JWT package is needed. Accept a PEM with literal `\n` (a secret set on one line). In Deno, type the DER bytes `Uint8Array<ArrayBuffer>` or `importKey` does not type-check. If another function already signs JWTs (an FCM service account), share the base64url and PEM helpers.
4. Secrets: `APPLE_TEAM_ID`, `APPLE_KEY_ID`, `APPLE_BUNDLE_ID`, `APPLE_PRIVATE_KEY="$(cat AuthKey_<key id>.p8)"`, as function secrets only, never in the app's config. Without them, log and ignore the code: the delete goes on with the age check. An existing APNs key can take Sign in with Apple too (edit the key, configure the primary App ID); it then serves both, so revoking it later stops push as well. To check a key before deploying, exchange a fake code: `invalid_grant` means Apple accepted the client secret, `invalid_client` means the key, key ID, team or client ID is wrong (checked 2026-11-18). Native-only apps leave Supabase's Apple Secret Key empty.
5. Where the sheet is not available (desktops, Android) or the user picks an email code or password, delete as usual and tell the user in one line to remove the app in their Apple ID settings.

Unit tests only (fake Apple and fake fetch), built 2026-11-30: **(not verified)** against Apple with a real Apple ID.

Sources: TN3194 (handling account deletions and revoking tokens), Sign in with Apple REST API "Revoke tokens" and "Generate and validate tokens", "Creating a client secret".
