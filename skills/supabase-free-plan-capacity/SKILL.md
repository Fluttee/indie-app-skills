---
name: supabase-free-plan-capacity
description: Estimate how many users a Supabase project on the Free plan can carry and stretch it without upgrading. Covers measuring real usage with SQL, the limits that break first (storage, realtime connections, function calls), per-second and per-hour limits on a burst (realtime joins, auth emails and the SMTP provider quota, jittered reconnects), per-account caps that keep the project-wide sum under the plan, closing realtime channels while a mobile app is in the background when push already delivers, a polling fallback while the feed is down, the auth_rls_initplan policy rewrite, and pg_cron history that never cleans itself. Use when a user asks "can the Free plan handle N users", "storage is too small", "how do I get more realtime connections without Pro", or "fix the Auth RLS Initialization Plan warnings".
---

# Supabase Free plan capacity

Checked 2026-11-09 to 2026-11-10 on a hosted Free project (Flutter app, `supabase_flutter`, Postgres changes over Realtime, FCM push from a database trigger through an Edge Function). Plan numbers are from the Supabase pricing page as remembered on that date, not re-read: check them before quoting.

## Activation triggers

- "Is the Free plan enough for N users a day?", "storage is too small, what now?"
- "More realtime connections without Pro?"
- The performance advisor lists `auth_rls_initplan` warnings.
- The database grows with no real users, or `cron.job_run_details` is the largest table.

## 1. Measure, then scale

Do not guess from the plan page. Read what the project actually does over a week, then multiply:

```sql
select
  (select count(*) from auth.users) as users,
  (select count(*) from public.<devices_table>) as devices,
  (select count(*) from public.<events_table>
     where created_at > now() - interval '7 days') as rows_7d,
  pg_size_pretty(pg_database_size(current_database())) as db_size,
  pg_size_pretty(pg_total_relation_size('public.<events_table>')) as table_size,
  (select count(*) from realtime.subscription) as realtime_subs_now;
```

Turn each user action into calls: one row insert with a push trigger is one Edge Function call; an image upload through a signing function is one or more. Compare the monthly total to the plan, and the worst case (every account at its cap) too.

