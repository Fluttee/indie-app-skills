# Source details

Checked 2026-11-22. "Not verified" means not confirmed in an official source that day.

## Google Play

- Monthly CSV files in the bucket `pubsite_prod_<developer id>` (checked 2026-11-24 on one account: no `rev` in the name). Another, older developer account has `pubsite_prod_rev_<number>`, and that number is not its Play developer account ID (seen 2026-12-18). Both forms exist, so accept both and never build the name from the account ID. Copy the exact bucket URI from Play Console (Download reports > Statistics). An app with no monthly report yet (new, or no installs) shows "No monthly reports available" and has no "Copy Cloud Storage URI" button. The bucket is per developer account, so copy the URI from another app of that account (seen 2026-12-18). Updated about daily. Financial reports need "View financial data".
- Checked on real files 2026-11-24:
  - Encoding is **UTF-16LE with a BOM** (`FF FE`). Decode by BOM; fall back to UTF-8.
  - Installs: `stats/installs/installs_<package>_<YYYYMM>_overview.csv`, one row per day. Columns: Date, Package name, Daily Device Installs, Daily Device Uninstalls, Daily Device Upgrades, Total User Installs (was always 0), Daily User Installs, Daily User Uninstalls, Active Device Installs, Install events, Update events, Uninstall events. "Daily User Installs" matches the console's user acquisitions; "Active Device Installs" is a snapshot (do not sum over days).
  - Store listing: `stats/store_performance/store_performance_<package>_<YYYYMM>_country.csv`, **no overview file**. Columns: Date, Package name, Country / region, Store listing acquisitions, Store listing visitors, Store listing conversion rate. Sum countries per day; small countries come as "Other". An app with few visitors may have no store file at all: treat a 404 as no data.
  - Ratings (checked 2026-11-27 on one small app): `stats/ratings/ratings_<package>_<YYYYMM>_overview.csv`, plus `app_version`, `carrier`, `country`, `device`, `language`, `os_version` files. Overview columns: Date, Package Name, Daily Average Rating, Total Average Rating. **No rating count column.** The folder was missing until the account had a rated app (seen once), and the month had one row, on the day with a rating. Do not use Total from the country file: it said 0.0 where the overview said 5.0. Ratings from the reviews file showed up in the ratings file only days later (Play's help says 3 to 7 days). To show a store rating: take the newest row with Total from 1 to 5, read it on its own (a renamed column should cost only the rating, not the installs sync), and label it as an all-time average with no count. Not verified: that Total is the average of all ratings ever (the help says so), whether days and months without ratings get rows or files, and how it compares with the weighted rating on the store page.
  - Installs by country: `stats/installs/installs_<package>_<YYYYMM>_country.csv`, same columns as the overview plus `Country` after Package name, one row per day per country (checked 2026-11-26). `ZZ` is an unknown country. "Daily User Installs" summed over countries matched the overview file for the month checked. Unlike the store listing file, small apps get real country codes here (the store listing country file of the same small app was all "Other"). A full month is a few thousand lines: a plain line split that skips days outside the wanted range took about 3 ms, a generic CSV parser 20 to 50 ms (measured locally). On Cloudflare Workers, adding one day of the country file to a whole Play sync run moved its CPU from 30 to 31 ms (checked 2026-11-26).
  - Lag: installs ran 6 days behind, store listing 8 (more than the 1 to 2 days often quoted, and near the 3 to 7 days in Google's help). A dashboard that hides sources more than a week behind needs a separate window for Play.
  - Files exist from the first month the app has data.
- Reading with a service account: invite it in Play Console (Users and permissions) with "View app information and download bulk reports", Global. Scope `devstorage.read_only`, `GET storage/v1/b/<bucket>/o/<url-encoded path>?alt=media`. 403 = not invited, wrong bucket, or the grant has not reached the bucket yet: a service account invited minutes earlier still got 403 (seen 2026-11-24). RevenueCat's docs say Play permissions take 24 to 36 hours to apply; seen once: 403 right after the grant on 2026-12-23, readable the next day. Keep retrying on the normal schedule and do not tell the user to reconnect.
- Listing the apps in a bucket (no package typing): `GET storage/v1/b/<bucket>/o?prefix=stats/installs/installs_&matchGlob=stats/installs/installs_*_{<YYYYMM>,<YYYYMM>}_overview.csv&fields=items(name),nextPageToken`, with this month and last month (early in a month the new file may not exist yet), then take the package from the name. **Follow `nextPageToken`, whatever `maxResults` says:** with `matchGlob`, a page holds only the matches among the files Google looked through. A bucket with 38 apps came in 5 pages of 2 to 20 names, so reading one page showed 10 apps and no error (seen 2026-12-24). Asking for both months in one glob takes the same 5 pages as one month. Works on a Play bucket with a service account (checked 2026-12-24). 403 = no access yet, 404 = no such bucket.
- In-app purchases: `sales/salesreport_<YYYYMM>.zip` in the same bucket, one file a month for the whole developer account (checked on one real file with one sale, 2026-12-26). Needs "View financial data" (Global) on top of the bulk reports permission.
  - The zip holds one CSV, **UTF-8 without a BOM** (the statistics files are UTF-16). Dates are UTC. Numbers are quoted with thousands commas (`"104,211.00"`).
  - Charged Amount = Item Price + Taxes Collected: what the buyer paid, tax included, before Google's fee. GA4's figure for the same purchase was close to Item Price (before tax), so the two differ by the tax.
  - Play Console listed only the month that had a sale. A missing month can mean no sales or no permission, so list `prefix=sales/` and open a file first, and switch an app from GA4 to Play only after that worked. Otherwise every account without the permission loses its number.
  - Google's help: a sale is in the file within 3 to 7 days, and a refund is a line of its own. Read the whole month again on each run.
  - Not verified: the refund lines' status text and sign, whether license testers' purchases are in the file, and what the bucket answers without the financial permission.
  - On Cloudflare Workers, `fflate` (`unzipSync` with a `filter` on `originalSize`) reads the zip: the platform's own `DecompressionStream` does not read the zip container.
- Not verified: the timezone of the Date column (the Statistics help page says installs are in Pacific Time), and whether Play rewrites past days in a month file.
- Bulk files vs Play Console, one small app, 28 days (checked 2026-12-01):
  - "Daily User Installs" summed: 30. Console User acquisition: 31. Close enough to label the same.
  - "Daily User Uninstalls" summed: 48. Console Statistics "User loss" (metric id `USER_LOST`): 53. Different definitions: do not label the file figure "User loss". What User loss adds is not verified.
  - "Active Device Installs" on the last day: 40. Console "Installed audience": 38. Label it "active devices", not installed audience.
  - Store listing visitors summed from the country file: 104. Console Store listings Visitors: 115. Per week the gap was 0 to 7 visitors, largest in weeks whose rows were last read days earlier, so the file seemed to fill in after the first read. Checked 2026-12-18, after a full re-read: the Oct and Nov files still sum to 104, and the traffic_source file gives the same 104. So the file does not fill in later. The console's visitor count is computed another way (how is not verified). Label it "store visitors (Play reports)" and do not expect it to match the console.
  - Installs by country: rows exist only for the days a sync read, so a country table over 28 days is short until the whole window has been read once.
- Console URLs that open one report for a date range (checked 2026-12-01): Statistics takes the metric from its menu (the id in the URL, for example `USER_LOST`); Store listings takes `?metric=METRIC_ACQUISITION&dateRange=YYYY_M_D-YYYY_M_D` (unpadded month and day). The path `store-performance` redirects to the dashboard.
- `reviews.list` (Android Publisher API) returns only reviews created or modified in the **last week**. Older reviews: CSV from the console.
- Play Developer Reporting API: `crashRateMetricSet`, `anrRateMetricSet`, scope `playdeveloperreporting`, works with a service account invited in Play Console (no Cloud project link needed). DAILY aggregation uses America/Los_Angeles only, HOURLY uses UTC only. Checked with a service account on 2026-11-26:
  - "View app quality information" comes with "View app information and download bulk reports" (shown ticked and greyed). The Cloud project that owns the service account must enable the Play Developer Reporting API. One token asked for both `devstorage.read_only` and `playdeveloperreporting` works for both.
  - `GET v1beta1/apps:search` lists the apps the caller can read. An app it cannot read answers 404.
  - `GET apps/<package>/<metricSet>` gives `freshnessInfo`. DAILY `latestEndTime` was 2 to 3 days back. `endTime` in `:query` is exclusive, and an `endTime` after the freshness answers 400: read the freshness first.
  - History goes back exactly 3 years; an earlier `startTime` answers 400. Every day in range has a row.
  - One `:query` returns the daily rate, the 28-day user-weighted rate and `distinctUsers`.
  - Apps with few users get `0.0000` and `distinctUsers` `10` on every day, even a draft app nobody installed and days before the app existed, while Play Console shows "Data unavailable". Treat `distinctUsers` at 10 or less as no data. Where the threshold sits: not verified.

## GA4 Data API

- The property's data retention setting (2 or 14 months) affects only explorations and funnels, not aggregated reports. No lookback cap found for `runReport`.
- Quotas are per property **and** per (project, property) pair, not one pool for the Cloud project. Standard property: 200,000 tokens/day, 40,000 tokens/hour, 14,000 tokens/hour per project per property, 10 concurrent requests. Most requests cost 10 tokens or fewer. Daily buckets reset at midnight Pacific.
- 10 server errors (500/503) per project per property per hour blocks every call from that project to that property: stop early on server errors, do not retry in a burst.
- `ad_impression` revenue appears only if the app links AdMob to Firebase; it is an estimate.

## Google Search Console API

Checked with a real call on one small Domain property, 2026-12-29. Enable `searchconsole.googleapis.com` in the Cloud project that owns the service account.

- A service account works without OAuth or domain-wide delegation: add its email in Search Console (Settings, Users and permissions) as Restricted, the lowest level. Google's docs did not say so; the live read did.
- `GET webmasters/v3/sites` lists the properties the account was added to, so the user picks instead of typing. Skip `permissionLevel` `siteUnverifiedUser`.
- `POST webmasters/v3/sites/<url-encoded siteUrl>/searchAnalytics/query` with `dimensions: ["date"]` gives clicks, impressions, CTR and position per day. Days are Pacific.
- Two differences from the docs: a day with no impressions **is returned**, with position 0 (store it as null, not as rank 0), and with `dataState: "all"` the metadata key is `firstIncompleteDate`, not `first_incomplete_date`. Rows from that day on can still change.
- Never average daily CTR or position. CTR = sum of clicks / sum of impressions. Position = sum(position x impressions) / sum of impressions. Lower is better, so a rise is bad news.
- Do not add properties together: a Domain property and a URL-prefix property of the same site count the same click.
- The API returns top rows only, so a sum over queries is not the site's total: ask by date for totals.
- Not verified: how far back data goes (16 months is often quoted), and how these totals compare with the Performance report on a larger site.

## AdMob API v1

- `accounts.networkReport.generate` and `accounts.mediationReport.generate`, scopes `admob.readonly` or `admob.report`.
- Max 100,000 rows per request. `mediationReport` requires `timeZone` America/Los_Angeles. Third-party estimated earnings are 0 before 2019-10-20.
- Revenue settles about 72 hours later; the API exposes no finalized number.
- No documented maximum lookback (the `DateRange` page was not read).
- OAuth apps in "Testing" get refresh tokens that expire after 7 days; publish to "In production". Unverified apps are capped at 100 users.

## App Store Connect API

- `GET /v1/salesReports`: required `filter[frequency]`, `filter[reportType]`, `filter[reportSubType]`, `filter[vendorNumber]`; response is gzip. Team key only.
- Retention: daily, weekly and monthly Sales and Trends reports are kept **1 year**, yearly 10 years, and are not regenerated after that. Store what you fetch. A new connection can backfill about 365 days.
- Roles allowed to call it: no official list. A key with App Manager + Finance reads it (2026-11-26). Admin and Sales alone: not verified.
- No endpoint returns the calling key's role. `GET /v1/users` answers 200 to a non-Admin key too (App Manager + Finance, 2026-11-26): it cannot tell an Admin key apart.
- Listing the team's apps: `GET /v1/apps?limit=200&fields[apps]=name` with the same JWT (no scope claim) returns every app of the team, apps with no downloads too (App Manager + Finance key, 63 apps, 2026-11-26). One page holds up to 200; follow `links.next` for more. A Sales-only key: not verified, so fall back to the Apple IDs seen in the daily sales reports.
- A stored key cannot be reopened by a web handler that only seals secrets: read the app list while the uploaded key is at hand and store it (IDs and names only).
- Customer Reviews exist in the API index; required role not verified.
- Summary Sales report, checked in Apple's docs on 2026-11-25:
  - The API table lists version `1_0` for `SALES` / `SUMMARY` / `DAILY` (also WEEKLY, MONTHLY, YEARLY). The help page describes the columns of version `1_3`, but the API refuses `1_3` with a 400 saying the latest is `1_1` (real key, 2026-11-25). `1_0` has 28 columns; `1_1` adds `Contingent App Name`. Read columns by header name.
  - One file per day for **every app of the team**: count requests per connection, not per app. The hourly limit per key comes in the `X-Rate-Limit` header (`user-hour-lim`); the docs' example shows 3,500 and says actual limits vary. 429 is `RATE_LIMIT_EXCEEDED`.
  - Days are **Pacific Time**, 12:00 a.m. to 11:59 p.m. PT. A day's report is out the next day, generally by 8 a.m. PT.
  - Columns used for downloads: `Apple Identifier` (the app's Apple ID), `Product Type Identifier`, `Units` (decimal, negative for refunds), `Begin Date` (MM/DD/YYYY). Rows are split by country, version and device: sum them.
  - Product types: first-time download `1`, `1-B`, `F1-B`, `1E`, `1EP`, `1EU`, `1F`, `1T`, `F1`; redownload `3`, `3F`; update `7`, `7F`, `7T`, `F7`. In-App Purchases (`IA1`, `IAY`, ...) carry their own Apple Identifier, not the app's.
  - In-app purchase money in the same report (Apple's help pages, read 2026-12-26; the amount matched one real VND purchase that day, refunds not seen yet):
    - Types `IA1`, `IA9`, `IAY` (also with `-M`) and `FI1`. `IA3` is a restore: no money.
    - Amount = `Units` x absolute `Customer Price`. The price is per unit, tax included, in `Customer Currency`. A refund has **both** negative, so the plain product would add it.
    - The row names its app only by `Parent Identifier`, the app's **SKU**. Learn SKU to Apple ID from the download rows (`SKU` next to `Apple Identifier`); for an app that sold without a download row, ask `GET /v1/apps?filter[id]=...&fields[apps]=sku` (not run with a real key yet).
    - One day mixes many currencies: convert each row by the day's rate before adding. Missing price, rate or owner: store no row, never a 0.
    - Not said in the pages: whether sandbox and TestFlight purchases are left out. One day with a likely test purchase in GA4 read 0 here, so probably yes.
    - The report's day can differ from the purchase time in Pacific Time: one purchase came a day later than computed (cause not known).
  - The `INSTALLS` report type stopped getting new reports on 2026-11-04, with no replacement.
  - Summary Sales vs App Analytics, one new app, 28 days (checked 2026-12-01): first-time downloads 170 vs 171 (close). Redownloads 8 vs 6 and updates 72 vs 109: they do not match, so label them as Sales report counts, not as the App Analytics figures. App Analytics opens a custom range with `dateSpec=r%3AYYYYMMDD%3AYYYYMMDD`; `dateSpec=d28` falls back to 90 days.
- What a 404 means (real key, 2026-11-25; the API page lists no 404): read the `detail`.
  - `There were no sales for the date specified.`: the vendor number sold nothing that day. Store 0 for every app.
  - `Report is not available yet. Daily reports for the Americas are available by 5 am Pacific Time; ...`: the day is not out. Store nothing.
  - Store nothing for any other 404.
- Vendor numbers (real key, 2026-11-25): one Apple account can have **several** (the menu at the top left of Payments and Financial Reports, one per legal entity or person). A vendor number of the account that has no sales answers the "no sales" 404 for every day, monthly and yearly too. One that does not exist answers **500** `UNEXPECTED_ERROR`, not 403. So a wrong vendor number looks like "no sales" or like an outage: catch it when connecting.
- Connecting (decided 2026-11-25, not yet run with a real key): one connection per vendor number (the team), apps added by Apple ID. A new `.p8` comes with a new key ID, so store the key and the key ID (the JWT `kid`) in one write, never in two. Check a new key from **two days back in Pacific Time** (sure to be out), going back up to 7 days until a report lists the Apple ID (seen live: a small app had days with no rows). 401 = wrong key ID or issuer, 403 = no access to sales reports (inferred), 500 = a vendor number that does not exist (seen live). No report in 7 days: refuse and ask for the vendor number with sales, since storing 0 every day would hide the mistake. A report found but never the Apple ID: save but warn.
- Rating and icon from the public App Store page (no key needed):
  - `https://apps.apple.com/{cc}/app/id{Apple ID}` answers 301 to `/{cc}/app/{slug}/id{Apple ID}`. Follow it only while it stays on apps.apple.com. A 404 means the app is not on that storefront.
  - Apple's page can answer 429 to Cloudflare Workers (seen once, 2026-12-30, when it had answered 200 before). Treat it as "try next run", not as a failed sync.
  - The page has a `<script type="application/ld+json">` with `"@type":"SoftwareApplication"`. Its `aggregateRating` (`ratingValue`, `reviewCount`) is the rating; the block is missing when nobody rated the app. Ratings are per storefront: read the country with the most units in the sales report. The block sat near the top of the page (about byte 5,500 of 770 KB, 2026-11-29), so reading the first 64 KB and cancelling the body is enough.
  - The same block's `image` is the app icon on a 1200x630 card: `https://is1-ssl.mzstatic.com/image/thumb/…/AppIcon….png/1200x630wa.png`. Replacing the last segment with `128x128bb.png` gives the square icon (200 `image/png`, 2026-11-29). `og:image` is a generic placeholder, not the icon.
  - Check the host (`is{n}-ssl.mzstatic.com`, https, path characters only) before storing the URL for an `<img>`. Write the icon only when it changed, if a write drops a page cache. Of two listings merged into one app (iPhone and iPad), let one source set it, or the icon swaps every run.
  - The iTunes lookup API (`itunes.apple.com/lookup`) answered 403 from Cloudflare Workers (2026-11-29). Not verified: whether that holds from every Workers location.
- CPU on Workers Free (10 ms): unzipping and reading a team's report took about 0.25 to 0.5 ms a day in Node for 100 to 500 rows (2026-11-25, not measured on Workers). Cut only the 4 needed cells out of each line (`indexOf('\t')`), not `split('\t')` of all 28: that halved the parse time. Cap the **reports read** per run (10 was chosen), not the days: a 404 day costs only the request, and a day cap lets a run of 404 days at the start of every window stall the sync when the next window starts from the newest stored day.

## RevenueCat API v2

- `GET /v2/projects/{id}/metrics/overview` (MRR, 28-day revenue, active subscriptions, new customers) has no daily series. Use the charts endpoint (`charts_metrics:charts:read`, resolutions day to year, no documented max range).
- Charts need a plan that includes them; on a plan that locks Charts the metrics/revenue and charts endpoints answer 404 (see SKILL.md section 4).
- About 25 requests per minute. The last day can be partial. Revenue is gross (before store fees and taxes).
- Scheduled Data Exports (S3, GCS, Azure, email) are per transaction with customer-level data. Avoid them if you must store only aggregates.

## Ad mediation networks

- AppLovin MAX Revenue Reporting API: `https://r.applovin.com/maxReport`, columns include `day`, `application`, `network`. Auth is the Report Key **in the query string**: keep request URLs out of logs. Only the last **45 days**: poll daily and keep history.
- Unity LevelPlay Reporting API: `platform.ironsrc.com/levelPlay/reporting/v1`, 8,000 requests/hour. Auth flow (secret key + refresh token to a 24-hour bearer): not verified.

## Ad spend

- Google Ads API: scope `adwords` has **no read-only variant**. Needs a developer token; access levels Test, Explorer (2,880 operations/day), Basic (15,000/day), Standard (unlimited, manual review). Sensitive vs restricted classification: not verified.
- Apple Ads: Campaign Management API sunsets **2027-01-26**; build on the Apple Ads Platform API (ES256 client-secret JWT, `client_credentials`, scope `searchadsorg`, 1-hour token). A third-party provider must register an OAuth app with Apple by email, and each ad account can grant only one provider at a time. Spend per app per day endpoint: not verified.

## Exchange rates

- Frankfurter v2 (`https://api.frankfurter.dev/v2/rates?base=USD&quotes=...&from=...&to=...`, no key) had rates for the 42 store currencies tried, among them VND, NGN, KZT, TZS, PKR and EGP (2026-12-26). One unknown code (`XXX`) makes the whole request answer 422, so drop codes it does not know.

## Sources

- https://support.google.com/googleplay/android-developer/answer/6135870
- https://developers.google.com/android-publisher/reply-to-reviews
- https://developers.google.com/play/developer/reporting/overview
- https://developers.google.com/analytics/devguides/reporting/data/v1/quotas
- https://support.google.com/analytics/answer/7667196
- https://developers.google.com/webmaster-tools/v1/searchanalytics/query
- https://developers.google.com/admob/api/v1/reference/rest/v1/accounts.mediationReport/generate
- https://developer.apple.com/documentation/appstoreconnectapi/get-v1-salesreports
- https://developer.apple.com/documentation/appstoreconnectapi/sales-and-finance
- https://developer.apple.com/help/app-store-connect/reference/sales-and-trends-reports-availability
- App Store Connect help: "Summary Sales Report" and "Product type identifiers"
- https://www.revenuecat.com/docs/api-v2/charts-and-metrics
- https://www.revenuecat.com/docs/integrations/scheduled-data-exports
- https://support.applovin.com/en/reporting-apis/revenue-reporting-api
- https://docs.unity.com/grow/levelplay/platform/api/reporting
- https://developers.google.com/google-ads/api/docs/api-policy/access-levels
- https://developer.apple.com/documentation/apple-ads-platform-api/implementing-oauth-for-the-apple-ads-platform-api
- https://developers.cloudflare.com/d1/platform/limits/
- https://developers.cloudflare.com/d1/sql-api/foreign-keys/
- https://frankfurter.dev
