---
name: traffic-source-tracking
description: Measure where users come from for an app and its marketing website - web visits per day and per source, installs per channel on Google Play and the App Store, and channels that have no clickable link. Covers one tagged link per channel, a share page that forwards utm_source to the Play referrer, App Store campaign links (pt and ct), reading Cloudflare Web Analytics, adding a separate GA4 property for the website without mixing it into the app's Firebase reports, the privacy-page text, and a monthly baseline. Use when the owner asks "user đến từ đâu", "track nguồn", "đo kênh nào hiệu quả", "where do my users come from", "add Google Analytics to the site", "campaign link iOS", or before a marketing push across several channels.
---

# Traffic source tracking

Four questions, four places to read them. None of them names a person: every tool here counts groups (source, page, device, country), and an app without a login cannot join a web visitor to an app user.

| Question | Where it is measured | Works on |
| --- | --- | --- |
| How many people open the site, from where, which day | Cloudflare Web Analytics (no setup if the site is on Cloudflare), GA4 web for per-post sources | Web |
| Which channel brings Android installs | Play install referrer from a tagged link, read in Play Console and Firebase "First user source" | Android |
| Which channel brings iOS installs | App Store campaign link (`pt` + `ct`), read in App Store Connect App Analytics | iOS |
| Channels with no clickable link (short videos, word of mouth, teachers) | A per-channel QR, or an in-app "how did you hear about us" question | Both |

## 1. One tagged link per channel

- Give every channel one short source name: lowercase, digits and `_`, at most 32 characters (`fb_group`, `threads`, `youtube`, `web_qr`, `app_share`). Keep the list in the project's marketing doc and reuse it everywhere.
- Put the tag on every link a post carries, not only the download link: blog and guide links get `?utm_source=<channel>` too, otherwise the web visit from that post is counted as direct (section 3).
- Store links go through one share page on the site (for example `/app?utm_source=<channel>`). The page lowercases the value, checks it against `^[a-z0-9_.-]{1,32}$` (the dot matters: other sites tag links with names such as `chatgpt.com`) and forwards it: Google Play as `&referrer=utm_source%3D<channel>`, App Store as `&ct=<channel>` with the account's `pt` (section 2). Details of the share page, App Links and in-app browsers are in `landing-page-seo` section 7 and `web-app-install-banner`.
- Keep the source for the whole visit, or a visitor who lands on a blog post and taps a store button later is counted as the site itself (section 1b).
- A portfolio or sister site that links to the apps adds its own source to its store links at build time, and to the app's website link, which passes it on. Keep JSON-LD and `llms.txt` links plain.
- A QR on a video end card or poster encodes the same share link with its own source, so a scan is still counted.
- Without `utm_medium`, GA4 puts these visits under the default channel "Unassigned". Reading the "Session source" dimension is enough for a small team, and links stay short.

## 1b. Keep the source while the visitor moves between pages

Built and checked in headless Chrome 2026-12-16 on a static site, not on a real phone:

- One small script in `<head>` reads the UTM values, keeps them in `sessionStorage` and rewrites the store buttons, the install banner and the share page's jump. Fixed store links in the HTML stay as the fallback, so pages without UTM values do not change.
- A ready script with these rules: [references/store-links.js](references/store-links.js). Set the two store URLs and the token. The page code that redirects or rewrites buttons asks `window.storeLinks` for the links (used on three static sites, same browser checks, 2026-12-16).
- No `?.`, `??` or `catch {}` without `(error)` in a script the share page's jump needs: an old Android browser skips the whole file, and the phone stays on the page.
- The home page with no UTM values can count as the site's own source (`web_home`), so its installs do not land in "direct". Keep the share page plain.
- The site's own buttons often link to the share page with their own source (`web_nav`, `web_hero`). Give them one prefix and never let that prefix replace an outside source, or the header button erases the channel.
- A new outside link replaces the saved one. Check the saved value with the same rules as the URL: bad or old content must not reach a link.
- The share page jumps to the store from an inline script, so the file that builds the links must load before it, with plain store links as the fallback when it fails to load.
- An in-app browser's "copy link" and "open in Chrome" start a new session in another browser. Put the saved values on that link, and remove all `utm_*` of the current URL first so two links do not mix.
- Play `referrer`: encode the whole query once (`encodeURIComponent('utm_source=a&utm_content=b')`).
- Send a GA4 event on store taps with the source the link carries. Do not name the parameter `source`: use another name such as `link_source` and register it as an event-scoped custom dimension. Phones that jump from the share page leave before the tag loads, so this event misses them: count those in the stores.

## 2. App Store campaign links (iOS installs)

Checked against Apple's App Store Connect Analytics help on 2026-12-03:

