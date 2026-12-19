---
name: supabase-images-on-r2
description: Move a Supabase app's images (avatars, chat, feedback, uploads) from Supabase Storage to Cloudflare R2 to stop egress from hitting the Free plan, while keeping Postgres RLS as the only source of who may read what. Covers the upload-through-an-Edge-Function design, signed GET links only for names an INVOKER SQL function allows, a registry table instead of storage.objects, server-side cleanup by a pg_cron sweep, create-only PUT for idempotent uploads, R2 token and custom-domain setup, and the errors met on the way. Use when Supabase egress or storage is the limit, when "move images to R2/S3", or when an R2 call from an Edge Function fails with 400 InvalidArgument or 403.
---

# Supabase images on Cloudflare R2

Checked 2026-12-12 with Supabase CLI 2.122.0 (hosted project, Edge Functions on Deno), `aws4fetch` 1.0.20, Cloudflare R2 (S3 API), Flutter client. Built and verified on a phone for avatar and icon uploads and for viewing private images through signed links. Chat, proof and quest uploads were covered by SQL and Deno tests only.

## Why

Supabase Free gives 5 GB egress a month. Images are the first thing to reach it, more so when the app has no disk image cache. R2 has no egress fee. Keep Supabase for auth, database and RLS; keep only the bytes on R2.

## Design that held up

- **R2 key = `<old bucket>/<old path>`** in one public and one private R2 bucket. Paths stored in the database do not change; only public URLs change host.
- **Upload through an Edge Function, not a presigned PUT.** The client sends multipart (`bucket`, `folder`, `image`). The function:
  1. checks the token (`auth.getUser`), size per bucket and the magic bytes (JPEG/PNG only)
  2. names the file itself (`<user>/<folder/><ms>-<random>.<ext>`)
  3. PUTs to R2, then calls a service-role-only SQL function (for example `media_add`) that re-applies the old storage insert rules (own folder, owns the parent row, member of the group) and records the file
  4. removes the R2 file when the database refuses (map 42501 to 403, a rate-limit code to 429, 22023 to 400)
  A presigned PUT lets the client pick content type and size; the function route does not.
- **Registry table** (for example `private.media_files(bucket, name, owner_id, size, created_at, deleting_at)`) replaces every `storage.objects` existence check. No foreign key to the owner, so files of deleted accounts can still be found and swept.
- **Private reads:** the client asks the function for links; the function calls a `SECURITY INVOKER` SQL function with the **caller's own JWT** (anon key + `Authorization: Bearer <token>`), so the caller's RLS decides, and signs GET links (1 hour) only for the names it returns. Cap names per call (100).
- **Public reads:** R2 custom domain on the public bucket, `Cache-Control: public, max-age=31536000, immutable` (a new upload always gets a new name).
- **No client deletes.** A daily `pg_cron` job marks rows unused (`deleting_at`): owner gone from `auth.users`, or older than a day and referenced nowhere. Keep files that a moderation report quotes. When it marked something, it calls the function through `pg_net` with a shared secret from Vault; the function deletes from R2, then removes the rows. Account deletion becomes a plain `delete_account()`.
- **Rows written by other code** (for example a function that already inserts a proof row): add the registry row with an `after insert` trigger, in the same transaction.

## Gotchas met

- **Path traversal:** a name like `u/../v/a.jpg` turns into another key once a URL is built (`new URL()` collapses dot segments). Validate names with a strict regex per bucket in SQL and in the function (`[A-Za-z0-9_-]` segments, one `.jpg`/`.png` extension, uuid first folder), and sign only names SQL returned.
- **Idempotent uploads:** `HEAD` then `PUT` races (a double tap makes both callers "creators", and the loser's cleanup deletes the winner's file). Use one `PUT` with `If-None-Match: *`: R2 answers `412 PreconditionFailed` when the key exists, evaluated atomically (R2 S3 API compatibility page, read 2026-12-12; the 412 path is unit-tested, not yet seen live).
- **Cleanup only after a database refusal:** drop the new file on an RPC error, not on a timeout or network error. The RPC may have committed and the response got lost.
- **Body size:** `Content-Length` can be missing (chunked body), so `req.formData()` would buffer anything. Pipe `req.body` through a `TransformStream` that errors past the limit, then parse with `new Response(stream, { headers: { "Content-Type": ... } }).formData()`.
- **Error bodies:** an R2 error body can echo the access key id. Log the status and the `<Code>` element only.
- **`400 InvalidArgument` "Credential sigv4 header should have at least 5 slash-separated parts, not 1":** the access key secret holds something that is not a key (here: other clipboard text, 117 characters, whitespace inside). Check the format when the config is read: access key id 32 hex digits, secret 64 hex digits, otherwise log and refuse to start.
- **Setting the keys without showing them:** the dashboard's "Click to copy" left other text on the clipboard once. Select the value, copy, and set it only after a format check, so a wrong paste never lands:

  ```sh
  k=$(pbpaste | tr -d '[:space:]'); if printf %s "$k" | grep -Eq '^[0-9a-f]{32}$'; then supabase secrets set --project-ref <ref> R2_ACCESS_KEY_ID="$k" >/dev/null && pbcopy </dev/null && echo ok; else echo "wrong: ${#k} chars"; fi
  ```

  Same with `{64}` for `R2_SECRET_ACCESS_KEY`. The secret is shown once; if it is lost, **Roll** the token (R2 > API Tokens > Actions > Roll) for a new secret.

