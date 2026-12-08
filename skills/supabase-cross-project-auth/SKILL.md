---
name: supabase-cross-project-auth
description: Let one Supabase project accept the users of another Supabase project (a "bring your own Supabase" data plane, a user-owned or per-tenant project) with Third-Party Auth Custom OIDC, or with a same-UUID user. Covers setup, what works (REST, RLS, Realtime), what does not exist on the second project (auth.users, auth.sessions), the owner check every policy needs, revocation, and the supabase-dart/js accessToken client. Use when an app signs in on one Supabase project and must read or write data on another.
---

# Supabase: trust another project's users

Checked on 2026-12-08 against Supabase Cloud (Free plan) with supabase-js 2 and two projects on different accounts. "Identity project" = where users sign in. "Data project" = where the rows live.

## Two ways

| | A: Custom OIDC (trust the identity project's tokens) | B: a user with the same UUID on the data project |
| --- | --- | --- |
| Sign-ins per device | One | Two (second session to refresh and store) |
| Setup on the data project | Paste the Issuer URL, run SQL | Needs the data project's secret key once, to create the user |
| `auth.users` / `auth.sessions` rows there | None | Real rows |
| Revocation | Token valid until it expires (default 1 h) | Sign-out deletes the session row at once |
| Identity project operator can get in | Yes (can issue tokens) | No |

Prefer A when the data is end-to-end encrypted or the identity project is trusted. Use B when the data project's owner must exclude the identity project's operator.

## A: Custom OIDC

Requirements on the identity project (verified):

- It serves `https://<ref>.supabase.co/auth/v1/.well-known/openid-configuration`
- Access tokens are signed asymmetrically with a `kid` (ES256 after the move to JWT signing keys). HS256 (legacy secret) is not accepted by Custom OIDC
- Claims: `iss` `https://<ref>.supabase.co/auth/v1`, `role` `authenticated`, `sub` (a UUID, so `auth.uid()` works), `session_id`

Setup on the data project (Cloud): Authentication, Sign In / Providers, Third-Party Auth, Add provider, Custom OIDC, Issuer URL `https://<identity-ref>.supabase.co/auth/v1`. Offered on the Free plan; billed by third-party MAU (free quota not checked).

Client: a second client with `accessToken`, returning the identity project's current access token (refreshed by the identity client):

```dart
final data = SupabaseClient(dataUrl, dataPublishableKey,
    accessToken: () async => identity.auth.currentSession?.accessToken);
```

`data.auth` throws on such a client: refresh, sign-out and session calls go to the identity client. The callback may be called often and concurrently.

What works (verified): REST select and insert with RLS `auth.uid() = user_id`; Realtime `postgres_changes` with RLS.

Gotchas (verified):

- **Every account of the identity project is `authenticated` on the data project.** RLS by `user_id` keeps them out of each other's rows, but they can write their own. A single-owner data project needs an owner check in every policy: `auth.uid() = <owner>` and `auth.jwt() ->> 'iss' = '<identity issuer>'`
- No `auth.users` row: foreign keys to `auth.users(id)` fail with 23503. Drop them in the data project's schema
- No `auth.sessions` row: a policy that checks the session there is always false. Revoke by deleting an app-level row (a device row) the policies require
- A global sign-out on the identity project does not end the token on the data project; it works until `exp`
- Realtime: insert only after the channel's system message "Subscribed to PostgreSQL". An insert sent right at `SUBSCRIBED` was missed once

Not verified: self-hosted Docker (PostgREST `JWT_JWKS`, Realtime `API_JWT_JWKS` should take the identity project's JWKS; static, so a key rotation needs a manual update).

## B: same-UUID user

- `auth.admin.createUser({ id: <identity uid>, email, password, email_confirm: true })` keeps the given id (verified)
- Sign in to the data project with that email and password: real session, `auth.users` and `auth.sessions` rows; after sign-out the session row is gone (verified)
- Store the data project's credentials sealed with a key only the user's devices hold, never in plain text on the identity project

Recipe (designed, not built yet):

1. Setup screen: the data project's URL, publishable key and secret key. Create the user with the identity uid and email and a random 32-byte password, then drop the secret key: never saved, never sent to the identity project
2. Ask the owner to turn off sign-ups on the data project (Authentication, Sign In / Providers, Allow new users to sign up)
3. Seal `{url, publishable key, email, password}` with the user's own key (for example a PIN-derived key) and keep the sealed blob on the identity project, so a new device gets it after sign-in
4. Each device: sign in to the identity project, unseal, `signInWithPassword` on a second client with its own session storage. App extensions need that session too, refreshed by the app
5. Device removal: end the session on both projects
6. Password lost or leaked: a device that has the config sets a new password with the secret key and seals it again

Cost: two sessions to refresh, two sign-ins that fail on their own, a secret key typed into the app once.

## Testing it

A throwaway script with both projects' secret keys (kept outside the repo): create a test user on the identity project with `admin.createUser`, sign in with the publishable key, call an RPC on the data project that returns `auth.uid()`, `auth.jwt() ->> 'iss'`, and whether `auth.users` / `auth.sessions` have rows; insert, select, subscribe; delete the test users at the end.
