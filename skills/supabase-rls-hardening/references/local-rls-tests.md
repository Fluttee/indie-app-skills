# Testing RLS on a throwaway Postgres

Works without Docker or the Supabase CLI, with any local Postgres binaries (`initdb`, `pg_ctl`, `psql`). Verified with Postgres 17.4 on 2026-11-09.

## Runner script

```sh
#!/bin/sh
set -eu
BIN=${PG_BIN:-$(dirname "$(command -v psql)")}
TMP=$(mktemp -d); PORT=${PG_PORT:-54329}
cleanup() { "$BIN/pg_ctl" -D "$TMP/data" -m immediate stop >/dev/null 2>&1 || true; rm -rf "$TMP"; }
trap cleanup EXIT
"$BIN/initdb" -D "$TMP/data" -U postgres -A trust >/dev/null
"$BIN/pg_ctl" -D "$TMP/data" -o "-p $PORT -k $TMP -c listen_addresses=''" -l "$TMP/log" -w start >/dev/null
run() { "$BIN/psql" -h "$TMP" -p "$PORT" -U postgres -d postgres -X -q -o /dev/null -v ON_ERROR_STOP=1 -f "$1"; }
run stub.sql; run schema.sql; run tests.sql
```

Send query output to `-o /dev/null` instead of piping psql into another command, or the pipe hides psql's exit code. Notices and `\echo` still reach the terminal.

## Stub (the parts of Supabase most schemas use)

```sql
create role anon nologin noinherit;
create role authenticated nologin noinherit;
create role service_role nologin noinherit bypassrls;
create schema auth;
grant usage on schema auth to anon, authenticated, service_role;
create table auth.users (
  id uuid primary key default gen_random_uuid(),
  email text,
  raw_user_meta_data jsonb not null default '{}'
);
-- Supabase reads the JWT "sub" claim; tests set request.jwt.claim.sub directly.
create function auth.uid() returns uuid language sql stable as $$
  select nullif(current_setting('request.jwt.claim.sub', true), '')::uuid
$$;
grant execute on function auth.uid() to anon, authenticated, service_role;
grant usage on schema public to anon, authenticated, service_role;
```

This is a stand-in, not a copy of Supabase: add columns (for example `is_anonymous`) or `auth.jwt()` if the schema uses them. An `auth.jwt()` that reads the same settings as the real one (both `request.jwt.claim` and `request.jwt.claims`), so a test can set `aal`:

```sql
create function auth.jwt() returns jsonb language sql stable as $$
  select coalesce(nullif(current_setting('request.jwt.claim', true), ''),
                  nullif(current_setting('request.jwt.claims', true), ''), '{}')::jsonb
$$;
-- in a test: perform set_config('request.jwt.claims', json_build_object('sub', u, 'aal', 'aal2')::text, true);
```

## Helpers

```sql
create function tests.login(u uuid) returns void language plpgsql as $$
begin
  perform set_config('request.jwt.claim.sub', coalesce(u::text, ''), true);
  if u is null then execute 'set local role anon'; else execute 'set local role authenticated'; end if;
end $$;
-- expect_error(query, sqlstate): run the query, require that exact SQLSTATE.
-- expect_count(query, n): wrap in select count(*) and compare.
```

Call `tests.login(...)` inside `begin; ... commit;` so the role resets after each block.

Useful SQLSTATEs: `42501` (no privilege or RLS insert/update rejected), `23505` (unique), `23514` (check, or a custom `check_violation` raise).

An UPDATE that RLS filters out affects 0 rows without an error; assert with a count, not `expect_error`.

## Mutation checks

A passing suite proves little until it fails on a broken schema. For each important rule, copy the schema, break the rule with `sed` (for example a policy to `using (true)`, a cap from `< 2` to `< 99`, a guard condition to `true`), run the suite on another port, and expect a failure. If a mutant passes, add the missing test.

## Ids and time inside a test transaction

Verified 2026-11-27 on Postgres 17 (local stub):

- Look up ids with `\gset` as the superuser, before `tests.login(...)` or after `reset role`. Under `authenticated`, RLS can hide the row; `\gset` then gets no row, the variable keeps its old value (or stays unset) and the next statement uses the wrong id.
- `now()` is the transaction start time, the same for every statement in one `begin; ... commit;`. A trigger that acts only when `new.ts is distinct from old.ts` sees no change when the test sets `ts = now()` twice in one block, so the test passes or fails for the wrong reason. Send a later value the way the client does (the app sends its own clock): `ts = now() + interval '1 minute'`, or split the steps into separate transactions.
