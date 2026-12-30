---
name: app-revenue-data-apis
description: Pull mobile app growth and revenue numbers server-side from Google Play, App Store Connect, AdMob, GA4, RevenueCat, Google Search Console and ad mediation networks, read-only, for one developer or many (multi-tenant). Covers how each source authenticates, what each report can and cannot give, how far back data goes, quotas, the shared service account tenant-binding trap, currency conversion and a tenant-safe storage schema. Use when the user asks to "build a revenue dashboard", "pull AdMob / App Store / Play / RevenueCat numbers", "aggregate app metrics", "connect a customer's store account", "backfill sales reports", or designs a SaaS that reads other developers' app data.
---

# App revenue and growth data APIs

Checked 2026-11-22 against official docs (pages fetched that day). Items marked **not verified** were not confirmed in an official source. No code from this skill has run against the live APIs yet.

## Activation triggers

- A backend that reads app installs, users, ad revenue or IAP revenue from the store and ad consoles.
- A multi-tenant product where customers connect their own developer accounts.

## 1. Connect each source read-only

| Source | How a server connects | Secret held |
| --- | --- | --- |
| Google Play | Customer invites a service account email in Play Console (View app information + download bulk reports, Global). Read the `pubsite_prod_…` Cloud Storage bucket (URI copied from the console) (UTF-16 CSV, about a week behind; see references) | Service account credentials (yours) |
| GA4 | Customer adds the same service account as Viewer of the property. GA4 Data API | Same |
| Search Console | Site owner adds the same service account as a **Restricted** user of the property. Search Console API, scope `webmasters.readonly` (worked in a live read 2026-12-29) | Same |
| AdMob | OAuth with `admob.readonly`. AdMob API does not accept service accounts | Refresh token |
| App Store Connect | **Team key** (Individual keys cannot call Sales and Finance) with role Sales, plus key ID, issuer ID and **vendor number** | `.p8` |
| RevenueCat | API v2 secret key, read-only, `charts_metrics:overview:read` + `charts_metrics:charts:read` | Key |

Details, quotas and limits per source: [references/sources.md](references/sources.md).

New access is not instant. A Play Console invite for a service account answered HTTP 403 on the bucket for hours after it was sent (seen 2026-11-24). Google gives 24 to 36 hours for Play permissions to apply (not timed here). So a new connection that has never synced and fails should not alarm the user at once: show "waiting for access" for a grace period (48 hours from creation works for Play), then report it as failing. A credentials refusal (needs reconnect) still shows at once.

## 2. The shared service account trap (multi-tenant)

If every customer invites **one** service account email, the server cannot tell whether a bucket ID or GA4 property ID typed by a customer belongs to them: customer B can type A's ID and read A's numbers. One leaked key also exposes every customer.

- Fix: one service account per customer, without keys. A root service account with `roles/iam.serviceAccountTokenCreator` on each one mints short-lived tokens (`iamcredentials generateAccessToken`). Each customer invites their own email, so only what they granted is readable.
- The service account count per Google Cloud project varies per project: check "Service Account Count" in the console quotas. Spread over several projects if needed.
- Verified 2026-11-26 with real calls:
  - The root needs, at project level, `roles/iam.serviceAccountCreator`, `roles/iam.serviceAccountDeleter` and `roles/iam.serviceAccountTokenCreator`. It needs no key per customer.
  - IAM `projects/<p>/serviceAccounts` create answers 409 when the ID exists, and delete answers 404 when it is gone. Treat both as success so retries are safe.
  - `generateAccessToken` (`projects/-/serviceAccounts/<email>:generateAccessToken`, body `{scope, lifetime: "900s"}`) works right after create. The root can mint for itself too.
  - Only delete emails matching your own customer ID pattern (for example `<prefix>-<hex>@`), never the root.
- With isolation in place, listing is safe and beats typing IDs: GA4 Admin API `accountSummaries` then `properties/<id>/dataStreams` (the stream ID there equals the Data API `streamId` dimension, verified 2026-11-26). Play: list the bucket's installs reports (see sources.md). Enable the Analytics Admin API on the project first.
- A GA4 grant at property level (Viewer on one property, not on the account) does show in `accountSummaries` (checked 2026-12-27).
- An app deleted from Firebase, or replaced by another bundle ID, can keep its GA4 data stream, so a picker built on `dataStreams` still lists it. Delete the stream in GA4 (Admin, Data streams) after checking it says "No data received in past 48 hours"; Google's dialog says historical data is kept. Seen 2026-12-27 on two properties.

