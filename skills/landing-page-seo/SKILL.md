---
name: landing-page-seo
description: Audit and fix on-page SEO for a static app landing page (marketing site for a mobile, desktop or open-source app), including head tags, canonical, Open Graph, JSON-LD (WebSite, SoftwareApplication or MobileApplication, FAQPage), robots.txt, sitemap.xml, a real 404, Core Web Vitals (GIF to video, self-hosted fonts), keyword placement and brand names that collide with generic terms. Use when the user asks to "improve SEO", "why doesn't my site show up on Google", "add structured data", "make the landing page rank", or before launching a landing page. For indexing, Search Console, backlinks and launch posts use the seo-indexing-and-launch skill.
---

# Landing page SEO

A small app landing page ranks on three things: the page is crawlable and unambiguous (technical), it says the words people search for (content), and other sites link to it (off-page). This skill covers the first two in the codebase. Off-page work is in `seo-indexing-and-launch`.

Learned from two launches on Cloudflare Pages: an English open-source macOS menu bar app and a Vietnamese driving test mobile app.

## Activation triggers

- "Improve SEO for the landing page", "add SEO", "make it rank".
- "Search only finds my site with `site:`", "Google shows other pages for my app name".
- Before a launch, after a domain or repo rename, after adding pages.

Not for: app store listing keywords and store screenshots (store-listing-aso), paid ads, or a full content strategy.

## Required inputs

Ask only for what the repo and live site cannot answer:

1. Production URL and host (Cloudflare Pages, Vercel, GitHub Pages, Netlify). Check whether the domain is live with `curl`.
2. Main audience language and country (decides keyword language and `inLanguage`).
3. The 2 or 3 problems users search for before they know the app name (for example "memory usage per user mac", "câu điểm liệt hạng B"). If unknown, research them (step 6).
4. Which branch deploys to production. Never assume `main`.

## Artifacts read

- Every HTML page, `robots.txt`, `sitemap.xml`, host config (`_headers`, `_redirects`, `vercel.json`, `CNAME`), `site.webmanifest`.
- The data the page displays (JS constants, JSON). FAQ and JSON-LD facts must match it.
- Project task lists and READMEs for earlier SEO decisions (for example "removed eyebrows on purpose"). Do not undo a recorded design decision without asking.
- The live site: `curl -sI` for status codes and headers, and `curl -s | diff - local.html` to confirm production matches the repo.

## Workflow

### 1. Audit (report before editing)

Run the checklist in [references/audit-checklist.md](references/audit-checklist.md) against local files and the live URL. Report a table: issue, current state, fix, effort. Group into "I can fix in code" and "you need to do it (dashboard, accounts, posts)". Order by impact: crawlability, then speed of the hero, then content, then extras.

### 2. Head and crawl basics

- `<title>`: brand plus the main keyword, roughly 45 to 60 characters. Example: `<Brand>: Free RAM Monitor for the Mac Menu Bar`.
- `<html lang>` matches the content language (and `inLanguage` in JSON-LD). Add `hreflang` only when there are real translated pages.
- `meta description`: what it does, for whom, the differentiator. About 150 characters.
- `link rel="canonical"` with the absolute production URL on every indexable page. Use the form the host serves (clean `/privacy` if the host strips `.html`), and the same form in the sitemap.
- Open Graph: `og:type`, `og:site_name`, `og:url`, `og:title`, `og:description`, absolute `og:image` of **1200x630** (a portrait screenshot crops badly), `og:image:width/height/alt`, `twitter:card=summary_large_image`.
- A share image drawn with satori: a root with `width: '100%'` and side padding becomes wider than the canvas (padding is added to the width), so the right edge is cut. Set `boxSizing: 'border-box'` on it, then open the PNG and look at all four edges (satori 0.63.2, 2026-12-29).
- Icons: a favicon of at least 32px (64px with a transparent background and the logo filling it is sharper; the `web/favicon.png` that flutter_launcher_icons makes is 16px and blurs on a Retina tab, seen 2026-12-26), 180px `apple-touch-icon`, manifest with 192 and 512. Use small icons in the page, not the 1024px source.
- A store QR as SVG with `npx -y qrcode@1.5.4 -t svg -o qr.svg "<url>" </dev/null`: run by a script or an agent with stdin left open, the command hung and wrote nothing (seen 2026-12-27). Show it at a whole multiple of its module count.
- `robots.txt` with the sitemap URL. Only works at the domain root: on a GitHub Pages project site (`user.github.io/repo/`) it does nothing, which is one reason to move to a custom domain.
  - A `200` for `/robots.txt` does not mean the site has one. A Cloudflare zone with managed robots.txt on serves its own "content signals" text there when the site has no file (seen 11/2026), with no `Sitemap:` line. Read the body, not only the status. A `robots.txt` of your own in Workers static assets replaced it: the live file was exactly the deployed one, with no content signals added (checked 11/2026, one zone). Still read the live file after the deploy: on Pages or with other zone settings it may differ.
  - Do not `Disallow` pages that carry `noindex` (token or link landing pages): a crawler that may not fetch them never sees the `noindex`.