- A campaign link is the App Store product URL plus `pt=<provider token>` and `ct=<campaign token>` (and `mt=8`). `pt` identifies the developer account and is the same for all its campaigns, so an app transferred to another account needs the new account's `pt`. `ct` is the campaign, one per channel. A campaign token is at most 30 characters (help page and the counter in the dialog, 2026-12-16).
- The provider token appears only after generating a campaign link once in App Store Connect (the app, Analytics, Acquisition, Campaigns, the + button). The link shows up while typing the name, nothing has to be saved. There is no API for campaign links, so generate one by hand, copy `pt`, and build the other links in code.
- Both tokens are needed for a campaign to show, and only after at least 5 Apple accounts installed from it (dialog text, 2026-12-16).
- The product URL with a country works too: `https://apps.apple.com/<country>/app/id<id>?pt=..&ct=..&mt=8` redirects to the full page and keeps `pt` and `ct`.
- App Analytics reports impressions, product page views and downloads per `ct`. The link opens the viewer's own storefront whatever country the link names.
- Smart App Banners and StoreKit product pages (SKOverlay, SKStoreProductViewController) can carry the same tokens. Apple's docs do not show the exact Smart App Banner meta format (open developer forum question, 2026), so test before relying on it.
- A first-time download counts when it happens within 24 hours of using the link (Apple help page, read 2026-12-16).
- Not verified: whether only users who share analytics with developers are counted (App Analytics data in general is opt-in). Expect smaller numbers than Play Console.
- The App Store link in the share page must carry `ct` as well, or iOS installs from every channel land in "App Referrer" or "Web Referrer" without a campaign.
- Safari's Smart App Banner is a separate path: without tokens its installs have no campaign, whatever the page's store links carry. Apple's help says to add `pt` and `ct` to it but not how. Developers on Apple's forum write `<meta name="apple-itunes-app" content="app-id=<id>, affiliate-data=pt=<token>&amp;ct=<campaign>&amp;mt=8">` (read 2026-12-16, not verified here; one of them saw no data).

### Microsoft Store

Add `cid=<campaign>` to the listing link: `https://apps.microsoft.com/detail/<product id>?cid=<campaign>`. At most 100 characters, no account token needed. Partner Center shows page views and installs per campaign in the acquisition reports (search summary of Microsoft Learn, "Create a custom app promotion campaign", 2026-12-24; not yet seen with real data).

### Read App Store campaigns by code: Analytics Reports API

Apple's docs, read 2026-12-17. The reader was built and tested on made-up files only: check report names and the file format on the first real one.

- The sales reports API has no source, so this is the only API with one. It needs turning on once per app: `POST /v1/analyticsReportRequests` with `accessType: ONGOING` and an **Admin** key. Make the key, run the call, revoke it. Admin, Sales and Reports and Finance keys can read the reports.
- The first report comes 1 to 2 days later. A request nobody reads stops (`stoppedDueToInactivity`) and must be made again. `ONE_TIME_SNAPSHOT` gives older days.
- Path: app, `analyticsReportRequests`, `reports`, `instances` (one per `processingDate`), `segments` (signed links that live 5 minutes: do not send the API token to them).
- A newer instance replaces the days it holds. Adding instances together counts twice. Daily numbers are complete after 2 days.
- `Source Type` (App Store search, browse, app referrer, web referrer) is in the Standard downloads report. `Campaign` is only in the Detailed one, which leaves out values under 5 users and adds small noise, so read campaigns by week, not by day.
- Count `First-time download` rows only, and keep the result apart from GA4 new users and sales units: three different counts.
- The docs do not state the report's exact name, the separator or the date format. Find columns by header name and fail with the header in the message when one is missing.

## 3. Website visits

### Cloudflare Web Analytics (read first)

Visits tab, filter "Exclude bots", pick the range (checked 2026-12-03):

- Gives visits per day, referrer host, path, country, OS, device and browser.
- Ranges such as 30 days show rounded numbers (5.2k, 100) and a stepped daily chart: treat them as estimates and use 24 hours for an exact count.
- Visits from in-app browsers (Facebook, Messenger, Zalo, TikTok) often arrive with no referrer and land in "None (direct)". A social channel can look ten times smaller than it is.
- No UTM and no custom events: Cloudflare's FAQ says query strings are not logged, and the script strips the query and the fragment from the page URL before sending (read 2026-12-16).
- **A strict CSP blocks it silently.** With automatic setup the script is in the HTML, but `script-src 'self'` stops it and no visit is counted. Allow `https://static.cloudflareinsights.com` in `script-src` (the host alone: the injected URL has a version after `beacon.min.js/`, which an exact-path source does not match) and `'self'` in `connect-src` (it posts to `/cdn-cgi/rum` on the same host; the manual snippet posts to `cloudflareinsights.com`). A `<meta>` CSP on the page needs the script host too.
- `Referrer-Policy: no-referrer` can stay: the post still carries `Origin`, and Cloudflare answered 204 (checked live 2026-12-16).
- The Free plan has no path rules, so automatic setup reaches every page and subdomain of the zone. Keep it off pages whose URL holds a secret (a sign-in code or device link in the fragment) with a stricter CSP on those paths.
- Check before a deploy: in Playwright, route the live origin to the local build with its new headers, add the live script tag, let `/cdn-cgi/` through, and look for a 204 from `/cdn-cgi/rum`. Each run counts as a real visit. Right after a deploy one page can still show the old headers for a moment: check again before digging.
- GA4 sets a cookie. For a site with visitors in the EU that usually means a consent banner, so start with Web Analytics and add GA4 only when campaigns need comparing.

