---
name: supabase-rls-hardening
description: Harden a Supabase (Postgres) schema where clients write through RLS and column grants, and points, credits or balances must not be forgeable. Covers default privileges that silently override column grants, function EXECUTE grants, server-owned columns set by triggers, nullable columns that bypass unique indexes, reward caps, append-only ledgers that still allow account deletion, balance guards, and a throwaway-Postgres RLS test harness with mutation checks. Use when a user asks "review my RLS", "can users cheat the points", "column grant not working", "how do I test RLS without Docker", or "make the ledger append-only".
---

# Supabase RLS hardening

RLS decides which rows a role sees; grants decide which tables, columns and functions it can touch at all. Most holes found in review were not in the policies but around them: grants, triggers, nullable keys and reward loops.

Verified on 2026-11-09 against Postgres 17.4 with a small Supabase stub (roles `anon`, `authenticated`, `service_role`, `auth.users`, `auth.uid()`). Not yet re-run on hosted Supabase.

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

## Testing

See [references/local-rls-tests.md](references/local-rls-tests.md) for the stub, the test helpers, and how to run mutation checks so the tests prove they catch the hole.