- `sitemap.xml` with every indexable page and a real `lastmod`. Bump `lastmod` when content changes, not for cosmetic edits.
- Generated pages (one per entry in a data set): build first, then measure every title and description with a script (references/audit-checklist.md, "Generated pages"). A site-wide suffix (`| Brand`) often pushes long templated titles past 60 characters; give the layout an opt-out flag and let those pages carry the keyword without the suffix. Keep long data fields (lists of places, full notes) out of templated descriptions.
- Moving hand-written pages under a generator (for a blog): copy the old folder as is (Eleventy `addPassthroughCopy({ public: "/" })`) and diff `find public -type f` against the output after the build. That glob skipped a dot folder, so `.well-known` (App Links, AASA) was missing until it got its own passthrough entry (Eleventy 3.1.7, 2026-12-02). Point the host at the output folder and set its build command before the first push. Leaving it unset should fail the deploy, because the output folder is not committed, but that is not verified.
- Canonical of a generated index page: Eleventy names `blog/index.html` `/blog/`, while a host that drops trailing slashes serves `/blog` and redirects `/blog/`. Strip the trailing slash (keep `/` itself) in the URL filter that builds canonical and `og:url`, so it matches the sitemap (seen 2026-12-02).
- Astro (Starlight docs) with `build.format: 'file'` and `trailingSlash: 'never'` writes `docs/<page>.html`, and its canonical and `og:url` end in `.html`. A host that drops `.html` (Cloudflare Workers `html_handling: "drop-trailing-slash"`) answers that URL with a 307 to `/docs/<page>`, the form the generated sitemap lists, so every docs page points its canonical at a redirect. Use `build.format: 'directory'`: canonical, `og:url` and sitemap are then all `/docs/<page>`, and the old `.html` URLs still redirect there (Astro 7.4, Starlight 0.43, wrangler 4, 2026-12-21). Starlight adds no `og:image`: put the site's share image in its `head` config.
- Docs added later beside a hand-written `sitemap.xml`: Starlight writes its own `sitemap-index.xml` and `sitemap-0.xml`, and the consoles often hold only the old `sitemap.xml`, so the docs were never submitted (seen 2026-12-21, Search Console and Bing). Make `sitemap.xml` a sitemap index of a hand-written page list (`sitemap-pages.xml`, `lastmod` kept by hand) and `sitemap-0.xml`. An index may not list another index, so name `sitemap-0.xml`, not `sitemap-index.xml`. One URL then covers the site, and the docs list still comes from the build.
- Thin generated pages (a template with no real data yet): `noindex` and leave them out of the sitemap until the data exists, driven by the same data check so they come back on their own. Many near-empty pages dilute the site.
- Pages refreshed each period (a monthly schedule per city, a price list per region) that arrive one entity at a time: choose the period per entity, never one switch for the whole set. With one switch, the first few entities of a new month turn every other page into "not published yet" with `noindex`, while people still search the current month (a local build showed 31 of 34 pages, 2026-12-18). Keep one fixed URL per entity showing its newest period, plus a page per period whose canonical points at the fixed URL while it is that entity's newest. An entity without the new period keeps the old one with a line saying so. Then each entity can go live the day its data is out. The ranking effect is not measured yet.
- A real `404.html` with `noindex`. Without it many hosts return the home page with status 200 for unknown paths (soft 404). Verify with `curl -o /dev/null -w '%{http_code}' https://site/does-not-exist`.
- Hide preview and repo-only URLs from search: `X-Robots-Tag: noindex` for preview domains, `README.md`, scripts. Or keep them off the deploy branch. Host specifics: `seo-indexing-and-launch` references/hosting-and-domains.md.

