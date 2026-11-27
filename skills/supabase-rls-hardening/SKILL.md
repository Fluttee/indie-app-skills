---
name: supabase-rls-hardening
description: Harden a Supabase (Postgres) schema where clients write through RLS and column grants, and points, credits or balances must not be forgeable. Covers default privileges that silently override column grants, function EXECUTE grants, server-owned columns set by triggers, nullable columns that bypass unique indexes, reward caps, insert-returning failing a select policy, append-only ledgers that still allow account deletion, balance guards, RPCs that share rows with a batch job (lock order, snapshots), and a throwaway-Postgres RLS test harness with mutation checks. Use when a user asks "review my RLS", "can users cheat the points", "column grant not working", "how do I test RLS without Docker", or "make the ledger append-only", or "insert fails with new row violates row-level security policy".
---

# Supabase RLS hardening

RLS decides which rows a role sees; grants decide which tables, columns and functions it can touch at all. Most holes found in review were not in the policies but around them: grants, triggers, nullable keys and reward loops.

Verified on 2026-11-09 (items 12, 17 and 18 on 2026-11-10) against Postgres 17.4 with a small Supabase stub (roles `anon`, `authenticated`, `service_role`, `auth.users`, `auth.uid()`; items 13 to 16 also with `auth.sessions` and a `cron.job` stand-in). Not yet re-run on hosted Supabase.

## Activation triggers

- "Review my RLS / schema security", "can a user mint points / credits".
- "I granted UPDATE on two columns but users can update everything".
- "Make this table append-only", "keep balance equal to the ledger".
- "Test RLS locally without Docker / without the Supabase CLI".

Not for: Storage bucket policies, Auth provider setup, or query performance alone (use the Postgres best-practices skill).

## Checklist

1. **Column grants only work if no table-level grant exists.** Older projects and some setups give `anon` and `authenticated` `ALL` on new tables through default privileges, which overrides every column grant. At the top of the migration:
   ```sql
   alter default privileges in schema public revoke all on tables from anon, authenticated;
   alter default privileges in schema public revoke all on sequences from anon, authenticated;
   alter default privileges in schema public revoke execute on functions from public, anon, authenticated;
   ```
   and before your grants: `revoke all on all tables in schema public from anon, authenticated;`. Add a test that reads `information_schema.table_privileges` and expects no table-level INSERT/UPDATE/DELETE for client roles.
   For the local stack, set `auto_expose_new_tables = false` under `[api]` in `supabase/config.toml` (key present from CLI 2.122.0; unset means `true` locally). Hosted projects stopped exposing new tables by default on 2026-10-30, so leaving it on hides missing grants until deploy.
2. **`revoke execute on all functions in schema x` covers only functions that exist at that moment.** Run it after the last `create function`, or use `alter default privileges ... revoke execute on functions from public`.
3. **Server-owned columns: set them in a BEFORE INSERT trigger, do not grant them.** Author, derived round or window, status. RLS `WITH CHECK` sees the row after BEFORE triggers, so a policy like `author_id = auth.uid()` still works when the trigger fills `author_id`.
4. **A nullable column in a unique index is a bypass.** `unique (tester, round) where round is not null` lets a client send `round = null` without limit. If a reward hangs off those rows, cap the reward itself (count existing rewards per (user, target) in the trigger), not only the rows.
   A count-based cap races: under READ COMMITTED, parallel transactions each count only committed rows and all pass. Take `pg_advisory_xact_lock(hashtextextended(user_id::text || ':' || target_id, 0))` in the trigger before counting (verified: 4 parallel updates paid 4 times without the lock, 2 with it), or lock the wallet row `for update`.
   Do not put `coalesce(fk, 0)` in a unique index when that FK is `on delete set null`: deleting the parent nulls several rows into the same key and the delete fails. Use `on delete cascade` or index the raw column.
5. **Every reward path is a minting path.** For each place that inserts positive points, ask: who can trigger it, how many times, and can two colluding users loop it? Cap per pair, require a one-time flag, or move it into an RPC that checks.
6. **One-time sign-up rewards attract throwaway and anonymous accounts.** Grant them on a stronger signal (verified device, confirmed email) with a partial unique index `on ledger (user_id) where reason = 'signup'` and `on conflict ... do nothing`. Disable anonymous sign-ins if the app does not need them.
7. **Append-only ledger that still allows account deletion.** A BEFORE UPDATE OR DELETE trigger that:
   - raises on DELETE while the owner's profile still exists (in an `on delete cascade` from the profile, the parent row is already gone when the child trigger runs, so account deletion passes);
   - raises on UPDATE if any core column changes, but allows FK columns to go to NULL (from `on delete set null` when a linked row is deleted).