## Setup steps

- R2 buckets: a role limited to domains (Domain Administrator) cannot create them (Authentication error 10000). Use an account where you can.
- The custom domain must be a zone on the **same Cloudflare account** as the bucket. SSL went from pending to active within minutes.
- Token: **Account API token** (only a Super Administrator of the account can create or see one; a User API token works the same but stops when its owner leaves the organization, so treat it as temporary), Object Read & Write, "Apply to specific buckets only" with just the two buckets. Endpoint `https://<account id>.r2.cloudflarestorage.com`, region `auto`, service `s3`.
- Function secrets: endpoint, key pair, both bucket names, public base URL, a 32+ char hook secret. Vault: the function URL and the same hook secret for `pg_net`. Set `verify_jwt = false` for the function in `config.toml` (the cron call carries no JWT; the function checks tokens itself).
- Deploy without Docker: `supabase functions deploy <names> --project-ref <ref> --use-api`.
- Copy old files: list `storage.objects` with `psql`, download each with the service key from the Storage API, `wrangler r2 object put <bucket>/<old bucket>/<name> --file ... --content-type ... --remote`. Run once before the migration and again right after it.
- Order: push the migration (backfill registry from `storage.objects`, rewrite public URLs), deploy the functions right away, then copy again. Old clients that upload to Storage break; fine only when no released client depends on it.

## Moving the buckets to another Cloudflare account

Done 2026-12-12 (a few files, two buckets, new custom domain on the other account's zone):

1. Create buckets with the **same names** in the new account (names are per account, so both exist at once) and attach the new custom domain there.
2. Copy object by object: `wrangler r2` has no object list command, so take the names from the registry table, then `CLOUDFLARE_ACCOUNT_ID=<old> wrangler r2 object get <bucket>/<key> --file f --remote` and `CLOUDFLARE_ACCOUNT_ID=<new> wrangler r2 object put ... --remote`. Wrangler must be logged in again to see a newly joined account.
3. Switch the function secrets together: endpoint (new account id), key pair (token of the new account), public base URL. A key id and secret from two different tokens give `403 SignatureDoesNotMatch` on PUT; compare the stored secret digests (`supabase secrets list -o json` shows SHA-256 of each value) to find which one is wrong without reading it.
4. Copy again (uploads made during the switch), then a migration for the public base function and the stored public URLs (`'<new base>' || substr(url, length('<old base>') + 1)`).
5. Delete the old side last: `r2 bucket domain remove` (also removes its DNS record), `r2 object delete` each key, `r2 bucket delete` (refuses a non-empty bucket, a useful check). Set `CLOUDFLARE_ACCOUNT_ID=<old>` on every command: the bucket names are the same in both accounts.

Shell gotcha: in zsh, `W="npx wrangler"; $W r2 ...` fails (no word splitting); write the command out.

## Expiring images that some users keep (pins, favorites)

Checked 2026-12-19 (Deno tests, SQL tests, one image on an iOS simulator against R2).

- **A bucket lifecycle rule cannot leave a prefix out.** R2 and S3 rules match by prefix (and S3 by tag) to include objects, never to exclude them. When keys start with the user id, a rule "delete after 7 days" also deletes any `kept/...` copy in the same bucket. Keep the copies that must not expire in a **second bucket with no rule**, reachable with the same token (add it to "Apply to specific buckets only"). Without a lifecycle rule (Supabase Storage, an hourly delete job of your own), a prefix your job skips is enough, but make the bucket a config value so a later move to R2 does not lose the copies.
- **Adding the second bucket (checked 2026-12-20, wrangler 4.176):** `wrangler r2 bucket lifecycle list <bucket>` shows the rules (a new bucket gets only "Default Multipart Abort Rule"); `wrangler r2 bucket create <name> --location apac` with `CLOUDFLARE_ACCOUNT_ID` set when the login sees several accounts. A token limited to specific buckets does not reach the new one: the function gets `403 AccessDenied` on its first list. Edit the token (R2 > API Tokens > Actions > Edit, add the bucket, Update): the key id and secret stay the same, so no secret changes, and it worked at once.
- **Find where the bytes really live before designing.** A project that moved to R2 still lists its old Supabase Storage bucket and the old cleanup cron. Check `supabase secrets list -o json` (the `updated_at` of the `*_S3_*` secrets) and the newest `storage.objects.created_at`: if Storage got nothing after the secrets changed, the bytes are elsewhere.
- **Row first, then bytes, then mark.** The kept row is written first under the account's limits (count and a bytes pool of its own, apart from the expiring quota), with the blob's size. The function then signs a PUT for exactly that size (the size is part of the signature), and once it sees the object it marks the row stored with a new change counter, so other devices fetch the copy. A refused row moves no bytes; an unkeep frees the bytes at once and the copy goes at the account's next keep call or in the cleanup (only copies older than the URL lifetime, so an upload in flight is not deleted).

## Client

- Disk image cache with a stable key for signed links: see [[flutter-network-image-cache]] (`cacheKey` = URL without the query).
- Each upload and each links call is one Edge Function invocation (Free: 500K a month); links calls are batched per screen.

## Not verified yet

- The R2 412 answer to a real duplicate create-only PUT (only the docs and unit tests).
- The sweep on a large backlog (each run deletes at most a few hundred files; the next day continues).
