---
name: seo-indexing-and-launch
description: Get a new app landing page indexed, diagnose why it does not rank, and earn its first backlinks. Covers Google Search Console (Domain vs URL-prefix property, sitemap, URL Inspection, empty Performance report), Bing Webmaster Tools and IndexNow, hosting and domain decisions (custom domain vs GitHub Pages, www redirect, Cloudflare Pages branch control, stray Workers builds, moving Pages to Workers static assets), repo and URL renames, keyword research, awesome-list pull requests, and launch posts for Product Hunt, AlternativeTo, Show HN and Reddit. Use when the user asks "why can't Google find my site", "how do I get indexed", "where should I post my app", "submit to awesome list", or after a landing page goes live. On-page fixes are in the landing-page-seo skill.
---

# SEO indexing and launch

On-page SEO is necessary but not enough. A new domain with no links ranks for almost nothing, even its own name. This skill gets the site into the index, explains what the user sees in search, and builds the first links and posts with the user's approval.

Learned from two launches: an open-source macOS app listed in awesome lists and a pre-release Vietnamese mobile app.

## Activation triggers

- "Search only shows my site with `site:`", "other pages show up for my app name".
- "Search Console shows no keywords", "how do I submit my site".
- "Where should I post my app", "write a Product Hunt / Show HN / Reddit post", "add my app to awesome lists".
- Choosing a domain, moving off GitHub Pages, renaming a repo or slug.
- Unexpected host checks or deployments (for example a failing "Workers Builds" check on a branch that should not deploy).

## Required inputs

1. Production URL, DNS provider, host, and the deploy branch.
2. App facts for posts: platform, price, license, open source or not, notarized or store-released, unique feature, links (site, repo, store).
3. Which accounts the user has (Google, Bing, Product Hunt, Reddit with verified email, Hacker News, GitHub).
4. What the user already posted or submitted, to avoid duplicates.

## Artifacts read

- Landing page HTML (title, JSON-LD, links), `robots.txt`, `sitemap.xml`, host config.
- Repo metadata: `gh repo view --json homepageUrl,repositoryTopics,description`, README links to the site.
- Target list or forum rules: `CONTRIBUTING.md`, PR template, recent merged PRs, subreddit sidebar or its current mirror.

## Workflow

### 1. Confirm indexability first

Run the crawl checks in the landing-page-seo audit checklist (`200` home, real `404`, robots, sitemap, no `noindex`, Googlebot UA gets `200`, one canonical host). Fix blockers before submitting anything.

### 2. Submit to search engines (user does it, agent writes the steps)

Steps and wording: [references/search-console.md](references/search-console.md).

- Google Search Console: Domain property verified by DNS TXT (one-click on Cloudflare), submit the sitemap, URL Inspection then Request indexing for `/`. Repeat Request indexing after major content changes.
  - The one-click Cloudflare path grants Google OAuth access to the Cloudflare account. When the zone belongs to someone else (a company account) or OAuth is not wanted, pick "Any DNS provider" in the same dialog and add the TXT record by hand; it verified within seconds (2026-12-21). Keep the record: removing it drops the verification.
  - One domain can have several verified owners (each adds their own TXT record) or delegated users added by an owner; all of them see the same property data and submitted sitemaps.
- Bing Webmaster Tools: import from Search Console (Bing powers Copilot and DuckDuckGo results and is one of the sources other AI search tools use).
  - The import verifies the site but did not bring the sitemap of a Domain property just submitted in Search Console (sitemap count 0, 2026-12-21): submit `sitemap.xml` in Bing's Sitemaps page too. A site added by hand first stays "Not verified" until the import.
- A page added by a deploy can still answer `404` for a short while after its first `200`, as edge locations update one by one (seen for about half a minute on Cloudflare Workers static assets, 2026-12-31). Wait for `200` on several checks in a row before requesting indexing or calling it live.
- IndexNow: on Cloudflare turn on Crawler Hints (needs the hostname proxied); on other hosts add an IndexNow key file and ping on deploy. Web Analytics: cookieless, no consent banner.

### 3. Hosting and domain decisions

Details: [references/hosting-and-domains.md](references/hosting-and-domains.md). It also covers the app link files under `/.well-known/` (AASA and `assetlinks.json`): content type, path limits, and the Apple CDN check that can lag about a day.