## 3. Rules that cause wrong numbers

- **AdMob mediation:** `networkReport` has only the AdMob network. Other networks served through mediation are in `mediationReport` (dimension `AD_SOURCE`, same scope). Both give only `ESTIMATED_EARNINGS`, no finalized figure.
- **Non-additive metrics:** 7-day and 28-day active users and retention cannot be summed from daily rows. Fetch them as their own metrics (GA4 `active7DayUsers`, `active28DayUsers`). A tile that shows a 7-day average of daily users next to Firebase's "users in 7 days" looks like a mismatch: show the distinct count as the headline and the daily average as a side line. Across apps, adding each app's distinct count is fine (one person in two apps counts twice, which is what "users of my apps" usually means).
- **Firebase windows differ from the API:** the Firebase console shows 30-day active users, the GA4 Data API has only 1, 7 and 28 days, so the long window always reads a bit lower (312 for 28 days vs 331 for 30 days on one app, 2026-11-29). Label it "28 days".
- **Ad revenue:** GA4 `totalAdRevenue` is an estimate from the SDK's `ad_impression` events; AdMob's report is the reference ($1.30 vs $1.38 over 28 days on one app, 2026-11-29). Prefer AdMob when both exist.
- **Installs:** Play installs, App Store units and GA4 `first_open` are different definitions. Show side by side. On a new app the gap is large: 33 Android first opens in GA4 (7 with source Google Play, 26 direct) against 3 total installs in Play Console (2026-12-27). Say it in the caption of the GA4 table ("First opens in GA4, not Play installs").
- **IAP:** RevenueCat revenue is gross. App Store Summary Sales gives both the customer price (gross) and developer proceeds (net): choose one and say which. Never add two sources for the same purchases. A store only knows its own platform, so choosing per platform is safe (App Store on iOS, Play sales reports on Android, GA4 estimate where a store cannot be read); RevenueCat's project total covers every platform, so it replaces all of them (decided 2026-12-26).
- **Timezones differ per source** (AdMob account or Los Angeles, GA4 property, RevenueCat UTC, Play vitals daily = Los Angeles). Store the timezone with each daily row.
- **Re-fetch the last 7 to 30 days** on every run: AdMob and stores revise recent days. Upsert on a unique key.
- **Per-user ratios across sources:** revenue per user and impressions per user divide ad revenue (AdMob) by users (GA4). If AdMob has a platform the GA4 streams do not cover (an iOS app with no iOS stream), the ratio is inflated. Show "–" with the reason, not a number (decided 2026-12-01).
- **Crash-free from GA4** (`crashAffectedUsers` per day ÷ daily users) is crash-free **user-days**, not Crashlytics' crash-free users over the window. Name it so, or users compare it with the Crashlytics figure and see a mismatch.

Console vs file comparisons for Play and App Store (which columns match the console, which do not): see references/sources.md, checked 2026-12-01.

### Showing numbers that may still change

Decided and tested 2026-12-01 in one dashboard (rendering only, no source behavior):

- Grey a window total and its change when **any** day in the window is not final, not only the last one: a 7-day total with one open day in the middle can still move.
- A share (conversion rate, crash-free rate) changes in **percentage points** ("+1.2 pts"), not percent of a percent.
- Alerts on small counts: a Poisson test alone flags 3 uninstalls against an expected 1. Also require the count to be at least 2× the expected value. For a rate fall (Wilson interval), also require a relative fall of at least 10%: on large samples a 2% fall is significant but not worth an alert.

## 4. Fetching daily rows correctly

- GA4 `active7DayUsers` with a `date` dimension is the 7 days ending on that row's date: the 1 and 7 day counts matched the Firebase console exactly (checked 2026-11-29).

Built and tested against documented response shapes on 2026-11-23. AdMob and GA4 then ran live the same day and matched their consoles to the cent (one day and 7 days); RevenueCat **not run live** (see the Charts note below).

