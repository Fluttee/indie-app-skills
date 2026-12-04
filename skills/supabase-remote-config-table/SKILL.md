---
name: supabase-remote-config-table
description: Run remote config (kill switches, update rules, rating-prompt rules, per-language messages) from a Postgres table on Supabase instead of Firebase Remote Config, when the server must enforce the same values. Covers the table and RLS, server-side switches that also stop released builds (BEFORE INSERT trigger), one shared client read with an offline cache, re-reading on app resume, and safe parsing defaults. Use when the user asks "Firebase Remote Config or Supabase?", "remote kill switch", "turn a feature off without a release", "change settings from the dashboard", or "cache remote config offline".
---

# Remote config in a Supabase table

Checked 2026-12-04 in a Flutter + Riverpod + Supabase app. The migration and the trigger passed a throwaway-Postgres RLS suite. The client passed unit and widget tests with fakes. **Not verified on a phone yet**: a dashboard change being picked up on resume was not tried on a device.

## When to choose the table over Firebase Remote Config

- Pick the table when Postgres functions (RPC, triggers, cron) must read the same numbers the app shows: prices, limits, rewards, on/off switches. Postgres cannot read Firebase Remote Config, so two sources drift apart.
- Firebase Remote Config still wins for client-only values that need A/B tests, percentage rollouts or targeting by audience. A table has none of these.
- Both can coexist: game rules in the table, experiments in Firebase.

## Table

```sql
create table public.remote_config (
  key text primary key,
  value jsonb not null,
  updated_at timestamptz not null default now()
);
alter table public.remote_config enable row level security;
grant select on public.remote_config to anon, authenticated;
create policy remote_config_read on public.remote_config for select to anon, authenticated using (true);
```

- Clients only read. Writes go through the dashboard (Table Editor or SQL Editor) with the service role. Never put a secret in this table, because anon can read it.
- One key per feature, with a JSON object value: `{"enabled": true, ...}`. Seed new keys with `on conflict (key) do nothing`, so a migration never overwrites a dashboard edit. Add a field to an existing key only `where not value ? 'field'`.

## Kill switch that also stops released builds

A client-side switch only hides the feature in builds that know the switch. Builds already in users' hands still call the RPC. Add a generic trigger on the table the RPC writes:

```sql
create function private.check_feature_on() returns trigger
language plpgsql set search_path = '' as $$
begin
  if (select value -> 'enabled' from public.remote_config where key = tg_argv[0]) = 'false'::jsonb then
    raise exception '% is off', tg_argv[0] using errcode = 'XX015'; -- an app-specific code
  end if;
  return new;
end;
$$;
revoke execute on function private.check_feature_on() from public, anon, authenticated;
create trigger chat_on before insert on public.<messages_table>
  for each row execute function private.check_feature_on('chat');
```

- Check first that the RPC is the only writer of the table. Otherwise the trigger also blocks system inserts.
- The raise rolls back everything the RPC did before the insert, such as a points charge.
- Revoke execute, or an RLS audit that lists functions anon can run flags it. Trigger functions still fire after the revoke.
- Files uploaded to storage before the RPC call can be left behind when the switch is off. This is a small cost.

## Client read

- Read every key the app needs in **one** request (`.inFilter('key', keys)`). Share a request that is still running: `_reading ??= fetch().whenComplete(() => _reading = null)`. When several providers start at once, this makes one call instead of N.
- Read the network first, and save the result to SharedPreferences without waiting. On a failure or a timeout (about 10 s), use the saved values, and throw only when nothing is saved. Then the providers fall back to the built-in defaults.
- Re-read on every app resume and when the network comes back: invalidate the providers there. A dashboard change then shows without a restart. A FutureProvider keeps its last value while it reloads, so the UI does not flicker.
- Read the switches early, for example in the root gate's `initState`, so a hidden button seldom shows before it hides.
- Guard the routes too (a go_router `redirect` that reads the switch). A notification or deep link then lands on the parent screen instead of the hidden one.

## Parsing rules that cannot lock users out

- A feature is off only when the value is JSON `false`, on both the client (`value['enabled'] != false`) and the server (`= 'false'::jsonb`). A missing key, a string `"false"` or a broken value keeps the feature on.
- Clamp numbers to a range. If a value is outside it, fall back to the default.
- Per-language text such as `{"en": "...", "vi": "..."}`: use the phone's language, and treat `pt-BR` and `pt_BR` as `pt`. Fall back to the **built-in translated text**, not English. A translated generic line reads better than a foreign specific one.

## Rating prompt rules worth exposing

- `enabled` (off switch) and `every_days` (the least time between two asks on one phone, clamped to 1 to 365). Store the time of the last ask next to the per-occasion record.
- When the gap skips an occasion, do not mark that occasion as used, so a later visit can still ask. Ignore a clock that was set back, so it does not block asking for ever.

## Update rules worth exposing

- `check` (the daily in-app update check on or off), `mode` (`flexible` or `immediate` for the daily check) and `message` (the force-update text, per language). Keep the minimum version where released builds already read it.
- With `check` off, an update downloaded in an earlier session is no longer offered for install either. Note this where the owner changes the value.
- Detail on the update flow: [flutter-in-app-update](../flutter-in-app-update/SKILL.md). App Review and remote switches: [app-store-remote-config-review](../app-store-remote-config-review/SKILL.md). A kill switch that is the same for review and for users is not a hidden feature.