### 3. Structured data (JSON-LD)

Use one `@graph`. Details and templates: [references/structured-data.md](references/structured-data.md).

- `WebSite` with `name`, `alternateName`, `url`, so search shows the brand as the site name instead of the domain.
- `SoftwareApplication` (desktop) or `MobileApplication` with `operatingSystem`, `applicationCategory`, `offers` only when price is decided, `downloadUrl` only when real. Free with a paid plan: an `offers` array, one `Offer` per plan and period with a `name` ("Free" at 0, "Pro, monthly" ...), prices in the store's base currency, with `isAccessibleForFree` kept true. Show the same plans on the page (a comparison table, values from the paywall's own numbers), say the store shows the local price, and link the FAQ's "Is it free?" to it.
- `FAQPage` whose text equals the visible FAQ. Run [scripts/check_faq_jsonld.py](scripts/check_faq_jsonld.py) after every FAQ edit (`--item details` or another class or tag when FAQ items are not `.faq-item`).
- Never invent `aggregateRating` or `review`. Google shows app rich results only with real ratings; fake ones risk a manual action. Do not build them from store ratings either: Google's review snippet guidelines want ratings collected on the site itself, not taken from other sites (as remembered, not re-read 2026-12). Store reviews go on the page as plain text, see step 6.
- Tell the user that since 2023 Google shows FAQ rich results only for well-known government and health sites. FAQ schema is cheap to keep in sync but has no guaranteed benefit; check current Google docs before promising one.

### 4. Brand names that collide with generic terms

Symptoms: the site is indexed (`site:` finds it) but a plain brand search shows other pages. Two patterns seen:

- **Collides with technical terms** (a brand that is also the name of a Go runtime struct, a Fuchsia struct and a CERN class). Old docs with many links win the bare name.
- **Is itself a generic phrase** (a Vietnamese brand that means "driving test practice"). Dozens of apps and sites compete for it.

Fixes in code:
- Add `alternateName` on `WebSite` and the app node: spelling variants, no-diacritics form, the domain.
- When another site or app uses the same name, tie the app node to its own store pages so search engines and AI answers do not merge the two: give `MobileApplication` an `@id`, `sameAs` with the App Store and Play URLs, the exact store titles in `alternateName` (they often differ per store) and `publisher` pointing to the Organization. A plain line in `llms.txt` can name the other site as not related. Done 2026-12, effect on AI answers not measured yet.
- When a maker's site also lists the app, use the app site's `@id` there (`https://app.example.dev/#app`), and point the app site's `author` at the maker's `@id`. Two different ids describe one app as two entities (2026-12-29, effect on search not measured yet).
- Put the brand or the category keyword near the H1. If the H1 is a slogan, add a small line above it (`<p>`, not a second `h1`) such as "<Brand> for macOS" or "Ôn thi giấy phép lái xe" (the category keyword in the local language). Ask the user first if a project rule removed eyebrow lines. Use a solid accent color and check contrast (4.5:1).
- Use the full form of abbreviations somewhere visible (title says "GPLX", the line says "giấy phép lái xe").
- Set expectations: users will search "brand + platform" ("<Brand> mac"); the bare brand may take months. Backlinks with the brand as anchor text fix it, not more on-page tweaks.

