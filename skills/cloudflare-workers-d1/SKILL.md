---
name: cloudflare-workers-d1
description: Set up and test a Cloudflare Workers + D1 project in TypeScript, keep a multi-tenant D1 database isolated without row-level security, and seal customer secrets so a public-facing Worker can encrypt but not decrypt them. Covers the Vitest integration (renamed package), applying D1 migrations in tests, D1 statement and batch limits, BLOB handling, a tenant-scoped query wrapper, and RSA-OAEP envelope encryption with WebCrypto. Use when the user asks to "scaffold a Worker", "test D1 with vitest", "multi-tenant D1", "store API keys / refresh tokens in D1", "encrypt secrets in a Worker", "add a cron to a Worker", "run a script against D1", "protect a Worker with Cloudflare Access", "set a wrangler secret", or hits vitest-pool-workers deprecation or D1 limit errors.
---

# Cloudflare Workers + D1

Checked 2026-11-22 and 2026-11-23 with wrangler 4.166.0, `@cloudflare/vitest-plugin` 1.9.0, vitest 5.1.1, TypeScript 5.9.3, Node 22. Tests ran locally on Miniflare only; **not yet run against production D1**.

## 1. Testing setup

- `@cloudflare/vitest-pool-workers` is deprecated and renamed to **`@cloudflare/vitest-plugin`** (peer vitest `^4.1.0 || ^5.0.0`). Config uses the `cloudflareTest()` Vite plugin, not `poolOptions`.
- Apply migrations: in `vitest.config.ts` call `readD1Migrations(<dir>)` (Node side), pass the result as a Miniflare binding (`TEST_MIGRATIONS`), and in a setup file call `applyD1Migrations(env.DB, env.TEST_MIGRATIONS)` from `cloudflare:test`. It skips applied migrations, so the setup file may run more than once.
- Import `env` from `cloudflare:workers` (the `env` export of `cloudflare:test` is deprecated). Types: `"types": ["@cloudflare/vitest-plugin/types"]` in the test tsconfig; generate `Env` with `wrangler types`.
- Storage is **shared between tests in one file**: rows from earlier tests are still there. Seed fresh ids per test and filter assertions to them, rather than assuming an empty table.
- npm 10.9 failed (`Cannot read properties of null (reading 'edgesOut')`) installing vitest 4.1.x with the plugin, while resolving an optional `@vitest/browser-playwright` peer; vitest 5.1.1 installed cleanly.
- Workers WebCrypto types differ from DOM: no `RsaHashedKeyAlgorithm`, `generateKey` returns `CryptoKey | CryptoKeyPair` (cast), `TextDecoder` options need `ignoreBOM`.
- **The plugin loads `.dev.vars` into the test `env`** (checked 2026-11-23). A dev-only variable (a dev login bypass, a dev key) is set in every test. Override it per request: `worker.fetch(req, { ...env, DEV_X: undefined })`, and give tests that need operator settings explicit values instead of relying on the file.

## 2. D1 limits that shape code

Source: developers.cloudflare.com/d1/platform/limits (page dated 2026-11-20).

- 100 bound parameters per statement; 100 KB per statement; 30 s per query, and per whole `batch()` call.
- 1,000 queries per Worker invocation on Paid (50 on Free), but **a `batch()` counts as one query** regardless of its statement count. Bulk upsert: one prepared statement, one bind per row, chunks of a few hundred rows per batch.
- Each batch is atomic; separate batches are not. Validate input before the first batch and keep writes idempotent (upsert).
- BLOBs: bind `Uint8Array`; reads return `ArrayBuffer` on Miniflare but **an `Array` of numbers on production D1** (documented). Wrap with `new Uint8Array(x)`, which accepts both.
- Foreign keys are enforced by default.

## 3. Multi-tenant isolation without RLS

- Composite keys: parents get `UNIQUE (account_id, id)`, children reference `(account_id, parent_id)`. The database then refuses a row pointing at another tenant's parent.
- One class per request takes `account_id` from the session in its constructor and binds it as `?1` in every statement; methods never take an account id argument.
- SQLite ignores unused bound parameters, so a query that forgot `account_id = ?1` still runs. Guard in the wrapper: throw if the SQL has no `?1`.
- Updates return `meta.changes === 1` as the "found in this tenant" signal; tests assert `false` for another tenant's id.
- `INSERT ... ON CONFLICT DO NOTHING RETURNING id` returns no row on conflict (works with a partial unique index), so `first()` gives `null`.