- **Zero-fill only up to the newest day the source reported, and only additive metrics.** A day the source has not processed yet is missing, not zero. Drop days that have not ended in the source's timezone.
- Mark rows final only after a settle period (used: GA4 and AdMob 2 days, RevenueCat 3) and re-fetch the unsettled window every run. Look further back when a source is behind.
- Each figure ends at its own source's newest day. A total over several sources ends at the oldest of them; label it ("to Nov 20") instead of drawing a drop.
- GA4 `runReport`: leave `keepEmptyRows` off, paginate with `limit`/`offset`, read the property `timeZone` and `currencyCode` from property metadata. Filter by `streamId` for one app of a multi-app property; a stream with no rows simply does not appear. IAP: `grossPurchaseRevenue` (before refunds); ads: `totalAdRevenue`.
- GA4 engagement in the same `runReport` (ran live 2026-11-23, Data API v1beta): `sessions`, `userEngagementDuration` (seconds, foreground) and `crashAffectedUsers` worked beside `activeUsers`, `newUsers`, `active7DayUsers`, `active28DayUsers` and the two revenue metrics (9 metrics) with `date` and `streamId` dimensions. To match Firebase "per active user" (for example average engagement time), divide the window's sum by the distinct users of that window (`active7DayUsers` or `active28DayUsers` on the window's last day), not by summed daily users: on one app (checked 2026-11-29) user-days gave 27m, Firebase showed 48m36s, and sum ÷ distinct 28-day users gave Firebase's figure. Leave the ratio blank when the distinct count for that day is missing; never fall back to user-days under the same label. `crashAffectedUsers` counts users with an `app_exception` event on the row's day, so it is 0 for an app without Crashlytics: show "no crash data", not 100% crash-free, when the whole span is 0. Max metrics per request not checked in the docs (10 is the usual limit, not verified).
- A 403 from GA4 for a shared service account usually means the property was not shared with it: show "add the service account as Viewer", not "reconnect".
- Read the 403 body before calling it a permission problem. Google also answers 403 `PERMISSION_DENIED` when it is only rate limiting ("quota exceeded", `RESOURCE_EXHAUSTED`, `rateLimitExceeded`, `dailyLimitExceeded`): seen on the Play Developer API (androidpublisher, 2026-10-20), where telling the user to grant access again made them retry and spend more quota. **Not seen yet** on Cloud Storage, GA4 or AdMob, so match these markers for every Google API. An API turned off in the Cloud project (`SERVICE_DISABLED`, `accessNotConfigured`, "has not been used in project") is the operator's setup when the service account or OAuth client is yours. Both are plain retryable errors: never "reconnect" and never an access hint. Scan only the first few KB of the body.
- RevenueCat: one request per UTC day, paced about 2.6 s apart (≈25/min). On 429 wait the body's `backoff_ms`, else `Retry-After`, capped, at most a few retries.
- AdMob: exchange the refresh token, read the account's `reportingTimeZone` and `currencyCode` (`GET accounts/pub-…`), then `networkReport:generate` with dimensions `DATE`, `APP`, a `matchesAny` APP filter, metric `ESTIMATED_EARNINGS` (`microsValue / 1e6`). The publisher ID is the part of `ca-app-pub-X~Y` before `~`.
- AdMob funnel counts: add `AD_REQUESTS`, `MATCHED_REQUESTS`, `IMPRESSIONS`, `CLICKS` to the same report (no extra request). They come back as `integerValue`, a decimal string (checked live 2026-11-23, totals matched the console). Read each `MetricValue` by whichever field is set (`microsValue`, `integerValue`, `doubleValue`) and fail loudly on anything else, so a format change is not stored as 0. A metric left out of a row is 0 for that row; an empty value `{}` is handled the same way (defensive, **not seen live**). Store the counts, derive rates (match rate, show rate, eCPM) from the sums: rates cannot be added across days or apps.
- OAuth errors `invalid_grant`, `invalid_client`, `unauthorized_client` mean reconnect. Keep provider error text short and secret-free before storing it.
- Getting a refresh token from a CLI: OAuth client type "Desktop app", loopback redirect on `127.0.0.1` with PKCE, `access_type=offline` and `prompt=consent` (else no refresh token on a repeat consent), check `state`, time out, and **check the granted `scope`**: the consent screen lets the user untick it.

### Self-serve connect in a web app

Decided and tested against documented shapes on 2026-11-23, **not yet against the live APIs**.