### GA4 for the website (when per-post sources matter)

Decided and set up 2026-12-03 for a site whose app already reports to a Firebase GA4 property:

1. **Separate property, same GA4 account.** A web stream inside the app's property mixes web users into the app's active-user totals, and every saved exploration then needs a platform filter. Web and app users are not joined without a login anyway.
2. Create the property: name it after the domain plus "web", local time zone and currency, then add a Web stream for the live URL with enhanced measurement on (outbound clicks show store-button taps).
3. Settings the create flow left at defaults: event data retention is 2 months, raise it to 14 in Data retention. Google signals stays off unless turned on, leave it off.
4. The "Set up a Google tag" panel offered a `gtm.js?id=GTM-...` container snippet with only `gtag('js')` and no `config`. Whether it sends page views without more container setup was not verified, so use plain `gtag/js?id=G-...` with `gtag('config', 'G-...')`, which does.
5. Load it from one small file after the theme script on every page, including the template layout: [references/ga4-web-loader.js](references/ga4-web-loader.js). It skips other hosts (localhost, previews) and pages the app opens in its in-app browser, so app users reading the privacy page are not counted as web visitors. Add the file to the build's copy list, asset versioning and cache headers like the other root scripts. New hand-written pages must add the line too.
6. Privacy page, analytics section: say the site uses Google Analytics to see where visitors come from and which pages they read, that it sets the `_ga` cookie, that it is not used for ads, how long data is kept, and that the cookie can be blocked in the browser. Bump the page's update date and its sitemap `lastmod`. The owner chose no consent banner (common for small sites in Vietnam). The 2025 Vietnamese personal data law was not checked for whether one is required.
7. Verify after deploy: open the live site with `?utm_source=test_ga4`, check the network panel for a `g/collect` request with `en=page_view` and the right `tid`, then GA4 Realtime. With an ad blocker, the request to google-analytics.com was blocked and the tag retried through `www.google.com/g/collect` (204), which still counted. "First user source" in Realtime fills in later.

## 4. App side

- Firebase Analytics reads the Play install referrer by itself, so "First user source" splits Android installs by `utm_source`. On iOS nearly everything shows as direct.
- For a small app, read Android sources from GA4, not Play. Checked 2026-12-10 on an app with about 20 to 65 store installs a month:
  - Play's monthly `stats/store_performance/store_performance_<package>_<yyyyMM>_traffic_source.csv` (columns Traffic source, Search term, UTM source, UTM campaign, acquisitions, visitors) put every row under `Other`.
  - GA4 User acquisition, "First user source / medium" with a secondary dimension "Platform", listed sources with only 1 new user (`web_banner`, `fb_group`, `web_qr`...). On iOS, every new user was `(direct)`.
  - The bucket files come gzip-compressed and UTF-16: `gcloud storage cat <path> | gunzip | iconv -f UTF-16 -t UTF-8`.
- To read the sources by code, use the GA4 Data API `runReport` with dimensions `date`, `streamId` and `firstUserSource`, and the metric `newUsers`.
  - It counts first opens, not installs: an install that is never opened is missed.
  - Values are case-sensitive and may carry spaces. GA4 showed one source as two rows, so trim and lower-case the values before adding them up.
  - Anyone can put any `utm_source` on a link. Keep the top N sources per stream and add the rest into one "other" row before storing anything per day.
- An in-app question after onboarding ("How did you hear about the app?", a short list plus "Other") logged as one event with a `source` parameter covers channels with no link. Not built or measured yet: it adds a step to onboarding and the answers are self-reported.

## 5. Baseline and monthly check

- Write the first numbers into the project's metrics doc with the date and the range: visits, top 5 sources, top 5 pages, OS split from Cloudflare, plus installs per source from Play Console and App Store Connect.
- Re-read the same views at the end of each month and add a column. Compare shares (Google vs direct, one channel vs another), not raw counts, while traffic is small.
- Leave a checklist item for the post-deploy test and tick it when Realtime shows the test source.

## Never

- A web stream inside the app's GA4 property when the app's reports are already in use.
- A store link without a channel tag in a post, a QR or a share page.
- Personal data in a source name or URL parameter.