- Prefer a custom domain over `user.github.io/repo` (robots.txt works, brand is clear, host can change without losing rank). A subdomain of a personal domain is fine.
- One canonical host: `www` redirects to the apex (or the reverse); old hosts return 404 or 301; preview domains send `noindex`.
- Restrict production deploys to the site branch; turn off previews for app branches; remove stray Workers or projects created by the import wizard.
- Moving from Pages to Workers static assets: diff every URL before and after, swap the DNS record by hand, keep Pages until a Git build passes. Redirects become 307 and zone cache settings stop applying.
- Renaming a repo or slug breaks GitHub Pages URLs (no redirect), external lists and app links. Rename early or not at all; plan every place that links to it.

### 4. Diagnose ranking

When the site is indexed but not visible:

1. `site:domain` finds it: indexed, the problem is ranking, not crawling.
2. Search the brand alone and with the platform ("<Brand>", "<Brand> mac app"). List what ranks and why: older technical docs with the same name, store apps with similar names, big blogs.
3. Explain the three usual causes with sources: name collision or generic name, domain age (weeks to months), few backlinks.
4. Search Console Performance empty: normal for a new site. It lists only queries with impressions, lags 2 to 3 days, hides rare queries. Use URL Inspection ("URL is on Google") and the Sitemaps status instead.
5. Keyword research: search 2 or 3 problem phrases, rate competition by who ranks, recommend a niche phrase that matches the unique feature for the home page and a separate guide page for broad phrases.

Fixes that belong to on-page (alternateName, keyword line near H1, WebSite node) go through the landing-page-seo skill.

### 5. Backlinks and listings

Details and templates: [references/distribution.md](references/distribution.md).

- Own properties first: repo homepage field, README "Website" line at the top, GitHub topics, profile README, social bios.
- Curated lists (awesome lists): read `CONTRIBUTING.md` and the PR template, follow placement and format exactly, verify every URL returns 200, one PR per list.
- Directories and launches: AlternativeTo (as an alternative to known competitors), Product Hunt, Show HN, Reddit, local communities for local-language apps (for example Tinhte, Voz, Facebook groups and the J2TEAM Launch site for Vietnamese users), store listings after release.
- Anchor text with the brand name teaches search engines that the name means this app.
- Tag store links per channel (Play `referrer=utm_source%3D<channel>`, App Store campaign `ct`) so the console shows which posts bring installs. Use the plain link where the platform strips or distrusts long URLs.

### 6. Draft launch posts

Write per-platform drafts that are honest, specific and match each community's rules: limits, required tags, self-promotion rules, "I'm the developer" disclosure, known caveats (not notarized, pre-release). Mark every technical claim the agent did not verify in code. The user posts them.

Propose the day and the hour with every draft, with the reason: how the site closes its ranks, and when the audience (not the maker) is online. See "When to post" in [references/distribution.md](references/distribution.md). Do this before filling a form, since some forms keep no draft.

## Evidence rules

- Every ranking or competition claim links to the search results or pages seen, with the date. Results differ by country, language and personalization.
- Community rules change. Quote the current rules page or a dated mirror, and tell the user to read the sidebar before posting.
- Do not state platform limits from memory as fact (tag counts, character limits); say "check the form" when unsure.
- Distinguish verified (curl output, merged PR, deployed page) from assumed (dashboard settings the agent cannot see).

## Failure handling

- Agent cannot see a dashboard (Cloudflare, Search Console): give exact menu paths and ask for a screenshot when the user's view differs.
- A list PR gets review comments: push fixes to the same branch; never open a second PR.
- An external link in a submitted PR breaks (rename, domain move): update the PR before merge, re-verify with `curl`.
- The user corrects a fact (for example "the repo already moved to the org"): verify, acknowledge briefly, update the plan; do not argue from stale context.
- Force push needed on a fork branch: first check the remote branch still points to the agent's commit.

## Approval points

Always ask before:
- Forking, opening, editing or force-pushing PRs on other people's repos.
- Renaming repos, changing the repo homepage, DNS or host settings.
- Posting anything public. The agent drafts; the user posts.
- Adding AI attribution to commits, PRs or posts. Follow the user's and the target repo's attribution rules; when unsure, ask.

## Output

1. Status: indexed or not, blockers found, what was verified.
2. User checklist (Search Console, Bing, Cloudflare, posts), carried forward across sessions until confirmed done.
3. Ranking diagnosis with sources and realistic timeline.
4. PR links or PR drafts for lists, post drafts per platform.

## Acceptance checks

- [ ] Crawl checks pass on the live domain; one canonical host; previews `noindex`.
- [ ] Repo homepage and README link to the site; topics set.
- [ ] Each list PR follows that repo's format, all URLs return 200, no duplicate entry, attribution follows the user's rule.
- [ ] Post drafts respect each platform's rules and limits, disclose the developer, state real caveats.
- [ ] User has the Search Console and Bing steps, with expected timelines (days to 2 weeks to index, weeks to months to rank).
