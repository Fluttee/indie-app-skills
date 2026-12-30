---
name: supabase-admin-web
description: Build a small web admin (moderation, users, settings) on top of a Supabase project without a server or service key, using the admin's own JWT, TOTP MFA (aal2) and SECURITY DEFINER admin_* functions with an audit log. Covers the sign-in stage machine (admin check before MFA, enroll, challenge), supabase-js auth event traps, one jsonb read per screen, action functions with reasons and a log table, safe search, CSV export, static hosting with a strict CSP, and testing on live data without harming it. Use when a user asks "make an admin panel for my Supabase app", "admin with 2FA", "react-admin is ugly", "how do admins moderate reports", or "web dashboard for my team".
---

# Supabase web admin

A static SPA (Vite + React + Tailwind + shadcn/ui + supabase-js) that signs in as the admin and calls SQL functions. No backend, no service key in the browser. Built and run against hosted Supabase on 2026-12-05 (supabase-js 2.120, Vite 8, React 19, shadcn CLI 4.24, TypeScript 7).

## Activation triggers

- A web admin, back office or moderation panel for a Supabase app
- Admin sign-in with 2-step codes (TOTP, `aal2`)
- Choosing between react-admin, admin kits and a custom build

## Server side

1. **Admin check in one helper** that needs both a row in `private.admins` and `auth.jwt() ->> 'aal' = 'aal2'` (see [[supabase-rls-hardening]] item 17). A `require_admin()` wrapper raises 42501 so every function starts with `perform private.require_admin();`.
2. **One `admin_me()` that works at `aal1`** and returns `{admin, aal}`. The client calls it right after sign-in, so a person who is not an admin never reaches the MFA screens.
3. **Reads: one SECURITY DEFINER function per screen returning jsonb** (`admin_overview`, `admin_reports(status, type)`, `admin_users(query, filter)`, `admin_user(id)` ...), `set search_path = ''`, capped (100 to 200 rows) and sorted on the server. Emails come from `auth.users` only through these functions. Revoke execute from `public, anon`; grant to `authenticated`. Revoke private helpers from `public, anon, authenticated` (a test that no private function is executable by `anon` catches a forgotten one).
4. **Actions: one function per action** that checks its own rules (allowed values, limits, "already done"), needs a reason of 3 to 500 characters for anything that hurts a user, and writes one row to an `admin_actions` table (`admin_id default auth.uid()`, action, target, reason, details jsonb). RLS: admins read, nobody writes directly. Never delete rows from it, not even test rows: an agent's auto mode treats that as removing an audit trail and blocks it.
5. **Search with `ilike`**: escape `\`, `%` and `_` in user input (`replace(replace(replace(q,'\','\\'),'%','\%'),'_','\_')`), or `%` matches everything.
6. **Lookups by a text target id** (`reports.target_id` text pointing at bigint or uuid rows): cast the text once with a regex guard (`case when t ~ '^[0-9]{1,18}$' then t::bigint end`) and compare to the key. `id::text = target_id` skips the primary-key index.
7. **Private data stays private**: a reported chat message shows the copy saved on the report and the sender, not the conversation.
8. **A moderation action closes every open report on its target**, inside the same function. When N open reports hide something automatically (a "3 reports hide it" rule), an action that resolves only the report the admin opened leaves the rest open: "Show again" says done while the item stays hidden. Hide resolves them, Show dismisses them, both with the admin's reason; the page then just reloads instead of resolving one report (done 2026-12-08, checked in the RLS test file).

## Client sign-in stage machine

`loading → signed_out → not_admin | enroll | challenge → ready` (+ `error`):

- After a session: `admin_me` → `mfa.listFactors()` (`data.totp` holds verified factors only, `data.all` everything) → none verified: enroll; else `mfa.getAuthenticatorAssuranceLevel()` → `aal2` ready, otherwise challenge.
- `mfa.challengeAndVerify({ factorId, code })` saves the new session before it resolves; the next AAL read is `aal2`.
- Enroll: first unenroll leftover `unverified` TOTP factors (an abandoned QR), check each result, and pass a unique `friendlyName` (a timestamp). Guard the effect with a ref keyed to an attempt counter (StrictMode runs it twice) and offer "Try again".
- `onAuthStateChange`: never await Supabase calls inside the callback (wrap in `setTimeout(..., 0)`); supabase-js fires `SIGNED_IN` again when the tab regains focus, so skip it for the same user once ready, and do not drop a ready screen on a network error.
- A failed OAuth return has `error_description` in the query or hash and no auth event: show it and `history.replaceState`.
- **Risk:** the first TOTP factor can be enrolled at `aal1`, so anyone with an admin's password before they scan the code can enroll their own. Have each new admin sign in and scan right after the `private.admins` row is added.

## Client screens

- A small `useRpc(fn, args, key)` hook: a run counter drops older answers; a new key clears `data` so rows from the previous filter cannot be acted on.
- One `ActionDialog` for every change: one-line confirm, a reason box when needed (match the server's length, e.g. 200 for a ledger note), stays open on an error, blocks double submit. When one confirm runs two calls (act, then resolve the report), a failure in the second must not reopen the first: warn and reload.
- **Resetting a form after a save by keying it on `updated_at`: give each sibling its own key** (`form-${at}`, `check-${at}`). Two siblings with the same key made React 19 leave the old form mounted beside the new one after the reload, with its confirm dialog still open and busy: Cancel and X did nothing, the page stayed locked (seen 2026-12-07, React 19.3, Radix Dialog). Remounting alone, with unique keys, closes the dialog fine.
- **A shadcn `Switch` (or any Radix toggle) used as a `DialogTrigger asChild` turns invisible.** The trigger passes its own `data-state="closed"`, which overwrites `checked`/`unchecked`, so `data-checked:` and `data-unchecked:` classes stop matching: white thumb on a clear track. It still works when clicked, so tests that click pass. Colour the track with `bg-input aria-checked:bg-primary` instead: the trigger does not touch `aria-checked` (seen and fixed 2026-12-24, radix-ui 1.8, Tailwind 4.3; checked by rendering both states).
- **Images users upload:** the admin reads need the URL columns too, and `img-src` in the CSP needs the image CDN, or the browser blocks them on the live site only (the dev server sends no `_headers`). Radix `Avatar` shows its fallback (a first letter) both when there is no URL and when the image fails.
- Filters and search in the URL (`?filter=`, `?q=` with a 300 ms debounce); make the box follow `q` when a nav link clears it.
- CSV export of user text: prefix cells starting with `= + - @` (and tab, CR) with `'` against formula injection.
- Dates in UTC with a "UTC" label when the app's day boundary is UTC.
- TanStack Table v9 (2026) changed its API (`useTable` with `tableFeatures`, column helpers typed by features). For server-sorted lists under a few hundred rows, a typed wrapper over the shadcn table is simpler.
- shadcn `init -t vite -b radix -p nova` gives Lucide + Geist and writes `cn` from the `cn` package (shadcn's own replacement for clsx + tailwind-merge). The generated Sonner needs `next-themes`; set `theme="light"` and drop it for a light-only app.

## Hosting

Static files on Cloudflare Workers assets with `not_found_handling: "single-page-application"`, its own subdomain (not a subpath: separate origin for the session, its own CSP and deploys). `_headers`: `script-src 'self'`, `connect-src 'self' https://<ref>.supabase.co`, `img-src 'self' data:` (the TOTP QR is a data: SVG), `style-src 'self' 'unsafe-inline'` (Radix inline styles), `frame-ancestors 'none'`, `X-Robots-Tag: noindex`. See [[web-strict-csp-static-site]].

- **Google sign-in on the web needs the web client's secret in Supabase**, while the mobile app's native ID-token sign-in works without it, so an app can ship with no secret set. Check before testing: `curl "https://<ref>.supabase.co/auth/v1/authorize?provider=google"` answers 400 `Unsupported provider: missing OAuth secret` when it is missing. Google Cloud no longer shows old secrets: add a new one on the client and paste it into the provider (verified 2026-12-05).
- **A brand-protection firm can get the admin blocked as phishing over a name match.** Seen 2026-12-22: Cloudflare served its own "Warning: Suspected Phishing" page (HTTP 403, `server: cloudflare`) on the admin subdomain only, while the main site on the same zone kept working. The cause was not the sign-in page: a vendor watching a fintech brand filed a phishing report a week earlier because the app's name contains a word of that brand, with no evidence beyond the name. Nobody saw it because the account had no abuse contact email.
  - Before launch, search the name for well-known brands (finance and crypto firms pay vendors that file reports on lookalike domains). Set an abuse contact email in the Cloudflare account so reports arrive before the block does.
  - Unblock: Manage account, Abuse & enforcement, open the report, appeal. What worked (reopened the same day): say it is a false positive from a name match, who owns the domain and what the app is (store link), that there is no link to the brand and no use of its name, logo, design or products, what the flagged page is (title, admins only, no payments), and that the report has no specific evidence. Needs the account's Super Administrator or Administrator role: Domain Administrator and Workers Platform Admin cannot open Abuse reports, Blocked content or Zero Trust (checked 2026-12-22). A zone Overview shows no notice, so check the hostname with `curl -sI` when the admin stops loading.
  - The subdomain kept the damage to the admin. On a subpath the block could have taken the landing page, share links, OAuth consent and `assetlinks.json` with it (not verified whether Cloudflare blocks by path).
  - Cloudflare Access (Zero Trust, Self-hosted app for the admin hostname, Allow only the admins' emails, One-time PIN, free up to 50 users) adds a login wall without code changes, but does not stop a report based on the name. When the domain lives in someone else's Cloudflare account, ask its owner for the Administrator role or an abuse contact at the start.
- **Auto deploy from Git** (Workers Builds, verified 2026-12-05): root directory `/<admin folder>`, build `npm run build`, deploy `npx wrangler deploy`, build watch include path `<admin folder>/*` (relative to the repo root, not the root directory: a merge touching it started a build) so app-only commits do not rebuild it, preview builds off.

## Testing on live data

- SQL tests for every function: non-admin and `aal1` get 42501, seeded data for each list, the message report returns no body.
- In the browser, try each action once on the owner's own account and undo it (+1 then -1). Do not try actions that reach other users (hide an app, publish a quest, flip a switch): open the dialog and cancel. Say which test rows stay.

## Keep test data out of the numbers

Done 2026-12-30 on a live project where nearly every row in the admin was test data.

- Delete what nobody needs, hide what has to stay: the store reviewer's account with its sample content, and sandbox purchase rows that the purchase sync uses to know what it already counted.
- Hide with one small table (`private.test_accounts(user_id, sample, note)`) and helpers used by every `admin_*` read, not by email patterns in each query. Two levels: `sample` hides the account everywhere, the rest only leave revenue and paid-user counts. Let a search still find hidden accounts and never hide reports. Hide a group only when all its members are samples.
- Deleting a test buyer brings its purchases back into revenue when `purchases.user_id` is `on delete set null`: the row no longer says whose it was.
- Before deleting on production, run the same script ending in `rollback`: snapshot every table as jsonb before and after, and the difference is both the list of what goes and the backup. Assert the expected counts and the rows to keep inside the script. A dev cleanup script may also match the reviewer's sample data: read it first.
