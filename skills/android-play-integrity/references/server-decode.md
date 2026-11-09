# Decoding Standard tokens on a serverless backend

## Auth options for Deno or Node (checked 2026-11-09)

| Option | Package | Notes |
|---|---|---|
| Sign the service-account JWT yourself | `jose` 6.2.16, no dependencies | Sign an RS256 JWT (`iss` = client email, `scope` = playintegrity, `aud` = `https://oauth2.googleapis.com/token`, `exp` <= 1h), exchange it at the token endpoint with `grant_type=urn:ietf:params:oauth:grant-type:jwt-bearer`, cache the access token in memory until shortly before expiry. Lightest. Recommended. Not yet run on Supabase Edge Runtime |
| Google auth library | `google-auth-library` 11.3.3, 6 dependencies | Import with `npm:` in Deno. Handles caching. Heavier cold start |
| Generated client | `@googleapis/playintegrity` 28.1.0 | Typed calls, still needs an auth library |

Keep the service-account key in the platform's secret store. Never ship it in the app.

## Request

```
POST https://playintegrity.googleapis.com/v1/{packageName}:decodeIntegrityToken
Authorization: Bearer {accessToken}
{ "integrityToken": "{token}" }
```

The discovery document names the field `integrityToken`; the docs page shows `integrity_token`, which the JSON mapping also accepts.

The response holds `tokenPayloadExternal` with `requestDetails`, `appIntegrity`, `deviceIntegrity`, `accountDetails` and any optional sections enabled in Play Console.

## Checks, in order

1. `requestDetails.requestPackageName` equals your package.
2. `requestDetails.requestHash` equals the hash you rebuild from the user, device, day and nonce.
3. `requestDetails.timestampMillis` is recent (a few minutes).
4. `appIntegrity.appRecognitionVerdict == PLAY_RECOGNIZED`.
5. `accountDetails.appLicensingVerdict == LICENSED`.
6. Read `deviceIntegrity.deviceRecognitionVerdict` labels and optional fields, then apply the tiered policy.

Every decode counts against the 10,000 per day decode quota. Set a quota alert in Google Cloud Console (for example at 70%).

## Device recall write (beta)

```
POST https://playintegrity.googleapis.com/v1/{packageName}/deviceRecall:write
{ "integrityToken": "{verifiedToken}", "newValues": { "bitFirst": true, "bitSecond": false, "bitThird": false } }
```

All three bits are required in `newValues`. The token must already have been verified and be at most 14 days old. Writing with a token whose device recall is `UNEVALUATED` (for example unlicensed) fails.