Free plan lines that matter (unverified figures, see above): database 500 MB, storage 1 GB, egress 5 GB a month, Edge Function calls 500K a month, Realtime 200 concurrent connections and 2M messages a month. No backups, and the project pauses after a week idle. A paused project answers HTTP 540 (Supabase's HTTP status code docs, read 2026-12-09); postgrest-dart then gives `PostgrestException.code` `540`, Storage `statusCode: 540`, so an app can tell the user to resume it. Not verified: whether a nightly `pg_cron` write counts as the "activity" that keeps a Free project up.

What broke first in the checked app: **image storage** (one active account filled a 50 MiB quota in 7 days), then **realtime connections** (one per signed-in device that keeps a channel open). Database and function calls had wide headroom.

## 2. Per-account caps must sum under the project

A per-account cap protects nothing if `accounts x cap` exceeds the plan: a few full accounts stop writes for everyone. Keep caps in one table row read by the insert trigger, so a change is one `update` with no deploy. Also cap rows per day low enough that a looping client cannot burn the monthly function calls: `accounts x rows_per_day x 30` against the call quota. When lowering a default in a migration, change the row only while it still holds the old default (`where rows_per_day = <old>`), so a value set by hand survives.

## 3. Fewer realtime connections without Pro

Nothing raises the 200 on Free. Hold fewer:

- **Close the channel while a mobile app is hidden, when push already carries the data.** Android freezes the socket in the background anyway, so the open channel bought nothing. Cancel the stream on `AppLifecycleListener.onHide`, open it on `onShow`; the new subscription's catch-up (or a pull) brings what was missed. Verified on an Android phone 2026-11-10: `realtime.subscription` had the device's row while open, none 15 s after Home, a new one on return; a copy sent while hidden arrived by push, and showed once in history after reopening. Desktops without push keep their channel.
- **Pull while the feed is down.** A client refused by a full Realtime, or waiting on its reconnect backoff, otherwise sees nothing. A periodic timer that pulls only while the feed is closed or reported lost turns "no sync" into "slow sync". Do not pull while hidden.
- Put both behind compile-time constants (`<Flags>.closeFeedWhenHidden`, `<Flags>.pullWhileFeedDown`), off by default in the engine and on in the provider, so the old behaviour returns without deleting code.
- Check the peak in Dashboard, Reports, Realtime before deciding on Pro.
- **No feed for an account with one device** (idea, not built): it has nothing to receive. Open the channel when a second device appears.

## 3b. Limits per second and per hour (many users at once)

Read 2026-12-12 on supabase.com (Realtime Limits, Auth Rate Limits). These bite on a burst, not on a monthly total:

| Limit | Free | Bites when | Effect |
|---|---|---|---|
| Realtime channel joins a second | 100 | The server drops every client at once and they all rejoin | `too_many_joins` |
| Realtime messages a second | 100 | Many writes fanned out to many subscribers | `tenant_events`: every connection of the project is dropped |
| Auth token refresh per IP | 1,800 an hour, bursts of 30 | Many users behind one address (office, carrier NAT) | refused refreshes |
| Auth emails, custom SMTP on | 30 an hour (dashboard, Rate Limits) | A launch day with email sign-in codes | refused sends |

- **The SMTP provider's daily quota is usually lower than Supabase's 30 an hour.** Resend Free: 100 a day, 3,000 a month (from Resend's plan page as noted in one project, not re-read). Brevo Free: 300 a day by SMTP, with a "Sent with Brevo" footer (brevo.com, read 2026-12-12). With email-code sign-in, every sign-in costs one email, so a busy day stops codes for everyone until the provider's reset. Google and Apple sign-in send no email.
- **Spread reconnect delays at random.** A plain exponential backoff (2, 4, 8 s) is the same on every client, so clients dropped together rejoin in the same second and retry in step. Move each delay up to about 30% either way (`delay * (1 + (2 * random - 1) * 0.3)`), in every app-level loop that reopens a channel. Give the class a `jitter` function parameter so timing tests pass an identity function; a test with 10 ms base delays and waits of `delay + 5 ms` broke at +30% (found in review, 2026-12-12).
- `supabase` (Dart) 2.16.6: `RealtimeClientOptions` does not pass `reconnectAfterMs` to `realtime_client`, whose own socket reconnect is 1, 2, 4, 8, 10 s with no jitter (checked in the package source 2026-12-12). Only the app's own loops can be spread without a fork.

## 4. `auth_rls_initplan`: wrap `auth.uid()`

`auth.uid() = user_id` in a policy runs per row; `(select auth.uid()) = user_id` runs once per statement. Realtime evaluates the select policy for each subscriber on each change, so it is paid on every write. Rewrite with `alter policy ... using (...) with check (...)`, rules unchanged, including `auth.uid()` inside sub-selects of an insert policy.

- Postgres stores the wrapped form as `( SELECT auth.uid() AS uid)`. A check that no bare form is left (verified 2026-11-10, advisor clear after it):
  ```sql
  select tablename, policyname from pg_policies
  where schemaname = 'public'
    and replace(coalesce(qual, '') || coalesce(with_check, ''),
      '( SELECT auth.uid() AS uid)', '') like '%auth.uid()%';
  ```
- Gotcha: re-running an older idempotent migration that `create`s or `alter`s the same policies brings the bare form back. Note in the new migration which ones to run it after, and keep the query above as a test that runs after all migrations.
- A freshly added index is listed by the advisor as "unused" until queries hit it: expected, not a reason to drop it.

## 5. pg_cron history and run count

Checked 2026-12-11 on a hosted Free project, pg_cron 1.6.4.

- **pg_cron never deletes `cron.job_run_details`.** Each run adds a row; a job every minute is 1,440 rows a day. With 9 jobs (about 128 runs an hour) the table reached 76k rows and 15 MB in a month: the largest table in the database, bigger than all app data. Add a daily cleanup in a migration:
  ```sql
  do $$
  begin
    if exists (select 1 from pg_extension where extname = 'pg_cron') then
      perform cron.schedule('clean-cron-history', '50 6 * * *',
        $q$delete from cron.job_run_details where end_time < now() - interval '7 days'$q$);
      delete from cron.job_run_details where end_time < now() - interval '7 days';
    end if;
  end $$;
  ```
  Role `postgres` can delete there, but the table owner is `supabase_admin`, so `vacuum full` as `postgres` is expected to be skipped (not tested). Deleted space is reused by new rows anyway.
- **Fewer runs.** When an insert trigger already does the work (for example a push call through `pg_net`), the catch-up job can run every 5 minutes instead of every minute. Jobs on the same schedule can share one job calling a wrapper function; give each step its own `begin ... exception when others then raise warning ... end` block so one failing does not roll back the other (the cron history then shows success, the error is only in the Postgres log).
- **`pg_net` timeout only stops waiting.** `net.http_post(..., timeout_milliseconds := 5000)` recorded a timeout in `net._http_response`, yet the Edge Function kept running and claimed its rows 6 s after the insert, before the next catch-up run. A timeout there is not a lost call.
- Not verified: the dashboard home chart of Postgres requests seemed to count cron log lines (runs x 2 matched the chart with no app traffic).

## 6. When to leave Free

Rough rule from the checked app: about 20 accounts at a 50 MiB image quota fill 1 GB of storage; about 70 active users with 2 to 3 devices reach 200 realtime connections. Options then: Pro (more storage, 500 connections, daily backups), a realtime relay on Cloudflare Durable Objects with WebSocket Hibernation (Workers Free: 100K requests a day, idle hibernated sockets cost nothing, outgoing messages free, incoming count 20 to 1; read 2026-12-12 on developers.cloudflare.com, not built or tested), self-hosted Supabase on a VPS (no plan limits, but you run TLS, SMTP, backups and updates), or an S3-compatible bucket for blobs if the app already signs URLs through a function. Images on R2 with RLS kept in Postgres: [[supabase-images-on-r2]] (built 2026-12-12). Images on R2 with RLS kept in Postgres: [[supabase-images-on-r2]] (built 2026-12-12). Moving off Supabase means rewriting the data layer, policies and realtime: weeks, not days.
