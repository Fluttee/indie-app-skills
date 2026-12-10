# Research track briefs

Fill the placeholders and give each brief to one researcher. Add to every brief:

- Today's date, the target market and language, and "prefer sources from the last 12 months".
- The evidence tags from SKILL.md, and "do not invent numbers; mark gaps".
- The notes file path for that track.

## A. Competitors and free substitutes

Objective: a factual map of who already solves `<job>` for `<user>`, so we can see whether a new `<form: mobile app / web SaaS / plugin>` has room.

Must answer:

- Free substitutes from giants: OS features, super-apps (Google, Apple, Meta, OpenAI, Canva), and the platform where the user works (marketplace seller center, Shopify, CMS). Latest announcements with dates.
- Dedicated products: name, target user, how the output looks, batch or single use, platform (web, mobile, API, plugin), price per use and per plan, free tier.
- Traction: store ratings and review counts, download or revenue estimates, funding, launches. Mark estimates.
- Complaints in reviews: quality, speed, paywall surprises, missing features. These are the openings.
- Which competitors live inside the customer's workflow versus standalone.

Sources: official product and pricing pages, App Store and Google Play listings, plugin marketplaces (Shopify, Chrome, Figma), Product Hunt, G2, Capterra, Trustpilot, tech news.

Reading Google Play listings (checked 2026-12-08):

- A plain page fetch (WebFetch, curl without JS) returns only the title and navigation shell: the listing body, rating and reviews are rendered by JavaScript.
- What works: the npm package `google-play-scraper` (v10) in a scratch folder. `gplay.app({ appId, lang: 'en', country: 'us' })` gives installs, rating, rating histogram, last update, IAP price range, ads flag, full description and "What's new". `gplay.reviews({ appId, lang, country, sort: gplay.sort.NEWEST, num: 150 })` gives recent reviews with stars, date and whether the developer replied.
- Small apps often return no rating (Play hides it below a minimum count) and no reviews for one language: say so, and read the description only.
- Print descriptions in full before judging features. Cutting them short drops feature lists that sit at the end.
- A histogram that is 100% five stars, plus developer replies on nearly every review, suggests invited reviews: learn from the reply habit, not from the score.
- A listing is marketing copy. Its rules can differ from what the app does, so mark listing-only facts as not verified on a device.

## B. Demand and willingness to pay

Objective: evidence for or against people paying to solve `<job>`, sized for `<market>`.

Must answer:

- Who has the pain, and how many of them (cite population figures, note conflicts between sources).
- Is there an external push: platform rules, regulations, conversion data?
- What people use today (manual work, freelancers, generic tools) and what they pay. Freelance gig prices (Fiverr, Upwork, local marketplaces) are a good proxy.
- First-hand voices: Reddit, forums, Facebook groups, local communities. If the search tool returns none, say so as a gap.
- Search interest for the main keywords in the target language (Google Trends or keyword tools), or mark it as a manual check for the user.

Sources: platform help centers and seller rules, community threads, gig listings, industry reports, local-language blogs.

## C. Feasibility and unit economics

Objective: can current technology deliver `<output>` at the quality users need, and what does one use cost?

Must answer:

- Current model or service lineup with exact IDs, deprecation dates, and parameters (from official docs, with access date).
- Quality evidence for this exact task: benchmarks, independent tests, failure modes. Cover the target languages or data types specifically (for example scripts with diacritics, non-Latin scripts, small text).
- Alternative pipelines (classic or hybrid) and when they are more reliable.
- Official price per use for each option, plus hidden costs: input tokens, reasoning tokens, retries, storage, rate limits, free tiers.
- A cost per use estimate with assumptions stated, compared with competitor prices from track A.

Sources: official docs and pricing pages, benchmark papers, independent technical blogs, community tests.

## D. Alternative directions

Objective: compare other products the same assets (`<codebase capabilities>`, `<tech>`, `<team skills>`) could become.

Must answer, for each candidate (start with 5 to 8, add better ones found):

- Key competitors and prices.
- Revenue evidence (estimates, funding, indie revenue posts), tagged.
- Willingness to pay and who pays (consumer or business).
- Distribution channel and how hard it is for a solo or small team.
- Main risks: free giants, copyright, store policy, regulation, trend decay.
- An inferred ranking with reasons, and which candidates to avoid.

Sources: store listings, app revenue trackers' public posts, funding news, indie maker posts (IndieHackers, r/SideProject), market articles.