## 4. Secrets a public Worker can seal but not open

- Fresh AES-256-GCM data key and 12-byte IV per seal; wrap the data key with **RSA-OAEP-3072, SHA-256** (`wrapKey('raw', ...)`). Workers supports RSA-OAEP encrypt/decrypt/wrap/unwrap (runtime docs table).
- Public Worker imports the SPKI public key with usage `wrapKey` only; the private Worker imports PKCS#8 (`BEGIN PRIVATE KEY`), non-extractable, usage `unwrapKey`. PKCS#1 (`BEGIN RSA PRIVATE KEY`) does not import: convert with `openssl pkey`.
- Additional data binds tenant, row id and kind (see the encrypted-row-binding skill for the layout rules). The row id exists only after insert: create the row without a secret in a pending state, seal with the id, then update. Allow "no secret" in the schema only for pending and revoking states.
- Provider-rotated secrets (OAuth refresh tokens): update with a compare on the old IV so a concurrent reconnect is not overwritten.
- Limit: the public Worker still sees the plaintext during upload. This protects secrets at rest only. Anyone with the public key and database write can plant a forged secret.
- **Not measured:** CPU time of one RSA-3072 unwrap on Workers (Free plan allows 10 ms per invocation).

## 5. Cron (scheduled handler)

- Export `{ fetch: app.fetch, async scheduled(controller, env, ctx) {...} }` as the default export and add `"triggers": { "crons": [...] }` to `wrangler.jsonc`.
- Local run: `wrangler dev --test-scheduled`, then open `http://localhost:8787/__scheduled` (add `--env-file <file>` for extra vars). Checked 2026-11-23 on wrangler 4.166.0.
- Make the job idempotent (upsert) and expire runs stuck in `running`.

### Fitting a sync job into Workers Free

Free limits per invocation (Cloudflare docs, checked 2026-11-20): 10 ms CPU (time waiting on fetch and D1 does not count), 50 external subrequests, 50 D1 queries (a `batch` counts as one), 15 min wall time for cron, 5 cron triggers per account. D1 Free: 5M rows read and 100k rows written per day.

Pattern used (implemented and unit tested 2026-11-23; CPU on the real edge **not measured yet**):

- Cron every 10 minutes (`*/10 * * * *`), **one task per run**: either a shared job (exchange rates) in fixed slots, or the single most-waiting tenant connection. 144 runs a day, so with a 6-hour cadence about 35 connections fit; past that each one just updates less often.
- Decide the shared-job slot from `controller.scheduledTime`, not `Date.now()`: a run that starts late still takes its slot.
- Pick the connection by `last_attempt_at` (never tried first, then oldest), not by last success, and **write `last_attempt_at` before doing the work**. A CPU kill cannot be caught, so a failing or killed connection must not keep the head of the queue. Allow a few minutes of slack in the "due" check, cron runs drift.
- Clear `last_attempt_at` when the tenant adds a source or reconnects, so they do not wait a whole cadence for first data.
- Keep schedule state in columns on the connection row (`last_attempt_at`, `last_full_sync_at`), not by querying the run log: scanning a growing log every 10 minutes burns the rows-read quota.
- A CPU or time kill leaves the run row in `running`. The next run for that connection marks it dead and sets the connection to `error` with a plain message, so the UI can say the source is not updating.
- Wrap the adapter's `fetch` with a counter that rejects (make the wrapper `async`) before the 50 subrequest limit. For APIs that need one request per day (per-day metrics endpoints), cut the date range so `days x targets` fits the budget with room for 429 retries, and let the next run continue from the newest stored day.
- Show staleness in the product (source in error, needs reconnect, or no success for 24 h): silent failures are the main risk of this design.
- How to measure after deploy: `wrangler tail --format json` and look for `"outcome": "exceededCpu"`; the Worker's Metrics tab has a CPU time chart (whether it shows on Free: **not verified**). Paid ($5/month, checked 2026-11-20) removes the 10 ms limit without code changes.

