# Search engines: submit and read the data

## Google Search Console

1. https://search.google.com/search-console, **Add property**.
2. Pick a property type:

| | Domain property | URL-prefix property |
|---|---|---|
| Covers | the whole name entered, every subdomain, http and https | one exact prefix, for example `https://memstats.example.dev/` |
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