- **A refresh token works only with the OAuth client that issued it.** Moving from a CLI "Desktop app" client to a "Web application" client means every existing AdMob connection must reconnect once. One Web client can serve both "Sign in with Google" and AdMob with one redirect URI; tell the two flows apart with a purpose stored next to `state` and the PKCE verifier (a short-lived HttpOnly cookie is enough, no table).
- AdMob: ask for `admob.readonly` only, with `access_type=offline` and `prompt=consent select_account` (AdMob may sit on another Google account than the one signed in). Check the granted scope and that a refresh token came back.
- `admob.readonly` is listed as a **non-sensitive** scope (Google Auth Platform, Data Access, checked 2026-11-23): no scope review and no CASA. Keep the consent screen "In production" (Testing refresh tokens expire after 7 days). Without "Verify branding" the consent screen shows the domain instead of the app name.
- If the web tier can only seal secrets (public key) and never open them, read everything the setup needs **during the callback**, with the short-lived access token: `GET /v1/accounts` (list field is `account`, at most one publisher, has `publisherId`) and `GET /v1/accounts/{pub}/apps` (list field `apps`, default page 10,000 apps; each app has `appId`, `platform` `IOS` or `ANDROID`, `linkedAppInfo.displayName` once linked to a store, else `manualAppInfo.displayName`). Read the list **before** storing the token, so a failure stores nothing. Then show a checklist of apps.
- Match a reconnect to the existing connection **by publisher** (its label, or the publisher part of the app IDs it feeds), never "any AdMob connection": a token of another publisher would break the old apps.
- Take the publisher for the checklist POST from the stored connection, never from the form, and accept only app IDs of that publisher.
- **A "Reconnect" button on a refused row** (decided and tested 2026-11-24, not yet run against a live refusal):
  - OAuth (AdMob): carry the clicked connection ID through the round trip, next to `state` and the verifier in the same short-lived cookie.
    - In the callback, re-read that connection scoped to the tenant and refuse a sign-in whose publisher differs ("Sign in with the Google account of pub-…").
    - Store the token **on that connection by ID**, not "the first one of this publisher": old data may hold two, and the row the user clicked would stay broken.
    - Skip the app checklist on a reconnect.
  - Pasted key (RevenueCat): a key box on the row with the connection ID hidden. Pass that connection's project as the wanted one, so a key that sees several projects needs no pick. Refuse a key that does not see it ("That key is for another project").
  - Service accounts (GA4, Play) need no Reconnect: there is no user credential to replace. A refusal there is an access problem, so map an auth error to a plain retryable error, not to "needs reconnect", or the row is stuck forever.
- RevenueCat v2 secret key, pasted: `GET /v2/projects` (needs `project_configuration:projects:read`) finds the project, then one `metrics/revenue` call for a single day proves the key can read revenue before anything is saved (401/403 there = missing `charts_metrics:overview:read`). `GET /v2/projects/{id}/apps` (`project_configuration:apps:read`, optional) gives store types for the platform: `app_store`, `mac_app_store` = iOS; `play_store`, `amazon` = Android. **Not verified:** whether a secret key always sees exactly one project.
- RevenueCat plan without Charts (seen 2026-11-23 on a legacy Free plan whose dashboard shows "Unlock Revenue chart"): `metrics/revenue` and `charts/revenue` answer `404 resource_missing` "App not found or not accessible", even with every chart scope, while `/projects`, `/apps`, `metrics/overview` and `charts/{name}/options` answer 200. So a 404 there is not a missing project: probe `metrics/overview` and, if it works, tell the user to check their plan has Charts. Do not show "did not respond, try again". Inferred from the locked chart and the docs, not confirmed by RevenueCat.
- Double submits: make the insert of the provider mapping the unique point (`UNIQUE (account, source, platform, external_id)`), insert with `ON CONFLICT DO NOTHING` or catch the unique error, and delete the unused connection or app the losing request created.

### Links back to each console

Let users open the source page behind a number to check it. URL forms that open one app, built from the ID the APIs give (checked in each console 2026-11-29):

