# Source details

Checked 2026-11-22. "Not verified" means not confirmed in an official source that day.

## Google Play

- Monthly CSV files in `pubsite_prod_rev_*`, updated daily, **UTF-16** (convert to UTF-8). Financial reports need "View financial data". Data lags 1 to 2 days.
- How far back the files go: not verified.
- `reviews.list` (Android Publisher API) returns only reviews created or modified in the **last week**. Older reviews: CSV from the console.
- Play Developer Reporting API: `crashRateMetricSet`, `anrRateMetricSet`, scope `playdeveloperreporting`, works with a service account invited in Play Console (no Cloud project link needed). DAILY aggregation uses America/Los_Angeles only, HOURLY uses UTC only. Permission "View app quality information": not verified.

## GA4 Data API

- The property's data retention setting (2 or 14 months) affects only explorations and funnels, not aggregated reports. No lookback cap found for `runReport`.
- Quotas are per property **and** per (project, property) pair, not one pool for the Cloud project. Standard property: 200,000 tokens/day, 40,000 tokens/hour, 14,000 tokens/hour per project per property, 10 concurrent requests. Most requests cost 10 tokens or fewer. Daily buckets reset at midnight Pacific.
- 10 server errors (500/503) per project per property per hour blocks every call from that project to that property: stop early on server errors, do not retry in a burst.
- `ad_impression` revenue appears only if the app links AdMob to Firebase; it is an estimate.

## AdMob API v1

- `accounts.networkReport.generate` and `accounts.mediationReport.generate`, scopes `admob.readonly` or `admob.report`.
- Max 100,000 rows per request. `mediationReport` requires `timeZone` America/Los_Angeles. Third-party estimated earnings are 0 before 2019-10-20.
- Revenue settles about 72 hours later; the API exposes no finalized number.
- No documented maximum lookback (the `DateRange` page was not read).
- OAuth apps in "Testing" get refresh tokens that expire after 7 days; publish to "In production". Unverified apps are capped at 100 users.

## App Store Connect API

- `GET /v1/salesReports`: required `filter[frequency]`, `filter[reportType]`, `filter[reportSubType]`, `filter[vendorNumber]`; response is gzip. Team key only.
- Retention: daily, weekly and monthly Sales and Trends reports are kept **1 year**, yearly 10 years, and are not regenerated after that. Store what you fetch. A new connection can backfill about 365 days.
- Roles allowed to call it: no official list; by the role descriptions Admin, Finance and Sales (inferred).
- No endpoint returns the calling key's role.
- Customer Reviews exist in the API index; required role not verified.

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

## Sources

- https://support.google.com/googleplay/android-developer/answer/6135870
- https://developers.google.com/android-publisher/reply-to-reviews
- https://developers.google.com/play/developer/reporting/overview
- https://developers.google.com/analytics/devguides/reporting/data/v1/quotas
- https://support.google.com/analytics/answer/7667196
- https://developers.google.com/admob/api/v1/reference/rest/v1/accounts.mediationReport/generate
- https://developer.apple.com/documentation/appstoreconnectapi/get-v1-salesreports
- https://developer.apple.com/documentation/appstoreconnectapi/sales-and-finance
- https://developer.apple.com/help/app-store-connect/reference/sales-and-trends-reports-availability
- https://www.revenuecat.com/docs/api-v2/charts-and-metrics
- https://www.revenuecat.com/docs/integrations/scheduled-data-exports
- https://support.applovin.com/en/reporting-apis/revenue-reporting-api
- https://docs.unity.com/grow/levelplay/platform/api/reporting
- https://developers.google.com/google-ads/api/docs/api-policy/access-levels
- https://developer.apple.com/documentation/apple-ads-platform-api/implementing-oauth-for-the-apple-ads-platform-api
- https://developers.cloudflare.com/d1/platform/limits/
- https://developers.cloudflare.com/d1/sql-api/foreign-keys/
- https://frankfurter.dev