8. **Balance changes only through the ledger.** In the ledger's AFTER INSERT trigger, `set_config('app.ledger_write', 'on', true)` before updating the balance; a BEFORE UPDATE OF balance trigger on the wallet raises unless that flag is on. This also stops service-role code from drifting the balance. Check `found` after the balance update so a missing wallet row fails loudly.
9. **SECURITY DEFINER RPCs:** `set search_path = ''`, check `auth.uid()` first, lock rows `for update` before checking balances, revoke EXECUTE from `public, anon`, grant to `authenticated`.
10. **Empty strings beat `coalesce`.** `coalesce(split_part(email, '@', 1), 'User')` returns `''` for an empty email; use `nullif(..., '')` or a CHECK on length will fail sign-up.
11. **When leaving a state, restore the previous one.** If an RPC moves an object into a temporary status, store the previous status and put it back instead of hard-coding one value.
12. **Decide what peers can read on purpose.** Helper functions like "my group ids" often include reserves or pending members; write a test that pins what they can see.
    - Check every helper that unions visibility sources, not only the group one. A "people whose items I test" branch over a per-item tester table leaks the whole group to someone listed early (a reserve, a waitlisted user) even after "my group ids" is narrowed to members. Filter rows that came from a group by membership: `and (group_id is null or group_id in (select private.my_group_ids()))` (verified 2026-11-10, Postgres 17.4: without it the reserve saw every member's profile).
    - Per-member private counters (strikes, misses, credits left) on a table peers read: move them to a separate table with an own-row policy, kept in step by an AFTER INSERT trigger and a composite FK `on delete cascade`. Column grants are per role, not per row, so they cannot hide a column on other people's rows only; a `security_invoker` view over the peer-readable columns is fine for one-call reads, but the base table stays readable, so whatever is left on it is public to peers.
17. **Admin rights only with MFA.** Put the check in the one admin helper every policy calls: `coalesce((select auth.jwt() ->> 'aal'), '') = 'aal2' and exists (select 1 from private.admins where user_id = (select auth.uid()))`. A new session is `aal1` until the client completes a TOTP challenge, so the admin web app must run challenge plus verify, then re-fetch. Service role, cron jobs and the SQL editor bypass RLS and are unaffected. Verified 2026-11-10 in the local stub only (aal1 sees own rows, aal2 sees all, MFA without the admin row sees own rows); `aal` claim behaviour on hosted Supabase is from the docs, not re-tested.
13. **Ids the client makes are unique per user, not per table.** With `id` alone as the primary key and an upload that is `insert ... on conflict do nothing` (a retry after a lost response), an id another account used first is skipped as a duplicate with no error, and the row is lost. Key the table by `(user_id, id)`. Order matters for apps in the field:
    - First ship a client whose PostgREST upsert names no conflict column (supabase-dart: `upsert(row, ignoreDuplicates: true)` without `onConflict`): PostgREST then uses the primary key, before and after the swap.
    - Then swap the key, only where it is still on `id` (compare `pg_constraint.conkey` with `array['user_id', 'id']`), so the script runs again safely.
    - A client still sending `on_conflict=id` fails after the swap with `42P10` "no unique or exclusion constraint matching the ON CONFLICT specification" (verified on Postgres 17.4). If the app retries everything outside SQLSTATE classes 22 and 23, it retries forever.
14. **A unique value shared across accounts, written through a SECURITY DEFINER function** (push token, device token, install id): "delete the row holding it, then insert mine" lets any account that learns the value take it. Move it only when the holder is the same account, the same install (same device id), or a device whose session has ended (`not exists (select 1 from auth.sessions where id = holder_session)`); otherwise raise (for example `23505`, "token in use") and have the client stop retrying for that error. Do not end the holder's session in the same-install case: dropping its row already stops delivery, and a session delete would let the other account sign that device out.
15. **An RPC whose `false` means two things.** Keep the return type for old clients and raise a distinct SQLSTATE for the new case (`P0002` for "no such row", checked with `if not found` right after the `select ... into`). PostgREST sends the code in the error body, so the new client can map it, and old clients see a failure instead of a wrong answer.
16. **Rows that only the same user's next action cleans up** (expired reservations, used invites) stay for good once that user stops. Add a pg_cron job (`select cron.schedule('<name>', '23 * * * *', $$delete ... where expires_at <= now()$$)`; the same name replaces the job, so the script can run again), and test it by running `command` from `cron.job` in the test.

18. **`insert ... returning` must also pass the SELECT policy, checked against the new row.** If that policy reads the same table through a `stable` helper (`id in (select private.visible_ids())`), the helper runs on the snapshot from before the insert, does not see the new row, and the insert fails with `42501` "new row violates row-level security policy". PostgREST adds `returning` whenever the client asks for the row back (supabase-dart `insert(...).select()`). Add a direct column check before the helper: `using (owner_id = (select auth.uid()) or id in (select private.visible_ids()) ...)`. A test that inserts without `returning` misses this; have the RLS test read the row back (`insert ... returning id`). Verified 2026-11-10 on Postgres 17 (local stub) and on hosted Supabase through PostgREST.
19. **An RPC that changes rows a batch job also writes** (a nightly close, a payout run). Verified 2026-11-13 on Postgres 17 (local stub) and hosted Supabase:
    - Lock in the job's order. If the job takes a `pg_advisory_xact_lock` and then holds row locks of several groups until it ends, the RPC takes the same advisory lock first, then the group row `for update`, then the wallet. Otherwise the RPC can hold a wallet the job waits for while waiting on a group the job holds: a deadlock.
    - Check "may this caller act" after the locks, not before. A check read before waiting can be stale (the caller left the group meanwhile).
    - If the RPC later needs "which items did the job count that day", store that set when the job runs (an array column on the per-day row). Rebuilding it from current statuses breaks once those statuses change (paused, completed). For days closed before the column existed, backfill a guess and empty it where it does not match the stored counts (`cardinality(arr) <> total - done`), so nobody acts on a wrong set.
    - Make the one-time effect idempotent with a nullable timestamp on the row it changes (`lifted_at is null` checked under the lock), since side tables like trust events often have no unique key.

20. **Add a mode to existing flows with BEFORE triggers, not by rewriting the big functions.** When a new per-item setting changes what several RPCs write (a "group" mode where new rows count as done at once), a `before insert` trigger on the rows those RPCs insert (`new.done_at := now()` when the parent is in that mode) and a `before update of <version column>` trigger keep every existing insert path covered, including ones added later, and leave the long functions untouched. Keep the trigger function `security definer set search_path = ''` in a private schema, revoke EXECUTE from `public`, and test each real insert path, not only the new RPC (verified 2026-11-27, Postgres 17 local stub).
21. **A column that holds a public Storage URL** (profile photo, item icon) must not be client-writable, or anyone can point it at another host (tracking pixel, offensive image) or at another user's file. Revoke the column grant (`revoke update (photo_url) on <table> from authenticated`, which works when the original grant was per column) and write it through a SECURITY DEFINER RPC:
    - Build the allowed prefix from the token issuer, not a hard-coded host: `regexp_replace(auth.jwt() ->> 'iss', '/auth/v1/?$', '') || '/storage/v1/object/public/<bucket>/'`, and require `p_url` to start with it.
    - Match the rest with a strict regex (`^[0-9a-f-]{36}/[A-Za-z0-9._-]{1,80}$`), require the first segment to be `auth.uid()`, and check the file exists in `storage.objects` (guard with `to_regclass('storage.objects')` so the local stub works). `null` clears it.
    - Storage policies limit insert, select and delete to `(storage.foldername(name))[1] = auth.uid()::text`; no update policy, and upload under a new file name each time (a cached public URL keeps the old image).
    - Verified 2026-11-27: the RPC and grants on Postgres 17 (local stub, rejects another host, another user's folder and `..` names) and the grants on hosted Supabase. A custom domain that differs from `iss` would be rejected; not tested.
    - When deleting an account from the client, `storage.list(path: user)` returns folders with `id == null` and files with an id; handle both if buckets mix `{user}/{file}` and `{user}/{folder}/{file}` (from the storage API's documented shape, not re-tested live).

## Testing

See [references/local-rls-tests.md](references/local-rls-tests.md) for the stub, the test helpers, and how to run mutation checks so the tests prove they catch the hole.

## Checking a hosted project without Docker

Checked 2026-11-09 with Supabase CLI 2.122.0 on a new Free project (Postgres 17.6).

- `supabase link --project-ref <ref>`, `supabase db push --linked` and `supabase db advisors --linked` work without the database password: the CLI prints "Initialising login role..." and uses a temporary role. `link` writes only to `supabase/.temp/` (gitignored by `supabase init`).
- Pass `--linked` every time. CLI 2.122.0 warns that `db push` will target the local database by default in the next major version.
- Run `db push --linked --dry-run` first: it lists the migrations, seeds and roles it would apply.
- `supabase db query --linked "<sql>"` runs SQL through the Management API and wraps rows in JSON with an untrusted-data boundary. Use it for read-only catalog checks: tables in `public` without `relrowsecurity`, `information_schema.role_table_grants` and `column_privileges` for `anon` / `authenticated`, `has_function_privilege('anon', oid, 'execute')`.
- A psql-based RLS test file runs on a hosted dev project through `supabase db query --linked -f <file>` after removing psql meta-commands (`\set`, `\echo`); explicit `begin; ... commit;` blocks with `set local role` work there. It leaves its data behind, so use a throwaway dev project and `supabase db reset --linked` before a rerun. A failed run rolls back statements before the first `commit`.
- To try an RPC as a real user on a dev project without changing data, run one `supabase db query --linked` with `begin; select set_config('request.jwt.claims', json_build_object('sub', '<user uuid>', 'role', 'authenticated')::text, true); set local role authenticated; create temp table out1 on commit drop as select ...; reset role; select * from out1; rollback;`. Then query again to confirm nothing stayed (verified 2026-11-13, CLI 2.122.0).
- Real `auth.users` has `users_email_partial_key`, a unique index on `email` where `is_sso_user = false`. A stub without it hides duplicate test emails; give each test user its own address (`email+a@example.com`).
- Expected advisor results on a correct schema: `authenticated_security_definer_function_executable` (WARN) for RPCs meant to be called by signed-in users that check `auth.uid()` themselves; `rls_enabled_no_policy` (INFO) for deny-all tables in an unexposed schema; `unused_index` (INFO) on an empty database. `unindexed_foreign_keys` on a composite foreign key wants one index covering all its columns, not one per column.
