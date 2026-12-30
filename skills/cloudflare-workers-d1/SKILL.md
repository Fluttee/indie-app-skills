---
name: cloudflare-workers-d1
description: Set up and test a Cloudflare Workers + D1 project in TypeScript, keep a multi-tenant D1 database isolated without row-level security, and seal customer secrets so a public-facing Worker can encrypt but not decrypt them. Covers the Vitest integration (renamed package), applying D1 migrations in tests, D1 statement and batch limits, BLOB handling, a tenant-scoped query wrapper, and RSA-OAEP envelope encryption with WebCrypto. Use when the user asks to "scaffold a Worker", "test D1 with vitest", "multi-tenant D1", "store API keys / refresh tokens in D1", "encrypt secrets in a Worker", "add a cron to a Worker", "run a script against D1", "protect a Worker with Cloudflare Access", "set a wrangler secret", "sessions expire while in use", "renew a session cookie", "delete files from R2", "stop storing a file type", "deploy on every push to main", "set up Workers Builds", or hits vitest-pool-workers deprecation or D1 limit errors.
---

# Cloudflare Workers + D1

Checked 2026-11-22 and 2026-11-23 with wrangler 4.166.0, `@cloudflare/vitest-plugin` 1.9.0, vitest 5.1.1, TypeScript 5.9.3, Node 22. Tests ran locally on Miniflare; the cron, page cache and history pattern in section 5 also ran on production D1 (Free) on 2026-11-23. Items marked **not verified** were not.

## 1. Testing setup

- `@cloudflare/vitest-pool-workers` is deprecated and renamed to **`@cloudflare/vitest-plugin`** (peer vitest `^4.1.0 || ^5.0.0`). Config uses the `cloudflareTest()` Vite plugin, not `poolOptions`.
- Apply migrations: in `vitest.config.ts` call `readD1Migrations(<dir>)` (Node side), pass the result as a Miniflare binding (`TEST_MIGRATIONS`), and in a setup file call `applyD1Migrations(env.DB, env.TEST_MIGRATIONS)` from `cloudflare:test`. It skips applied migrations, so the setup file may run more than once.
- Dropping a column on production: deploy the code that no longer reads it first, then apply the migration (the usual "migrate, then deploy" breaks the running build). Wait a few minutes in between. On 2026-12-18 the old version still served requests in the same minute as the new one (GraphQL `workersInvocationsAdaptive` by `scriptVersion`). One page that had read the column returned 500 right after the migration, then 200 on reload. That the old version served that 500 is **not verified**. SQLite needs any index on the column dropped first (`DROP INDEX`, then `ALTER TABLE ... DROP COLUMN`); D1 ran it in 3 ms on a small table.
- Import `env` from `cloudflare:workers` (the `env` export of `cloudflare:test` is deprecated). Types: `"types": ["@cloudflare/vitest-plugin/types"]` in the test tsconfig; generate `Env` with `wrangler types`.
- Storage is **shared between tests in one file**: rows from earlier tests are still there. Seed fresh ids per test and filter assertions to them, rather than assuming an empty table.
- npm 10.9 failed (`Cannot read properties of null (reading 'edgesOut')`) installing vitest 4.1.x with the plugin, while resolving an optional `@vitest/browser-playwright` peer. On 2026-12-01 a **fresh** install (no `package-lock.json`) of vitest 5.1.1 + plugin 1.9.0 + wrangler 4.166.0 failed the same way (npm 10.9.9, Node 22). Workaround that worked: copy a `package-lock.json` from a project with the same versions, then `npm install` (it prunes packages the new `package.json` does not list). Commit the lock file so later installs skip the failing resolution.
- Workers WebCrypto types differ from DOM: no `RsaHashedKeyAlgorithm`, `generateKey` returns `CryptoKey | CryptoKeyPair` (cast), `TextDecoder` options need `ignoreBOM`.
- `vi.mock` of a module did not take effect inside the Worker's module graph when the test called `worker.fetch` (checked 2026-11-24). Reach side effects through a dev branch or an injected binding instead.
- `waitUntil` imported from `cloudflare:workers` (no `ctx` needed) works in tests; the work finishes after `fetch` returns, so poll with `vi.waitFor` (checked 2026-11-24).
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
- `meta.changes` also counts rows written by triggers (local workerd 1.20261119 via the Vitest pool, checked 2026-11-23; production D1 **not verified**). A `DELETE` that fires one trigger reports 2. On tables with triggers, count rows with `RETURNING id` and `results.length` (works inside `batch()` too).
- `INSERT ... ON CONFLICT DO NOTHING RETURNING id` returns no row on conflict (works with a partial unique index), so `first()` gives `null`.
- Write an audit row only when the change happened, in the same `batch()` (one transaction): put `INSERT INTO <audit> (...) SELECT ... WHERE changes() = 1` right after the change. SQL `changes()` counts only the previous statement's own rows, not trigger or foreign-key cascade writes, unlike `meta.changes` (local workerd via the Vitest pool, checked 2026-11-24; production D1 **not verified**). After that insert, `changes()` is 1 only if the audit row went in, so a third statement can chain on it (e.g. bump a version only when something changed).
- Delete a large tenant subtree (a disconnected source with its daily rows) in steps, not one cascade: hide it from pages first (filter it in the read queries and bump the page version once), then a cron step deletes at most N rows (`DELETE ... WHERE (pk cols) IN (SELECT pk cols ... LIMIT N)` on a `WITHOUT ROWID` table), then the parent rows last. Each statement re-checks the parent is still marked for removal. Once rows are hidden, a per-row "bump version on delete" trigger only doubles the written rows; drop it. Size N by the daily written-rows quota and how often the step runs (implemented and tested 2026-11-24, production run **not measured**).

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
- Freeing the dev port after stopping `wrangler dev`: `lsof -ti :8787` also lists clients still connected to it, such as a browser's network process. Kill only the listener: `lsof -ti tcp:8787 -sTCP:LISTEN`, and check the command with `ps -p <pid>` first (macOS, 2026-12-23).
- Make the job idempotent (upsert) and expire runs stuck in `running`.

