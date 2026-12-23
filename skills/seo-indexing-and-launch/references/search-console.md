# Search engines: submit and read the data

## Google Search Console

1. https://search.google.com/search-console, **Add property**.
2. Pick a property type:

| | Domain property | URL-prefix property |
|---|---|---|
| Covers | the whole name entered, every subdomain, http and https | one exact prefix, for example `https://app.example.dev/` |
| Verify | DNS TXT only | HTML file, meta tag, Analytics, Tag Manager or DNS |
| Example | `example.dev` or `app.example.dev` | `https://app.example.dev/` |

   Recommend a Domain property for the root domain (verify once, catches `www`, `http` and other subdomains, DNS verification survives page edits). When several sites share the root, also add a URL-prefix property per site; it is usually verified automatically under the verified domain.
3. Verify: on Cloudflare DNS, Google offers **Verify with Cloudflare** (adds the TXT record). Otherwise add `TXT @ google-site-verification=...` in DNS and click Verify.
4. **Sitemaps**: submit `https://site/sitemap.xml`. Status should become "Success".
5. **URL Inspection**: paste the home URL, **Request indexing**. Do it again after each important content change.

Expect: indexed in a few days to about 2 weeks (check with `site:domain`). Ranking for competitive words takes weeks to months.

### "Performance shows no keywords"

Normal for a new site:
- Only queries with impressions are listed. A page ranking past page 1 or 2 gets almost none.
- Data lags 2 to 3 days.
- Rare queries are anonymized and hidden, so the Queries table can be empty even with clicks.

Check instead: URL Inspection says "URL is on Google"; Sitemaps status "Success"; Performance, **Pages** tab usually fills before **Queries**; Pages report (indexing) for "Crawled, currently not indexed" and other reasons.

### Read Performance fast in a browser the user is signed into (checked 2026-12-06)

URL parameters of `https://search.google.com/search-console/performance/search-analytics?resource_id=sc-domain%3A<domain>`:

| Parameter | Effect |
| --- | --- |
| `num_of_days=28` or `90` | Date range |
| `query=*<text>` | Queries containing the text (URL-encode non-ASCII) |
| `page=*<text>` | Pages containing the text. An exact `page=https://...` did not apply the filter |
| `breakdown=page` | Open the Pages tab instead of Queries |
| `metrics=CLICKS%2CIMPRESSIONS%2CCTR%2CPOSITION` | Show all four columns |

- After picking 500 rows per page, the table DOM held every row (752 queries). Read `table tbody tr` cells with page JavaScript and filter there: position 4 to 20 with real impressions is the "close to the top" list, the cheapest wins (fix title, heading, opening answer).
- `/search-console/inspect?resource_id=...&id=<url>` returned 404. Open URL Inspection from the top search box instead.
- The Pages report (`/search-console/index?resource_id=...`) lists URLs per reason after clicking the reason row. "Discovered, currently not indexed" on posts means Google does not value them yet: add internal links from pages that already get clicks.
- A home page that ranked for a few weeks can go back to "Crawled, currently not indexed" (seen 2026-12-23 on a one-page app site on a subdomain; several other subdomains of the domain were not indexed either).
  - Rule out technical causes first: compare past deploys for `noindex`, robots and canonical changes, fetch as Googlebot, then read Manual actions and Security issues. Match the drop date against the deploys before blaming one.
  - If all are clean, Google gives no reason. The likely ones are few followed links, a shared name and one thin page. Links from GitHub READMEs and AlternativeTo were `nofollow` when checked, so do not count on them.
  - Response chosen: one page per search intent, linked from the home page, then Request indexing. Its effect is not measured yet.

### A head term the site never shows for (observed once, 2026-12)

Before blaming the page, look at who ranks:
- "app <topic>" queries: Google shows App Store and Play listings, app-named domains and forum threads. The store listing (ASO) is how to show up, not the website.
- "<topic> practice test" style queries: interactive tool sites rank. A content site without the tool rarely gets in.
- The AI Overview for "which app is best" cited retailer and tech-news roundup articles, store pages, a big forum and Facebook groups, which is where to earn mentions for AI answers.
- Google autocomplete (`suggestqueries.google.com/complete/search?client=firefox&hl=<lang>&gl=<country>&q=<seed>`) gives the common long forms of a seed; it has no volumes.

## Bing Webmaster Tools

https://www.bing.com/webmasters, **Import from Google Search Console** (do it after Google verification). Imports sites and sitemaps without another verification. Bing powers Copilot and DuckDuckGo results and is one of the sources other AI search tools use.

## Cloudflare extras (domain on Cloudflare)

- **Caching, Configuration, Crawler Hints**: on (the hostname must be proxied, orange cloud). Sends IndexNow pings to Bing, Yandex, Seznam, Naver and others when content changes. Google does not use IndexNow. Other hosts: publish an IndexNow key file and ping `https://api.indexnow.org/indexnow` after deploy.
- **SSL/TLS, Edge Certificates, Always Use HTTPS**: on, so `http://` redirects to `https://`. Consider HSTS once https is stable.
- **Web Analytics**: free, no cookies, no consent banner. Shows referrers, which tells whether posts and lists bring traffic.
- Email obfuscation rewrites email addresses (text and `mailto:` links) in served HTML. Harmless, but explains diffs between the repo and the live page.

## After deploy checks for the user

- Share preview: paste the URL into https://www.opengraph.xyz.
- Structured data: https://search.google.com/test/rich-results.
