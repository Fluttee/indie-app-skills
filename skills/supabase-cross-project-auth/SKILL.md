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

What works (verified): REST select and insert with RLS `auth.uid() = user_id`; Realtime `postgres_changes` with RLS; Storage (2026-12-08, storage_client 2.8.1): upload, upsert, download, list, signed URL and delete on a private bucket with RLS on `storage.objects`.

Storage on the data project (verified 2026-12-08, Cloud Free):

- A bucket can be made by SQL: `insert into storage.buckets (id, name, public, file_size_limit) values (...)`
- Policies can check the path (`(storage.foldername(name))[1] = auth.uid()::text`), app tables, and `user_metadata` sent as upload metadata (`FileOptions(metadata: {...})`): a listed device id there stops uploads from unknown devices. Upsert needs an update policy too
- SQL cannot delete files: `delete from storage.objects` (and from `storage.buckets`) raises 42501 from `storage.protect_delete`. The `storage.allow_delete_query` setting only drops the row and leaves the file. Retention and wipes go through the Storage API (list, then remove)
- Right after a delete, one download still returned the old bytes (cache); a fresh read gave 404
- Free plan: 1 GB of files, 50 MB per file (supabase.com, read 2026-12-08)
- Errors (storage_client 2.8.1): the HTTP status is often 400 while the body holds the real one, and `StorageException.statusCode` reads the body. A refusal by RLS is `statusCode` "403" ("row-level security"), a missing object "404" with `error` `not_found` / `NoSuchKey`, a missing bucket "404" "Bucket not found". Map them to the app's own errors in one place
- `list(path:)` returns folders as entries with `id == null` and files with an id; it pages by `limit` and `offset` (sorted by name). Read every page before removing, or the pages move
- Orphan sweep pattern (verified end to end 2026-12-08): the app lists its folder, keeps files older than a margin (the blob is uploaded before its row; a day covers a device offline in between), asks the table which ids still have rows, and removes the rest through the API. Throttle it per run, and only after a run that went through
- A refused upload (a device or key copy missing on the data project) can repair the copies from the identity project and retry once, as for rows: verified after a wipe

Gotchas (verified):

- **Every account of the identity project is `authenticated` on the data project.** RLS by `user_id` keeps them out of each other's rows, but they can write their own. A single-owner data project needs an owner check in every policy: `auth.uid() = <owner>` and `auth.jwt() ->> 'iss' = '<identity issuer>'`
- No `auth.users` row: foreign keys to `auth.users(id)` fail with 23503. Drop them in the data project's schema
- No `auth.sessions` row: a policy that checks the session there is always false. Revoke by deleting an app-level row (a device row) the policies require
- A global sign-out on the identity project does not end the token on the data project; it works until `exp`
- Realtime: insert only after the channel's system message "Subscribed to PostgreSQL". An insert sent right at `SUBSCRIBED` was missed once

Client wiring (supabase-dart 2.16.5, realtime_client 2.13.2, read in their source on 2026-12-08; the past-one-hour run on a device is not checked yet):

- Realtime calls the `accessToken` callback only to connect and join. Heartbeats and rejoins send the token it already has, which expires. Listen to the identity client's `onAuthStateChange` and call `data.realtime.setAuth(token)` on `tokenRefreshed` and `signedIn`
- Close both when the data client is replaced: cancel that listener, then `await data.dispose()`
- supabase_flutter's app lifecycle handling (realtime disconnect and reconnect) covers `Supabase.instance.client` only, not a second `SupabaseClient`

App design that worked when the data project is a per-user choice (built 2026-12-08, unit tested; on devices 2026-12-08, an Android phone and an iOS simulator: send and receive both ways, realtime, a push relayed through the identity project, a device removed can no longer write, a new device signed in by a device link or by password finds the data project, switching back, a key change (rows cleared there, salt copy matches), the account-delete wipe of the data project. Not on devices yet: the identity account delete itself in the same run):

- Never fall back to the identity project while the choice is unknown. Give the repositories a "pending" data source that throws a retryable error for row and device-copy calls and forwards identity-only calls (session, push tokens) to the identity project
- Keep the choice on the device per account, answer from it at once, and re-read the saved copy in the background (start, app shown, after a key change). With nothing kept, read first and retry with backoff. Wait at most a few seconds before starting sync on the pending source, so a first offline start still captures locally
- Copies of identity-project rows that the data project's policies check (devices, key salt): write them at registration, and on a 42501 copy them again from the identity project and retry once, at most once a minute. A changed key salt there must clear the rows, as on the identity project
- A seq cursor kept per account counts the old project's rows: clear it when the data project changes
- A setup screen's connection check: a `security definer` status RPC on the data project (schema version, whether the caller is the owner), granted to `authenticated` only, called on a temporary client with the identity token and disposed after. What Supabase Cloud answers (checked 2026-12-08): wrong publishable key 401 `{"message":"Invalid API key"}` with no `code` (supabase-dart then sets `code` to `'401'`); a token from an issuer not added in Third-Party Auth 401 `PGRST301`; no token (anon) `42501`; RPC not created yet 404 `PGRST202`
- Refuse a secret key on that screen (`sb_secret_...`, or a legacy JWT whose payload has `role: service_role`) before anything is sent
- A copy of the config sealed with a key no device has now (every device changed the key, none kept the config) cannot be opened: say so and let the user set it again, instead of waiting forever
- Delete Account: the data project keeps the rows, and the identity session ends with the account. Read the access token before the delete (refresh it first if it has only a few minutes left), then delete the rows on the data project with it: the token still works there until `exp`. Grant `delete` on every table wiped this way, and run each delete on its own so one refused table does not keep the others (built and unit tested 2026-12-08; the wipe with a live token emptied the tables on a device the same day)
- App extensions (share sheet, keyboard) that write to the data project read a config from the app group: store the user id in it and refuse a config written for another account, as a sign-out may not clear it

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