### 5. Speed of the hero (Core Web Vitals)

Details and commands: [references/performance.md](references/performance.md).

- Animated GIF in the hero is usually the LCP element. Replace it with `<video autoplay muted loop playsinline poster>` and WebM plus MP4 sources (a 2 MB GIF became 113 KB WebM and 241 KB MP4). Pause for `prefers-reduced-motion`. Keep the GIF file if external lists link to it.
- A YouTube embed in place of a self-hosted video: load it only once half of it is on screen, keep YouTube's controls (fullscreen), leave it out of any lightbox. Recipe in references/performance.md.
- A game or tool can let visitors play a round in the hero, on the app's own compiled logic: [references/playable-demo.md](references/playable-demo.md).
- Self-host web fonts (woff2, only used weights and subsets, `font-display: swap`, preload the 2 to 4 files the hero needs). Removes the render-blocking Google Fonts request and a third-party connection.
- Give every image `width` and `height`, `loading="lazy"` below the fold.
- Read the site's CSP (`_headers`, meta tag) before choosing hero media. With `default-src 'none'` and no `media-src`, `<video>` is blocked; with `img-src 'self'`, `data:` images are too; `style-src 'self'` blocks every `style=""` attribute, and `script-src 'self'` blocks inline scripts but not a `type="application/ld+json"` block, which is never run (no CSP error in the Chrome console, checked 2026-12-26). Under such a CSP an app UI in the hero can be drawn in HTML and CSS (rows, chips, a picker) with a CSS keyframe for motion, which needs no media and no image weight. Otherwise add `media-src 'self'` with the video.
- Under `script-src 'self'`, a light/dark switch needs its script as a file: load `theme.js` in `<head>` without `defer` so the saved `data-theme` is set before first paint, hide the button until the script marks it (`:not([data-state])`), and key the dark tokens on both `@media (prefers-color-scheme: dark) :root:not([data-theme="light"])` and `:root[data-theme="dark"]`. Load the script on every page that shares the tokens, or a saved choice applies on some pages only. The button has two states, Light and Dark, and never a System or Auto state: a first visit takes the system theme and saves it at once, a click saves the other theme (details in `web-strict-csp-static-site`, steps 3 and 5). An existing site may still cycle three states: fix it when you touch the header. Checked 2026-11-29, first-visit save decided 2026-12-04.
- Scroll-driven reveal (`animation-timeline: view()` under `@supports`, inside `prefers-reduced-motion: no-preference`) leaves below-the-fold blocks at opacity 0 until scrolled to. A full-page screenshot then shows empty sections: check by scrolling one viewport at a time. Add `@media print { animation: none }` for those blocks. Checked in Chrome headless, 11/2026; Firefox without scroll timelines falls back to the still page through `@supports` (from the spec support tables, not run).
- A gradient title with `-webkit-background-clip: text` and `-webkit-text-fill-color: transparent` needs a `forced-colors: active` reset (`background: none; -webkit-text-fill-color: currentcolor`), or it may vanish in high contrast mode (not verified on Windows).
- The same gradient title with a tight `line-height` (about 1) loses the tails of "p", "y" and "g": the gradient is cut to the box, which ends above them. Give the element `padding-bottom: 0.14em; margin-bottom: -0.14em`, and move any `::after` drawn over it up by as much. Checked in Chrome 2026-12-17 at 500 and 1440 px.

- A playable demo in the hero, drawn in a phone frame, reads as a screenshot: a visitor of a game page did not notice it could be played, though a small hand and a hint pointed at the first move (2026-12-28). Put a big play sign in the middle of the empty board, with a ring rippling out behind it (still under `prefers-reduced-motion`), and start the guide only after the tap. A tap on the game itself starts it too. On a phone, put the demo right after the `h1` in the HTML, not with CSS `order`, so Tab and screen readers follow the screen; place it on the right with grid areas on wide screens. After the tap, scroll the whole demo into view (`block: 'nearest'`). Not measured yet: how many more visitors play.