### Fitting a sync job into Workers Free

Free limits per invocation (Cloudflare docs, checked 2026-11-20): 10 ms CPU (time waiting on fetch and D1 does not count), 50 external subrequests, 50 D1 queries (a `batch` counts as one), 15 min wall time for cron, 5 cron triggers per account. D1 Free: 5M rows read and 100k rows written per day.

Pattern used (implemented and unit tested 2026-11-23, then run in production the same day):

- Cron every 10 minutes (`*/10 * * * *`), **one task per run**: either a shared job (exchange rates) in fixed slots, or the single most-waiting tenant connection. 144 runs a day, so with a 6-hour cadence about 35 connections fit; past that each one just updates less often.
- Decide the shared-job slot from `controller.scheduledTime`, not `Date.now()`: a run that starts late still takes its slot.
- Pick the connection by `last_attempt_at` (never tried first, then oldest), not by last success, and **write `last_attempt_at` before doing the work**. A CPU kill cannot be caught, so a failing or killed connection must not keep the head of the queue. Allow a few minutes of slack in the "due" check, cron runs drift.
- Clear `last_attempt_at` when the tenant adds a source or reconnects, so they do not wait a whole cadence for first data.
- Keep schedule state in columns on the connection row (`last_attempt_at`, `last_full_sync_at`), not by querying the run log: scanning a growing log every 10 minutes burns the rows-read quota.
- A CPU or time kill leaves the run row in `running`. The next run for that connection marks it dead and sets the connection to `error` with a plain message, so the UI can say the source is not updating.
- Wrap the adapter's `fetch` with a counter that rejects (make the wrapper `async`) before the 50 subrequest limit. For APIs that need one request per day (per-day metrics endpoints), cut the date range so `days x targets` fits the budget with room for 429 retries, and let the next run continue from the newest stored day.
- Show staleness in the product (source in error, needs reconnect, or no success for 24 h): silent failures are the main risk of this design.
- "Sync now" without a queue (implemented and unit tested 2026-12-15; on production Free 2026-12-16 and 17: 1,440 runs a day, all `success`, median CPU 2.5 ms): Free allows a `* * * * *` cron (Cloudflare docs, checked 2026-12-15). Keep the scheduled work on minutes where `scheduledTime` minute `% 10 === 0`; on the other minutes only run a connection whose `sync_requested_at` is set, else return without writing anything (no heartbeat write, so the written-rows cost stays the same; one read query per idle minute). Do not call the source inside the request: `waitUntil` gives about 30 s after the response, too short for paced APIs.
  - Skip a requested connection whose run started less than the stuck-run timeout ago, not a shorter "live" window: if the new run is refused by the one-live-run unique index after the request flag was cleared, the request is lost.
  - Self-queue a catch-up (set the same flag) when a run was cut by its per-run budget and ended days before today, but only when its last day is past the oldest "newest stored day" of the targets before the run. Comparing with the run's own `from` loops every minute when a run is shorter than its overlap window or the source publishes late.
  - Admin page: show "Queued" or "Syncing" (a `running` row younger than the platform's 15 min wall limit) and reload with `<meta http-equiv="refresh">` while one is pending, no script needed under a strict CSP.
- Cron heartbeat (implemented and unit tested 2026-11-25): after each run, upsert one row per UTC day (`INSERT ... ON CONFLICT(date) DO UPDATE`: runs, ok, failed, skipped, idle, last run and task, last failure) and prune rows past 90 days in the same `batch()`. Wrap it in its own try/catch so a heartbeat error never fails the run. `MAX(last_attempt_at)` is not a heartbeat: idle runs touch no connection. Expose `/health/cron` (`Cache-Control: no-store`) that returns 503 when the last run is older than 30 minutes, and point an uptime ping at it. It returns 503 after a deploy until the first cron run. A run killed by the CPU limit writes nothing, so a gap in the counts is the only trace.
- "Sync now" from a UI: set a `sync_requested_at` column (`COALESCE` so repeat clicks keep the first time), order the pick by it first, and clear it when the run picks the connection. Do not clear `last_attempt_at` for this: the UI then loses when the source was last tried.
- When a run skips a connection (missing secrets, nothing to sync), store a short `skip_reason` on the row and clear it on the next pick or when the tenant changes setup. Otherwise a skipped source looks like one that is just waiting.
- How to measure after deploy: `wrangler tail --format json`; each event has `cpuTime` and `wallTime` in ms and `outcome` (`exceededCpu` when killed). The JSON is pretty-printed over many lines (wrangler 4.166, checked 2026-11-23), so a line-by-line `json.loads` gets nothing: parse the stream with a decoder such as Python's `json.JSONDecoder().raw_decode`. The Worker's Metrics tab has a CPU time chart (whether it shows on Free: **not verified**). To count cron runs and CPU over whole days after the fact, no tail needed: the GraphQL Analytics API (`POST https://api.cloudflare.com/client/v4/graphql`, token with Account Analytics read; wrangler's own OAuth token works) dataset `workersInvocationsScheduled(filter: {scriptName, datetime_geq, datetime_lt})` gives one row per cron run with `status`, `cpuTimeUs`, `datetime`. Use `workersInvocationsAdaptive` (sum `requests`, `errors`, quantiles `cpuTimeP50`/`cpuTimeP99`, by `date` and `status`) for all invocations. Checked 2026-12-18 on Free. Paid ($5/month, checked 2026-11-20) removes the 10 ms limit without code changes.
- Measured on Free, 2026-11-23 (a handful of events, not a load test): a cron sync of one source with 5 metrics over 28+ days used 26 ms CPU (4.9 s wall), an idle cron run 3 ms, a server-rendered dashboard page 12 to 55 ms (55 on the first request after a deploy), a detail page 29 ms. All `outcome: ok`, none killed. Over two full days on 2026-12-16 and 17, 47 and 56 of 1,440 cron runs went past 10 ms (up to 86 ms), and none was killed. Why runs above 10 ms were not cut is **not verified**. Do not rely on it: keep heavy work out of the request path, and treat the first `exceededCpu` as the signal to precompute in the cron or go Paid.
- Cache rendered pages instead of rendering on every view (checked on Free, 2026-11-23): keep the body HTML in a D1 table keyed by tenant and page, with a stamp of the deployed version (`"version_metadata": { "binding": "<NAME>" }`, read `.id`), the UTC day and a per-tenant data version that SQLite triggers bump on every write the page reads (`AFTER UPDATE ... WHEN OLD.value IS NOT NEW.value ...` so a refetch of the same numbers keeps the cache). Read the version and the small lists the page uses in one `batch()` (one transaction), so the version matches them; read the big rows after it. Render live parts (last sync, sign-out) on every view. Measured: cached views 2 to 8 ms CPU, the first view after a change still 23 to 71 ms. The Cache API is not used because it is a no-op on `*.workers.dev` (from the docs, **not tested**). Per-row triggers add one write per changed row to the D1 written-rows quota.
- Fill a long history (e.g. a year) without raising the regular sync range (implemented and unit tested 2026-11-23; one chunk run in production the same day: 558 rows, 1,104 rows written): a per-connection cursor column (`history_from`, plus `history_next_at` for backoff) walks back from the oldest regular day to a horizon, one chunk per idle cron run (a fixed minute window each hour when no connection is due), only for connections that synced fully once. Size chunks by both limits: per-run CPU (parsing a large response; a 90-day chunk was judged too heavy for 10 ms, estimate, **not measured**) and the daily **written-rows** quota (a trigger that bumps a version row doubles each write). Log the rows written per chunk (`meta.rows_written`). Move the cursor with a compare on its old value (`WHERE history_from IS ?old`), so a reset made during the chunk (a new source added) wins. A failed chunk only logs and waits a day; it does not touch the connection's status or alerts.
- ISO weeks (Monday to Sunday) in SQLite: `date(date, '-6 days', 'weekday 1')` gives the Monday on or before a `YYYY-MM-DD` date, across year ends (checked 2026-11-23 on workerd's SQLite). Match it in JS with `addDays(date, -((day.getUTCDay() + 6) % 7))`. Convert money per day with that day's rate before summing weeks, so weeks add up to the daily totals over the same days.
- Benchmarks: `performance.now()` does not advance inside workerd (vitest with the Workers pool), so time pure functions in Node (`npx tsx`) instead. Expect the first call in a fresh isolate to cost several times a warm call (JIT warm-up).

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
- Pages behind Access plus a token API for an agent, without a domain: deploy one code base as two Workers instead of a path Bypass on `*.workers.dev` (that Bypass was never verified). Top level `<app>` with var `ROLE=web`, a wrangler env `api` (`<app>-api`) with `ROLE=api`. The entry dispatches on `ROLE` to two separate Hono apps, each with only its own routes, and returns 500 for any other value. Secrets go per Worker (`--env=""` or `--env api`), `preview_urls: false` on both. An env does not inherit `vars`, `d1_databases` or `r2_buckets`: repeat them, including the real `database_id` in both places. Checked 2026-12-01 with wrangler 4.166.0: both deployed, the token API answers, the pages return 403 until Access is set. Access on the web Worker itself is **not verified** yet.

## 8. Setting secrets safely

Checked 2026-11-23 with wrangler 4.166.0.

- With any `env` block in `wrangler.jsonc`, pass `--env=""` for the top level, and keep it empty: a value typed there is read as an environment name, the command fails, and the value lands in the wrangler log under `~/Library/Preferences/.wrangler/logs/` (macOS). Delete that log and rotate the secret.
- Safest: run `npx wrangler secret put NAME --env=""` in a real terminal and paste at the hidden prompt. `pbpaste | wrangler secret put` works too, but copying the command itself replaces the clipboard, and wrangler then stores the command text and still prints Success. A later `invalid_client` from Google is the sign.
- A token the Worker only compares: keep its SHA-256 as the secret, not the token. A script writes the token to a mode 600 file and prints only the hash: `node scripts/<make-token>.mjs | npx wrangler secret put <NAME>_SHA256 --env api`. Compare with `crypto.subtle.timingSafeEqual` on the hex strings. Checked 2026-12-01.
- `wrangler d1 create` in a non-interactive shell prints the config snippet and does not add it (the prompt falls back to "no"): paste the `database_id` yourself.
- Google OAuth client secrets are shown only at creation; later you can only "Add secret" and disable or delete the old one, so rotating costs no downtime.

## 9. Own sessions in D1 that renew while in use

Checked 2026-11-24 with Hono 4 and wrangler 4.166.0: tests on Miniflare, deployed to production (renewal itself not yet seen on the edge, sessions there were too new).

- Store only a hash of the session token (`sessions.id`), with `expires_at` as an ISO string. ISO strings from `toISOString()` sort in time order, so `expires_at > ?now` works as text.
- Fixed expiry signs out someone who uses the site every week. Renew instead: when fewer than N days are left (N = half the session length), set `expires_at` to now + full length. That is at most one write per session every N days, not one per request.
- Put the old value in the UPDATE (`WHERE id = ?1 AND expires_at = ?old`) and treat `meta.changes > 0` as "renewed": two requests at once renew once.
- Send the cookie again with the new `Max-Age` only when renewed. Without it the browser drops the cookie at the old date while D1 says the session is valid.
- The UPDATE now runs on every page view's read path: `.catch()` it and keep the session valid on failure, or a busy D1 turns a signed-in page into a 500.
- Remove any helper that renews without returning the "renewed" flag, so no caller extends the row without resending the cookie.
- A lost renewal response leaves the cookie on the old date while the row was extended; the next renewal window starts later, so that viewer signs in again once. Rare, accepted.

## 10. Try limits (rate limits) in D1

Checked 2026-11-24 on Miniflare (production D1 **not verified**).

- Table `limits(key PRIMARY KEY, count, reset_at)`. One `batch()`: first `DELETE ... WHERE reset_at <= ?now`, then one statement that counts every key or none:
  `INSERT INTO limits (key, count, reset_at) SELECT column1, 1, column2 FROM (VALUES (?, ?), (?, ?)) WHERE NOT EXISTS (SELECT 1 FROM limits WHERE (key = ? AND count >= ?) OR (key = ? AND count >= ?)) ON CONFLICT (key) DO UPDATE SET count = count + 1 RETURNING key`. Allowed when the returned rows equal the number of keys.
- Why one statement: SQLite reads the whole SELECT before writing when it reads the target table, so the check and the writes are one step. Separate per-key upserts let a blocked try still raise the other keys (a looser per-email key reaches its cap through a tighter per-email+network one, locking the owner out).
- A blocked try writes nothing, so a flood costs reads, not the daily written-rows quota.
- Better Auth's or other libraries' limiters only run behind their routers; see the better-auth-workers-d1 skill.

## 11. Removing stored files (R2) with a migration

Checked 2026-12-11 with wrangler 4.170.0 on production D1 and R2 (Free).

- Order: (1) list the R2 keys of the rows to drop **before** the migration, since the migration deletes the rows that point at them; (2) download each object (`wrangler r2 object get <bucket>/<key> --remote --file <out>`) and compare its SHA-256 with the key or a stored hash; (3) apply the migration; (4) deploy the code that no longer accepts or serves the type; (5) `wrangler r2 object delete <bucket>/<key> --remote`; (6) confirm with `object get ... --pipe`, which fails with "does not exist". Check with `get` instead of parsing the delete output.
- A local copy with the same file name may differ from the stored one (edited after upload). Compare hashes, not names, before saying "the owner still has it".
- Keep what users need from the dropped files in the migration: e.g. move each file's path onto its parent row (`UPDATE parent SET col = (SELECT json_group_array(json_object(...)) ...) WHERE EXISTS (...)`), then delete the link rows, then the file rows (foreign key order). `json_group_array` without an ordered subquery does not guarantee order.
- `ALTER TABLE t ADD COLUMN c TEXT NOT NULL DEFAULT '[]' CHECK (json_valid(c) AND json_type(c) = 'array')` applied fine on D1. Narrowing an existing CHECK (removing an allowed value) needs a table rebuild in SQLite; leaving the old value allowed and refusing it in code is a cheaper choice, noted in the migration.
- Try the migration on a scratch SQLite with seeded rows first (`sqlite3 db < 0001.sql`, seed, then `.read 000N.sql`). A test suite that applies every migration to an empty database never runs the data-moving part.
- zsh: never name a loop variable `path` (`while read key path`). zsh ties `$path` to `$PATH`, so every command after it is "command not found".

## 12. Deploy on every push to main (Workers Builds)

Checked 2026-12-23 on a Worker with a D1 binding and a cron, GitHub repo, dashboard only (no workflow file).

- Worker, Settings, Builds, "Git repository", Connect. The repository list holds only the repos the "Cloudflare Workers and Pages" GitHub App can reach (GitHub, Settings, Applications, the app, Repository access). After adding a repo there and pressing Save, reload the dashboard and open Connect again; before Save it was not listed.
- Fields: production branch, build command (optional), deploy command (default `npx wrangler deploy`), preview command with "Enable Preview builds" on by default (turn it off for production-only deploys), and under Advanced the root path, the API token (an existing build token of the same account can be picked, or "Create new token"), build variables and build cache.
- Run D1 migrations in the deploy command so they always come first: `npx wrangler d1 migrations apply <db> --remote && npx wrangler deploy`. With an existing build token of the account and no pending migration, the build passed and the new version served traffic. Applying a real pending migration from a build is **not verified**, nor which token permissions it needs.
- Time: build command `npm ci && tsc ... && vitest run` (43 files, 585 tests with `@cloudflare/vitest-plugin`) passed in the build image and took 3 min end to end; build command `npm ci` alone took 30 s. Running the tests in the build blocks a broken deploy but slows every push; ask the owner which they want.
- The build shows on the commit as a GitHub check run named "Workers Builds: <worker>". Wait for it from a shell with `gh api repos/<owner>/<repo>/commits/<sha>/check-runs` until its `status` is `completed`, then confirm with `wrangler deployments list` (the new version is listed as a deployment by the account owner).
- After `wrangler deploy` of a Worker with static assets, the old and the new version answered side by side for about 1 to 3 minutes: a changed page flipped between both texts and a new URL returned 200 on one request and 404 on the next (seen on two deploys, 2026-12-30). One good response is not proof. Send several requests per round and wait for a few clean rounds in a row before sharing a new link.
- Note the setup in the repo (README deploy step): it lives only in the dashboard, so nothing in the code says that pushing to main deploys.
