# Console check (read-only)

Open the console in a new browser tab with the user's session. Read pages; do not save, submit, publish or answer declarations. Reading page text with a script (`document.body.innerText`) is faster than screenshots on these pages.

## Google Play Console

| Where | What to look for |
|---|---|
| Home (account) | Banners with deadlines (for example "Declare your trader status by <date>"), apps marked "Changes not yet sent for review", policy tasks |
| App > Publishing overview | "Changes not yet submitted for review": list every item. "Managed publishing on": approved changes wait in "Changes ready to publish" until the user presses Publish |
| App > Dashboard | Latest release rollout %, crash and ANR rate, average rating, acquisitions and monthly active devices for the last 28 days |
| Grow users > Store presence > Store listings | Visitors, install clicks, conversion rate; the default listing; custom listings |
| Same page > "Show details for Visitors" and "Show details for Unique user install clicks" | Split "by" Traffic source (Google Play search, Google Play explore, Ads and referrals), Search term, UTM source, UTM campaign. Divide install clicks by visitors per source to get conversion per source: a much lower rate from Explore than from referrals points at the icon and first screenshot, not the text. Small counts are grouped into "Other" for search terms and UTM sources, so per-channel UTM installs only show once a channel has enough volume (checked 2026-12) |
| Default store listing (edit page, do not save) | Counters for title, short and full description; app icon, feature graphic (1024x500), video, phone screenshots (2 to 8), 7-inch and 10-inch tablet screenshots, Chromebook and XR sections |
| Store settings | Category, tags (up to 5; suggest more relevant ones when only 1 or 2 are used), contact email, phone (public; optional), website, external marketing |
| Policy and programs > Policy status | Issues or warnings |
| Policy and programs > App content | "Need attention" items; Data safety (a multi-step questionnaire: data deletion answer and the Delete account URL are inside, open only if needed; see data-safety.md) |
| Ratings and reviews | Unanswered reviews |

Report in three groups:

1. **Must do**, with deadlines (unsent or unpublished changes, required declarations).
2. **Fine**, verified (so the user does not re-check).
3. **Optional** improvements (tags, public phone number, promo video, experiments when traffic allows).

Close the tab when done.

## App Store Connect

| Where | What to look for |
|---|---|
| App > Distribution > the version being prepared | Screenshots for every device tab shown, sizes read from each tab's "Supported sizes" line (late 2026: "iPhone with Dynamic Island (medium display)" 1206x2622 or 1179x2556, 13-inch iPad 2064x2752 or 2048x2732 when iPad is supported), promotional text, description, keywords (100 characters), support and marketing URLs |
| Same version > Header and Search Results tab | Optional assets for iOS 27 and later: header and search results set or not, checked in Preview (see [creative-assets.md](creative-assets.md)). A live header changes with "Publish Header Update", no new version |
| App Information | Name, subtitle, category, content rights, age rating |
| App Privacy | Data types declared match the SDKs in the build |
| Trader status (EU DSA) | Declared if the app is distributed in the EU |
| Analytics > Acquisition > Sources | Switch the metric to Downloads > First-Time Downloads to get totals per source type (App Store Search, App Referrer, Web Referrer, App Store Browse) for the chosen range |
| `/apps/<app id>/analytics/acquisition/sources/app-referrers` | Referring apps (for example Facebook, Google, Chrome) with impressions and downloads. Apps below Apple's threshold are not listed, and Web Referrers shows "not enough data" until a site sends enough traffic (checked 2026-12) |

Paid revenue in Firebase or GA4 can include sandbox and TestFlight purchases. Compare with the purchase provider's dashboard with sandbox data off before reporting revenue.

Text changes other than promotional text ship only with a new version review.