### 6. Content that matches searches

- Research 2 or 3 problem keywords with a web search. Judge competition by who ranks: big blogs, Apple Support, government sites, many store apps means "hard"; off-topic results means "niche, good fit". Report with source links.
- Put concrete, searchable facts in visible text, not only inside JS widgets. Content rendered only after a click (tabs, pickers) is weak for search; mirror the key numbers in FAQ or a table.
- Rewrite vague FAQ answers ("the app supports the classes in the current data set") into specific ones ("15 classes: A1, A, B1, B, ..."). Pick the FAQ count so the grid has no gaps at every breakpoint.
- Long term, one page per search intent (a guide or topic page) beats stuffing the home page. Record it as a follow-up, do not build it unasked.
- The reverse also holds: do not split a sub-question of an existing post into its own post ("X: where and how much" when the post on X already has a "where" section). Two pages for one intent compete with each other. Grow the existing URL instead, keep its old anchors, and bump its updated date (owner feedback, 2026-12-21).
- Before publishing a batch of posts, have each one fact-checked by an independent reviewer that gets the post and the primary texts, not the writer's conclusions. In one batch of 7 legal posts this found no wrong amounts but 2 misquoted clauses, 1 outdated rule, a dropped condition repeated across 3 posts, a wrong count and an overstated claim (2026-12-21).
- Directory or list pages (schools, centres, offices): open the rivals' lists and read what source they cite. The best one cited an official national list that a previous search had missed; using it directly, with its date and link, beat stitching regional pages together, and avoids copying aggregators that state no source (2026-12-21). Survey every rival, not only the best known one.
- Write guide and blog posts from the reader's side: what they want to know, what to try, what to do next. Cut maker-side lines: the app saying what it has, prepared or will update, the team's own review research, defending the app's ads or errors, digs at other products, a "how our app does it" section. The pitch lives in the post's call-to-action box. A one-line step such as "practise chapter X in the app" is fine. Reread each paragraph as someone who has never heard of the app (owner feedback, 2026-12-02).
- No text-only posts (owner feedback, 2026-12-02): plan visuals while writing, at least one per post and more where a step, rule or screen is hard to picture. Under a strict CSP, draw diagrams in HTML and CSS classes inside the Markdown (numbered steps, a day-by-day timeline, two paths that meet, conditions that add up, a sketch of a settings screen labelled as a sketch). The words stay text for search, screen readers and translation, and no image weighs on the page. Give each post its own 1200x630 share image, made by a script from its title (headless Chrome screenshot of a small HTML template), with the site image as fallback. Screenshots from the owner's accounts need asking first.
- Real console screenshots for a how-to post (checked 2026-12-02 in Play Console and Google Groups): read only, never Save or Create (a multi-step "Create" dialog can be filled and walked through, then closed with X). Before each capture, swap page text in the browser: walk the text nodes and input values and replace the app name, package id, every email (to `email@example.com`) and private links; re-run it after each navigation or tab switch, since the page re-renders. Setting `input.value` from a script did not mark the form changed (Save stayed off). Some pages change state just by opening: Play Console's Create new release makes a draft at once, so discard it after the capture; radio picks and side panels need Discard before leaving. Crop out character counters that reveal the old value's length, the mouse pointer, and lists of the owner's other groups or apps. Keep the raw captures and a crop-to-webp script beside them in the repo; show them in a bordered figure with a white mat (console screens are light, so they stay light in dark mode), real `width`/`height`, `loading="lazy"`, an `alt` that reads the screen, and two narrow dialogs side by side on desktop, stacked at a capped width on a phone. Headless Chrome may leave lazy images blank in a tall window unless `--virtual-time-budget` is long enough (10 s worked). Labels seen on screen can differ from the Help pages (a button the docs name may not show for every account): write what the docs say and note what was not seen.
- Before adding a class to a stylesheet shared by the landing and the blog, search every page for that name (`rg 'class="[^"]*\bNAME\b'`). A generic name like `shot` was already the home hero's phone frame, and the new blog rule framed the hero too (2026-12-02). Prefix blog-only classes (`post-...`) and check the home page after any shared CSS change.
- macOS bash 3.2 with `set -u` fails on `"${arr[@]}"` when the array is empty; use `${arr[@]+"${arr[@]}"}`.
- Posts that explain a platform's rules (store review, testing requirements): have every rule checked word for word against the official page, list those pages under "Sources" with the date checked, and add a short "What the docs don't say" part for the common claims the docs don't back (fixed waiting times, answer lengths, "an update resets the count"). Rival blogs often state these as rules with no source, and accuracy is the edge a new site has. Many help centres show no update date, so plan a recheck (2026-12-02).
- "Which app is best for X" searches, for a local-market app (Vietnamese and similar): answer with a checklist post of what to try in the first minutes, naming no product. Named comparisons go stale when rivals change, invite a side-by-side of store ratings a new app loses, and comparative advertising is restricted in some countries (Vietnam's 2012 Advertising Law, Article 8, as remembered, current text not checked).
- A named compare page (`/compare`) for a global, English site in a crowded category where users weigh rivals before installing (owner decision, 2026-12-09, a clipboard sync app). Several rivals already had `/compare` or "vs" pages. Rules that held up in review:
  - Pick the names people search for (built-in OS features, the best-known apps), not small apps nobody looks up
  - Every cell from the maker's own page or store listing, the URLs under "Sources" on the page with the check date. "Not stated" when the maker does not say; no logos; a line that the names belong to their owners and none is affiliated
  - Never in store listings: store metadata may not name other apps
  - Make the own column win at a glance, without a frame: a tinted column, only the own name bold (other names and every cell regular), Yes as a check icon and No or "Not stated" in muted text. A 2 px accent frame around the column looked pasted on, and bold cells ("Planned") drew the eye to the weak spots (owner feedback)
  - Under the title, one line of what only this app does across the table ("Of the apps below, only X does all four") with the points as checked pills. Check that claim against every column; scope it to "the apps below", since a wider market may have one that matches
  - No "pick another app if" section: the owner cut it as it sends readers away
  - Rows that read as a minus with a check (an account needed) get plain words: "Sign-in: Email or Google", "None, devices pair directly"
  - Keep the table at the page column width (eight apps at 960 px min-width fit a 1000 px column); a wider table than the header looks misaligned. Below that, `overflow-x: auto` on the wrapper with `role="region"`, `tabindex="0"` and a caption, and a sticky first column with an opaque background
  - Record the rivals and the check date in the repo's competitor notes, and recheck before each change to the page
- Store reviews as a testimonial block (2026-12-09):
  - Sources: Play Console Reviews (open "Show original review" for the reviewer's own words, the default view is a translation). The App Store's public feed `https://itunes.apple.com/<cc>/rss/customerreviews/page=1/id=<app id>/sortBy=mostRecent/json` lists reviews with text only, not star-only ratings. `https://itunes.apple.com/lookup?id=<app id>&country=<cc>` gives `averageUserRating` and `userRatingCount`. Both worked 2026-12-09
  - Quote word for word with the display name the store shows and the store's name. No avatars, no edits, nothing made up. Owners may prefer the source only (no name, no link): that is fine too
  - Posts in Facebook groups and forums often give a concrete reason (a feature, "looks like the real test") where store reviews say only "good app". Quote them the same way, with `[…]` where the post goes on, and use a role the poster stated themselves ("driving instructor") as the source label. Do not link a group post, the group may be private (2026-12-15)
  - A self-sliding row of cards lets short quotes sit next to long ones, so more quotes fit than in a grid. How to build it: `web-landing-motion`, "Small extras"
  - Plain text only: no average score on the page (a small count looks weak) and no `aggregateRating` (step 3)
  - Wait until at least 3 reviews give a concrete reason (passed the test, few ads, a specific feature). A row of "ok", "good app", slang or odd nicknames reads as self-written and adds nothing for search. Keep the block in an unmerged draft PR until then (owner decision, 2026-12-09)
- No popup or interstitial asking phone visitors to install the app over the content: Google treats content-covering interstitials on mobile as a ranking problem (Google Search guidance on intrusive interstitials, not re-read in 2026). Use a slim banner above the content instead, see `web-app-install-banner`.

### 7. Store links and app screenshots

- Tag store links from the website so installs from the site can be measured: Google Play `&referrer=utm_source%3D<site>` (write `&amp;` in HTML), App Store a campaign link with `pt` and `ct` (create it in App Store Connect App Analytics or check current Apple docs). Leave `downloadUrl` in JSON-LD untagged. A share or deep-link page that redirects to the store keeps no fixed tag: the app puts `?utm_source=<channel>` on the link it shares (for example one value for the copied link, another for the QR code), and the page passes it on as the Play `referrer`, after checking it against a short pattern such as `^[a-z0-9_]{1,32}$`. Android App Links (`android:path`) and an AASA component without a `?` key match on the path only, so the query does not stop the link from opening the installed app (read from the config rules, 11/2026; check on a real device before relying on it). App Store links get no attribution this way.
- Measuring where visitors and installs come from (Cloudflare Web Analytics, a separate GA4 property for the site, App Store campaign links, tagging every posted link): see `traffic-source-tracking`.
- A "get the app" card for computers (2026-12-22): stack the QR code above the store button, not side by side. Next to a ~180 px QR box a ~56 px button floats, and a flat QR box beside a button with a hard shadow reads as two styles. On a computer the QR is the way to the phone, so it comes first and big (about 160 px); the button under it is for installing from the web store. Phones hide the QR.
- Site live before the store listing (2026-11-29): put one attribute on `<html>`, for example `data-play="soon"`, on every page with store links. CSS swaps the button label to "Coming soon", hides the QR codes and greys the buttons; a small deferred script removes the `href` of the store links (and the redirect script on the share page returns early). Leave `downloadUrl` out of the JSON-LD until live. Going live is: remove the attribute, add `downloadUrl`, bump the sitemap `lastmod`. Keep the real tagged `href` in the HTML so nothing else changes on launch day.
  - On launch day, search the built output for the attribute (`rg -l 'data-play="soon"' _site`) instead of trusting a list of pages: legal pages and the 404 get it too as the site grows, and a checklist written earlier named 3 of 8 (2026-12-21). Right after a Workers deploy one fetch still returned the old page from the edge cache; a second fetch was fresh, so recheck before concluding a page was missed.
  - One store live before the other (2026-12-27): make the attribute mean only the missing store. The live store's button comes first and works, the QR shows, the note names the missing platform, `downloadUrl` holds the live store alone, and the download page's redirect keeps only the missing platform's phones on the page.
- When store screenshots are redone (store-listing-aso), refresh the site's in-app gallery from the same raw captures, not from the captioned store images. Update captions and `alt` text that quote numbers on screen. If assets are cached long under the same file names, plan a cache purge or a renamed file.

### 8. AI search and agents

Content signals in `robots.txt`, a generated `llms.txt` with an explicit UTF-8 charset, `Link` headers to `llms.txt` and the sitemap, and what to leave to the Cloudflare dashboard or skip (Markdown for Agents on Free, API Catalog on a content site). Google says none of this is needed for AI Overviews, so keep it cheap. Details and how to measure: [references/ai-agents.md](references/ai-agents.md).

### 9. Verify

Run the acceptance checks below, take screenshots, and send the diff to an independent reviewer before reporting.

## Evidence rules

- Quote file:line for each issue and the live `curl` result for status codes and headers.
- Every fact added to FAQ, title or JSON-LD must come from the app data or the visible page. Cite where (for example `LICENSES` in `app.js`).
- Search ranking claims need source links from an actual search, dated. Search results vary by country and change daily; say so.
- Say what was not verified: Search Console data, real ranking, the host dashboard, regulations quoted by third-party sites.

## Failure handling

- Headless Chrome screenshots at 390px look cut off: headless has a minimum window width. Compare with the live site at the same size before calling it a layout bug.
- To see a phone width in headless Chrome anyway, put the page in an iframe of that width on a small host page (served on another local port) and screenshot the host: the iframe's viewport is exactly the width, so the page's media queries apply (Chrome 2026-12, 360 px). A URL with `#anchor` gave a blank screenshot, and a short window (80 px tall) hung: take a tall full-page shot and crop it (`sips -c <h> <w> --cropOffset <y> 0`). Bound each run with `timeout`.
- A new header nav link can wrap the nav onto two lines at the widths just above the breakpoint that hides it. Shoot the header at the breakpoint + 1 px and a few widths above, add `white-space: nowrap` to the links, and move the hide breakpoint up if needed (2026-12-04).
- A local preview with `python3 -m http.server` sends `Last-Modified` and no `Cache-Control`, so the browser kept an old stylesheet and the new page showed unstyled (2026-12-09). Serve previews with `Cache-Control: no-store` (a small handler that also maps `/page` to `page.html`, as the host does), or have the user hard-reload. Not a production issue on Cloudflare Workers static assets: they sent `Cache-Control: public, max-age=0, must-revalidate` for the stylesheet (checked 2026-12-09).
- `wrangler dev` serving a build folder returns 404 for every path after that folder was deleted and rebuilt: restart it. A watch rebuild that keeps the folder does not trigger this (wrangler 4.170.0, 2026-12-02).
- Live site does not change after merge: the host may deploy another branch, or the build failed. Ask the user to check the deployments page; do not guess.
- `rm` or destructive commands blocked: list the files and the command, let the user run it with `!`.
- HTML validator floods with style rules (`void-style`, `doctype-style`): rerun with those rules off and compare against the base commit, report only new problems.

## Approval points

Ask before:
- Changing the H1, hero copy, or any recorded design decision.
- Renaming a repo, domain, or URL slug (breaks backlinks; see `seo-indexing-and-launch`).
- Deleting files from the deploy branch.
- Committing, pushing, merging, or anything that deploys to production, unless the user already asked.

## Output

1. Audit table with priorities and owner (code vs user).
2. The diff: head tags, JSON-LD, sitemap/robots/headers, 404, media and fonts, content.
3. Verification results (commands and outcomes) and reviewer findings.
4. External steps for the user (Search Console, `www` redirect, posts), carried forward until verified done.
5. Upkeep notes: what to update on each release (version text, `softwareVersion`, `lastmod`, FAQ numbers).

## Acceptance checks

- [ ] Every indexable page has title, description, canonical, OG tags with an absolute 1200x630 image.
- [ ] JSON-LD parses; `FAQPage` text equals the visible FAQ (`scripts/check_faq_jsonld.py`); no invented ratings.
- [ ] `robots.txt` and `sitemap.xml` return 200 with the right content type on the live domain; sitemap is valid XML.
- [ ] Unknown path returns 404, preview domains and repo files send `noindex`.
- [ ] Hero media and fonts: no GIF in the hero, fonts self-hosted or justified, preload URLs equal the URLs CSS requests.
- [ ] HTML validator and CSS linter clean for new code; no horizontal scroll at phone width.
- [ ] Only one `h1`; added text has 4.5:1 contrast in light and dark themes.
- [ ] Generated pages measured after build: titles at most 60 and descriptions at most 160 characters; thin pages `noindex` and out of the sitemap.
- [ ] Store links from the site carry a referrer or campaign, except JSON-LD. Share pages forward the `utm_source` of their own URL instead.
- [ ] Reviewer pass done; README or task list records SEO upkeep rules.