- App Store Connect: `https://appstoreconnect.apple.com/apps/{Apple ID}/distribution`, the link its apps list uses.
- GA4: `https://analytics.google.com/analytics/web/#/p{property}/reports/intelligenthome`. It works without the account ID, which GA4 adds to the URL. There is no Firebase console link without the Firebase project ID, which the GA4 APIs do not give.
- AdMob: for app ID `ca-app-pub-{publisher}~{N}`, use `https://admob.google.com/v2/apps/{N}/overview`. The settings page shows the same N.
- Play Console: a link to one app needs Play's internal app ID (`/console/developers/{dev}/app/{app}/app-dashboard`), which no API gives; a package name in its place shows "An unexpected error". The number in a reports bucket named `pubsite_prod_{N}` was the developer account ID (the console's "Account ID") on the account checked; a `pubsite_prod_rev_{N}` bucket's number is not (seen 2026-12-18), and `https://play.google.com/console/developers/{N}/app-list` opens that account's app list with no account picker. Leave out `u/0` so Google picks the signed-in user. Checked 2026-11-29.
- RevenueCat: the API v2 project ID is `proj` + the console's short ID: `proje02dc441` is `/projects/e02dc441/overview` (Project settings shows it as "Used in our REST API v2 endpoints"). Checked 2026-11-29.
- Play store page as an icon source: only for public apps. An app in testing or not yet published answers 404 (checked 2026-11-29). On a public page the icon (`og:image`, `play-lh.googleusercontent.com`) sits about 1 MB into a ~1.2 MB page.
  - It works from Cloudflare Workers (checked 2026-12-30: 200 for two public apps, 404 of 1.6 KB for an unknown package). Decoding the 1.2 MB page and finding `og:image` took about 2 ms in Node, so on a 10 ms CPU plan read one page a run, and only for an app with no icon. Ending the image URL in `=s128` gives a 128 px square.
  - Do not tie the icon to download data. A new app's first store report comes a day or more after its page is live, so choosing the storefront from downloads leaves it without an icon. Until there are downloads, read the icon from a fixed storefront (`us`) and store no rating from it.
- Icon fallback for an app no source gives one: let the owner paste an image link. The icon in Play Console (right-click, copy image address) is an `lh3.googleusercontent.com` link that opens without sign-in, also for an app in closed testing; add `=s128` (replacing any `=w…-h…` suffix) for a 128px PNG of about 5 KB instead of the full image (checked 2026-11-29). Keep a "set by hand" flag so the next sync does not overwrite it.
- Showing a `googleusercontent.com` image on your own site: put `referrerpolicy="no-referrer"` on the `<img>`. With a Referer, Google sometimes answers with a non-image and Chrome blocks it (`net::ERR_BLOCKED_BY_ORB`); without one it loaded every time (Chrome, 2026-11-29). curl with a Referer got the image, so test in a browser.
- Validate the ID's form before building the URL, and open it with `target="_blank" rel="noopener noreferrer"`. Show no link on a total that sums several apps.

## 5. Currency

- Store the source currency on each money row. Convert to one display currency **before** summing (ad + IAP), and show the rate and its date.
- Frankfurter API **v2** covers VND and allows commercial use, no SLA (cache daily). API v1 and the ECB reference rates have only ~30 currencies, **no VND**.
- Frankfurter v2 `GET /v2/rates?base=USD` returns a JSON array of `{date, base, quote, rate}` with about 200 quotes, **including crypto codes longer than 3 letters** (AAVE, USDC...). Pass `quotes=` with the currencies in use, and skip non-ISO codes instead of failing the whole fetch (checked 2026-11-22).
- Store USD-based rates and convert X to Y as `amount / rate(X) * rate(Y)`; use the latest rate on or before the day, with a maximum age, and show the rate date.

## 6. Storage (Cloudflare D1 / SQLite)

- D1 enforces foreign keys by default; max 10 GB per database, not raisable.
- Tenant isolation without row-level security: child tables reference parents with a composite key `(account_id, id)`, so the database refuses a row that points at another tenant's app or connection. Test it with cross-tenant inserts that must fail with `FOREIGN KEY constraint failed`.
- Narrow daily metrics table, `WITHOUT ROWID`, primary key `(account_id, <source mapping id>, date, metric, dimension)` doubles as the upsert key.
- Query the date range with `mapping_id IN (SELECT ...)`, not a JOIN: on SQLite 3.45 the JOIN form scanned every metric of the account first (checked with `EXPLAIN QUERY PLAN`, no `ANALYZE` stats).
- Delete a tenant in steps (revoke tokens, delete secrets, delete metrics in batches, then the account row) with a `deleting` status to resume. One huge cascading DELETE may hit D1 limits (exact limit **not verified**).
- Bind each encrypted secret to its tenant and row with AES-GCM associated data; see the encrypted-row-binding skill.

## Not verified yet

- RevenueCat revenue: before or after refunds.
- GA4 `grossPurchaseRevenue` and store sandbox purchases: one app (2026-11-23) showed $2.50 IAP in GA4 over 28 days while RevenueCat showed $0 live and $12 sandbox. GA4 may count sandbox or test purchases; check before using GA4 as the IAP fallback.
- AdMob `networkReport`: whether days with no earnings come back as rows, and the exact `DATE` value format.

- Google Play bulk reports: timezone of the Date column, and whether past days get rewritten.