## 6. Operator scripts that reuse Worker code

- Run a Node script with `tsx` that imports the Worker's own modules and gets bindings from `getPlatformProxy()` (exported by `wrangler`). Same query wrapper and crypto as production, no hand-written SQL. Call `proxy.dispose()` in `finally`, and throw a typed error instead of `process.exit` so it runs.
- Local D1 by default. For production, add a wrangler env (e.g. `admin`) whose D1 binding has `"remote": true` and pass `getPlatformProxy({ environment: 'admin' })`. Never deploy that env. Checked locally (seal in the script, open in a local cron run) on 2026-11-23; the remote path is **not verified** yet.
- Build `env` from named keys only (the binding from `proxy.env`, each setting from the shell or the vars file), so the shell cannot replace a binding.
- Wrangler reads `.dev.vars.<env>` for a named env. Keep production settings for the script (OAuth client, key version) there. If that file is missing, wrangler is said to fall back to the dev `.dev.vars` (**not verified**): when it is missing, ignore file values in production mode.
- Secrets: read from a hidden prompt, stdin or a file, never argv. For production sealing, require the production public key file explicitly; never fall back to the dev key in `.dev.vars`.
- Get every secret and validate every key **before** the first insert, so a cancelled prompt leaves no half-made rows. D1 calls from the script are not one transaction: pre-check unique keys (including rows in a revoking state) and print the recovery command if a later write fails.
- Typecheck: a separate `scripts/tsconfig.json` with `lib: ["es2023"]`, `types: ["node"]`, and include `worker-configuration.d.ts`. Mixing Node and Workers types in one project conflicts.

## 7. Sign-in with Cloudflare Access

Checked 2026-11-23 with jose 6.2.15, tests with a local key set and a stubbed certs `fetch` through the Worker (**not run on the edge**).

- Access forwards a signed JWT in the `Cf-Access-Jwt-Assertion` header. Verify it in the Worker anyway, so a request that skips Access (`*.workers.dev`, a wrong route) gets nothing: `jwtVerify(token, createRemoteJWKSet(new URL(`${team}/cdn-cgi/access/certs`)), { issuer: team, audience: AUD, algorithms: ['RS256'] })`.
- Validate the team domain against `^https://[a-z0-9-]+\.cloudflareaccess\.com$` so env cannot point the key URL elsewhere. Cache the key set per isolate.
- Map the `email` claim to a user row (`COLLATE NOCASE`) and check the account is active on every request, so removing the row takes effect before the token expires.
- Service tokens carry `common_name`, no email: they cannot map to a user. A future mobile app needs its own per-user token.
- Restrict the Access login methods to ones with verified emails (One-time PIN, Google, GitHub); the JWT has no `email_verified` claim.
- Allow a dev bypass only on `localhost` **and** only when Access is not configured. Log the jose error `code` on refusal, never the token.
- Access turned on from the Worker's own **Access** tab (dashboard, Workers, the Worker, Access) is a "Worker Access" policy, not an app you can list in Zero Trust (that list may ask for a plan first). To move to your own sign-in: "Manage access", scope **Previews only**: production becomes public, preview URLs keep Access (checked 2026-11-23). Switch only after your own sign-in works, then delete the Access env vars.

## 8. Setting secrets safely

Checked 2026-11-23 with wrangler 4.166.0.

- With any `env` block in `wrangler.jsonc`, pass `--env=""` for the top level, and keep it empty: a value typed there is read as an environment name, the command fails, and the value lands in the wrangler log under `~/Library/Preferences/.wrangler/logs/` (macOS). Delete that log and rotate the secret.
- Safest: run `npx wrangler secret put NAME --env=""` in a real terminal and paste at the hidden prompt. `pbpaste | wrangler secret put` works too, but copying the command itself replaces the clipboard, and wrangler then stores the command text and still prints Success. A later `invalid_client` from Google is the sign.
- Google OAuth client secrets are shown only at creation; later you can only "Add secret" and disable or delete the old one, so rotating costs no downtime.
