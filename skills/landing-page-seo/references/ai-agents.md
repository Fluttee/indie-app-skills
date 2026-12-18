# AI search and agents (GEO)

Cheap additions so AI search tools and agents can find and read a static landing site. Checked 11/2026 on Cloudflare Workers static assets sites, Free plan. Check current docs before promising any ranking effect.

## What Google says

- No special work is needed for AI Overviews and AI Mode: a page that is indexed and can show a snippet is eligible. No special schema, no `llms.txt`, no rewriting for AI ([AI features and your website](https://developers.google.com/search/docs/appearance/ai-features)).
- Google calls `llms.txt` neither harmful nor helpful for Google Search. Add it for other agents, not for Google.
- Many near-identical pages per question variant count as scaled content abuse. Do not generate them.
- Bing powers Copilot and is a source for other AI tools: get the site into Bing Webmaster Tools (seo-indexing-and-launch).

## In code

1. `robots.txt` content signals ([contentsignals.org](https://contentsignals.org)), inside the `User-agent: *` group:

   ```
   User-agent: *
   Content-Signal: search=yes, ai-input=yes, ai-train=yes
   Allow: /

   Sitemap: https://<domain>/sitemap.xml
   ```

   Ask the user which uses to allow. `ai-train=no` is a common choice for paid content.

2. `/llms.txt` ([llmstxt.org](https://llmstxt.org)): an H1 with the site name, a `>` summary, a few facts as bullets, then `##` sections of `- [Title](absolute URL): note`. Generate it from the same data as the sitemap (posts, generated pages) so it never goes stale. Only list pages that exist and are indexable. Point to machine-readable feeds (JSON, Atom) if the site has them.

   With Nunjucks (Eleventy), autoescape turns `'` and `"` in titles and descriptions into `&#39;` and `&quot;` in the plain-text file: use `| safe` on them (seen 2026-12-02).

   Add it when the site is built, with the sitemap, not later: a blog shipped without it while the owner's other sites had it (2026-12-02). A site checklist item, not an extra.

3. Charset: a non-English `llms.txt` served as `text/plain` without a charset, under `X-Content-Type-Options: nosniff`, may be shown as Latin-1 (garbled diacritics). Set it in `_headers`:

   ```
   /llms.txt
     Content-Type: text/plain; charset=utf-8
   ```

4. Link headers (RFC 8288) so an agent finds `llms.txt` and the sitemap without parsing HTML. In Workers static assets `_headers`, `/` matches the home page only. Add one block per localized home (`/vi/`):

   ```
   /
     Link: </llms.txt>; rel="describedby"; type="text/plain", </sitemap.xml>; rel="sitemap"; type="application/xml"
   ```

5. Keep the key facts in server-rendered HTML (tables, lists), not only in widgets that need JS or a click.

Verify locally with `wrangler dev` and `curl -sI` for the headers and `curl -s .../llms.txt`. Rebuild first: passthrough files in the build output may be stale.

## Cloudflare dashboard (user does it)

- AI Crawl Control > Crawlers: shows hits per AI bot and whether any is blocked. Check before assuming bots are blocked or allowed.
- AI Crawl Control > Agent Readiness: a scan with Quick Wins (Content Signals, Markdown negotiation, robots.txt, sitemap, AI crawler rules) and Technical Groundwork (API Catalog, Link headers, Auth.md). Rescan after the deploy. API Catalog, Auth.md and the commerce checks are for sites with an API or sign-in; skip them for a content site.
- Markdown for Agents (serve Markdown on `Accept: text/markdown`) needs the Pro plan. On Free it would need a custom Worker. No evidence yet that it brings more citations.
- Caching > Configuration > Crawler Hints sends changed URLs to Bing through IndexNow. It requires accepting Supplemental Terms. Not verified with Workers static assets: after a deploy, check Bing Webmaster Tools > IndexNow for sent URLs.
- Web Analytics with automatic setup injects a cookieless beacon. Only browser-like requests get it, so plain `curl` shows none (see seo-indexing-and-launch references/hosting-and-domains.md). If it is on, the privacy page must say so: an old "no analytics" sentence becomes false.

## Measure

- Search Console > Performance: AI Overviews and AI Mode clicks are counted inside "Web".
- Bing Webmaster Tools > AI Performance: citations in Copilot.
- Cloudflare AI Crawl Control metrics and Web Analytics referrers (`chatgpt.com`, `perplexity.ai`, `gemini.google.com`, `copilot.microsoft.com`).
- A fixed list of 5 or so real questions asked by hand in each AI tool every month, noting whether the site is cited and which URL. Answers vary by account, country and day.
- Ask from an account that does not know the product: a logged-out window or another browser profile. ChatGPT's Temporary chat on the owner's signed-in account still knew the owner's app and called it "your app" (checked 2026-12), so answers to "which app is best" questions from that account are biased. Gemini's temporary chat did not show this in the same check.
- Also note wrong facts in the answers (old rules, wrong dates). A topic where every engine is wrong is a citation chance: put one short, dated, quotable sentence with the right fact at the top of the matching page.
