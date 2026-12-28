---
name: product-idea-research
description: Research a product idea before building it, or decide whether to pivot or close an existing project. Runs a structured market check in 4 parallel tracks (competitors and free substitutes, demand and willingness to pay, technical feasibility and unit economics, alternative directions), tags every claim by evidence strength, scores the idea, and ends with a go, pivot or close verdict plus a cheap validation plan with kill criteria. Use when the user says "research this idea", "is this worth building", "should I release or close this project", "can this make money", "what else could this app become", "nghiên cứu thị trường", "có nên làm/release không", "có kiếm được tiền không", or before starting any new app, SaaS or feature that costs real money per use.
---

# Product idea research

Most small-team projects fail on distribution or on a free substitute, not on code. This skill answers "should we build (or keep) this?" before more code is written. It produces one report with a clear verdict, not a survey.

## Activation triggers

- A new project, app or paid feature is about to start.
- An existing project is unreleased or stalled and the user asks whether to release, pivot or close it.
- The user asks whether an idea can make money, or what a codebase could be turned into.

Not for: store listing work (store-listing-aso), launch posts and SEO (seo-indexing-and-launch), pricing a live product with real usage data.

## Required inputs

Ask only what the repo and the conversation cannot answer, in one question round:

1. The idea in one sentence: who, what job, what output. If a codebase exists, read its docs (description, plan) instead of asking.
2. Target market: country or language, consumer or business.
3. Team: solo or small team, skills, hours per week.
4. Distribution the user is willing to do: app store search (ASO), short-video content (TikTok, Reels), B2B direct sales, paid ads, an existing audience. This decides more than the idea itself.
5. Budget for per-use costs (AI API, SMS, storage) during validation.

## Workflow

### 1. Frame the question

Write the decision in one line, for example "Build <idea> for <user> in <market>, or pivot, or close". List what is already known from the conversation so research does not repeat it.

### 2. Run 4 research tracks in parallel

Use the deep-research skill when the session has it (it handles subagents, notes and the report). Otherwise spawn one research subagent per track in a single message. Track briefs and must-answer questions: [references/research-tracks.md](references/research-tracks.md).

| Track | Core question |
|---|---|
| A. Competitors and free substitutes | Who already does this, at what price, and does a platform giant give it away? |
| B. Demand and willingness to pay | Who has the pain, how many of them, what do they pay today? |
| C. Feasibility and unit economics | Can current tech do it well enough, and what does one use cost? |
| D. Alternative directions | What else could the same assets (code, tech, audience) become? |

Give each track the date, the market, and the evidence tags below. Expect each track to need 25 to 35 tool calls when it covers many products; split a track rather than starving it.

### 3. Mandatory checks (the report must answer each)

1. **Free giant check.** Does Google, Apple, Microsoft, OpenAI, Meta, Amazon, Canva, or the target marketplace or OS ship this free or bundled? Check the latest announcements, not last year's knowledge. If yes, the idea needs a clear edge the giant will not copy (workflow, niche data, local market, B2B integration).
2. **Platform-native check.** Does the platform where the user's customer works (marketplace seller center, Shopify, the OS camera) do it inside their workflow? Inside-workflow tools beat standalone tools even at higher prices.
3. **Unit economics.** Cost per use from official pricing pages (with access date), plus hidden costs: input tokens, reasoning or thinking tokens, retries (assume 20 to 30 percent until measured), storage, payment and store fees (15 to 30 percent). Compare with competitor price per use. If cost per use is above what competitors charge, stop here.
4. **Distribution fit.** Name the one channel that can bring the first 100 paying users, and whether the user is willing to run it. No channel the user will run means close or change the idea.
5. **Policy and legal risk.** Copyright (for example translating or redistributing others' content), app store review rules (account deletion, AI content, user-generated content), regulated output (labels, medical, legal, finance).
6. **Model and API freshness.** For AI products, confirm current model IDs, deprecation dates and parameters on the official docs. Model lineups change every few months.

### 4. Tag every claim

| Tag | Meaning |
|---|---|
| [fetched] | The researcher opened and read the page |
| [snippet] | Only seen in a search result summary |
| [vendor] | The seller's own claim (users, revenue, quality) |
| [estimate] | A third-party estimate (Sensor Tower, Appfigures, Sacra) |
| [inference] | The researcher's reasoning, no direct source |

Every price and number carries a date. A verdict must not rest only on [snippet] or [vendor] items; say so when it does.

### 5. Score and decide

Score with [references/scorecard.md](references/scorecard.md). The verdict is one of:

- **Go**: build or release as planned, with the fixes the research found.
- **Pivot**: name one direction (not a list), why it beats the current one, and what to reuse.
- **Close**: say what to keep (code, lessons, reusable modules) and stop.

When the evidence is weak, still give a verdict, but make the validation plan decide it.

### 6. Cheap validation plan (private, before more code)

Never show an unreleased idea in public: no waiting list, signup or fake door page, public pre-sale, teaser video or community post (owner's rule, 2026-12-28: competitors clone an idea as soon as it is visible). Promote only once people can download or buy the product.

Pick 2 or 3 steps that take days, not weeks, and set a kill criterion for each:

- **Manual quality test**: run 20 to 30 real samples from the target user through the core tech by hand (playground, script). Kill if fewer than about 80 percent are usable without edits.
- **Talk to users**: 5 to 10 target users, ask what they use and pay today. Do not pitch. Kill if none has paid for a workaround.
- **Competitor evidence**: read the 1 to 3 star reviews of the closest competitors and check search volume for the main keywords. Kill if no repeated complaint or unserved keyword gives the idea an edge.
- **Concierge**: deliver the result by hand to 3 to 5 users for money before automating. Reach them one to one, not by a public post.

When these pass, the market test is a small release that sells from day one. Set the kill criterion on real purchases before the release, not on signups. Secrecy only buys a short head start, since a live product gets cloned too: an idea with no edge still scores 0 on the Edge row.

### 7. Report

Verdict first, then: the decision table (scorecard), competitors and prices table, demand evidence, feasibility and cost per use, alternative directions compared, risks, validation plan with kill criteria, and gaps that could change the verdict. Keep sources linked and tagged. Write in the user's language.

Save it in the project's repo in the same task, a report that exists only in the chat is not done:

- `docs/MARKET_RESEARCH.md`: the report, with the date, links to the raw notes and the evidence tags.
- `docs/research/<YYYY-MM-DD>/`: one note per track, plus the raw store data and scripts with a README on how to rerun them, when there are any.
- Research again later: add a new dated folder and update the report. When the plan changes after scoring, score again and say which rows moved.

### 8. Next steps after a Go

The report is not a build plan. After a Go (or an approved pivot), the order is:

1. Write the product description, `docs/DESCRIPTION.md` (idea, scope, never-build list, phases with exit criteria). Mark which lines the owner decided and which are proposed, and compare the features with the owner's template and shipped apps: a default is dropped only when the owner says so. The owner approves it.
2. Design before code: follow `app-design-workflow` (style options from real apps, the owner picks, every screen mocked, the owner approves the full set).
3. Create the app from the owner's template (for Flutter: `flutter-new-app-from-template`), then a short tech spike on the riskiest part, then screens against the approved mockups.

Validation steps from step 6 run alongside design. They never replace the design phase in the description's phases (seen 2026-12-22: a description listed validation, then MVP, and skipped design).

## Approval points

- Research only. Do not change code, close repositories, delete projects or cancel services; the user decides after reading the report.
- Ask before spending money on validation (ads, paid API runs beyond a few test calls, domains).

## Known pitfalls (checked 2026-11)

- Web search tools often return no Reddit or Facebook group threads. Note it as a gap and ask the user to read the communities directly; do not treat "not found" as "no demand".
- Marketplace features are often reported only by seller blogs. Look for the official announcement before resting a verdict on it, and mark it unverified if none is found.
- Revenue figures for apps are almost always third-party estimates or founder claims. Use them as order of magnitude only.
- A research subagent's "competitor X does not have feature Y" is often wrong when it read only a third-party listing. Before an absence claim decides a scorecard row (especially Edge), open the competitor's own integrations, pricing and docs pages, or its `llms.txt` and `sitemap.xml`, and confirm it yourself (seen 2026-11: a listing site omitted an integration the vendor's own site showed).
- Check an existing design doc's "market" section against fresh research before building: such sections go stale within months as small competitors launch.
- AI price tables list output cost only. Real cost per use is often 1.5 to 2 times higher after input, reasoning tokens and retries [inference].
- A consumer utility that a free OS or super-app feature covers rarely earns enough to cover per-use AI costs. B2B or workflow-embedded versions of the same tech usually have better odds [inference].
- Run this skill before the first design doc, not after code exists. A quick look at one competitor plus one second opinion is not a substitute: it skips demand, unit economics and alternatives, and those are the tracks that change the verdict (seen 2026-12: a project was built for a day before the research, which then moved the score and the edge).
- Marketing and social tools: the free giant check must include each platform's native scheduler and the stores' own campaign analytics. Checked 2026-12-02: Meta Business Suite schedules Facebook and Instagram up to 29 days ahead, TikTok Studio up to 10 days [snippet]; Play Console filters store listing conversions by `utm_source` and `utm_campaign`, groups small sources as "Other"; App Store Connect campaign links show a metric only at 5 or more in the date range and count first downloads within 24 hours of the tap [fetched]. Per-post install numbers are too thin for small apps.
- Selling SaaS from Vietnam (checked 2026-12-02): Stripe does not support Vietnam directly and Lemon Squeezy has closed new signups [fetched]. Polar (merchant of record) lists Vietnam for payouts through Stripe Connect Express with a domestic bank account, 5% + 0.50 USD plus 1.5% for non-US cards [fetched]. Individual seller onboarding not verified yet. Paddle and Creem payouts to Vietnam unconfirmed.
- Selling a human service (consulting, done-for-you work) rather than software, checked 2026-12-02: Polar's acceptable use lists "human services" as prohibited and Paddle bans "pure consulting or advisory services" [fetched], so merchant-of-record platforms usually do not fit. Realistic routes are Fiverr (about 20% seller fee) or Upwork (0 to 15%) [snippet], or a direct invoice. A deliverable sold inside an Android app (a report shown in the app) can go through Google Play Billing instead, which also solves payouts for a seller whose country Stripe does not support [inference, not verified with Play policy support]. Score the hours per job in unit economics: a service with no per-use cost can still fail on the owner's weekly hours.
- Indie revenue floor (checked 2026-12-22): category revenue totals (Appfigures, Sensor Tower) are dominated by a few paid-acquisition apps and say little about a solo launch. For the realistic floor, look up small apps of the same kind on `whatsthe.app` and `trustmrr.com`, which show RevenueCat-connected MRR [estimate, self-connected]. A crowded consumer niche often shows 2026 indie launches at tens to a few hundred USD MRR after months.
- Consumer utility channels (checked 2026-12-22, one category): no app in the niche grew mainly through Reddit; the one breakout grew through TikTok virality. Large subreddits limit self-promotion (r/apple: Sundays only, comment history needed [snippet, user reports]). Treat Reddit as a feedback channel, not a growth channel, unless the research finds a case in that niche.
- Brand name check: run each candidate through the iTunes Search API and `google-play-scraper` `gplay.search({term, num})`, then look for an exact-name app in the same category. In a crowded niche most invented names are already taken, so check 25 or more. The iTunes API started returning HTTP 403 after a burst of calls from one IP (seen 2026-12-22): space the calls and recheck the final pick just before reserving it in App Store Connect, where the exact-title uniqueness check happens.
  - An exact-name search is not enough: also search the names it sounds like when said aloud (one letter added or dropped, words reversed, a famous app it rhymes with). Seen 2026-12-23: a candidate came back clean, but the name one letter longer was used by five apps in the same niche, and another candidate sounded like a top photo editor. Names in short-video channels are heard before they are read.
  - A clean store search is not enough either: check the `.com` and `.app` domains (`whois`, and RDAP `https://pubapi.registry.google/rdap/domain/<name>.app`, where 404 means free) and open any site found. Seen 2026-12-23: three candidates with zero store hits each had a pre-launch site for an app in the same niche, on domains registered one to three months earlier. In a hot niche, reserve the domain and the App Store Connect name as soon as the name is picked.
- An idea copied from a viral post (a web game, a TikTok demo): sort the competitor list by release date (`released` in `google-play-scraper`, `releaseDate` in the iTunes API), not by installs. Seen 2026-12-22: a viral web game was followed by more than 20 near-identical store apps in about 10 weeks, each with under 1,000 installs and the same marketing claim. Store search by installs hid the wave, since the old leaders filled the top results. A wave like this means the "edge" row scores 0 unless the plan differs in more than polish.
- Done-for-you work inside customers' store accounts: Google terminates "related" developer accounts together and does not publish the linking signals [fetched, Play help 2491922]. Prefer offers that need no account access (async review reports), and treat hands-on access as a capped add-on with a dedicated Google identity and least-privilege invites.
- Use the product that inspired the idea (play it, not only read its page) before listing differentiators or drawing styles. Seen 2026-12-23: only the page text had been read, and a later play session showed that the daily challenge, the collection and a core interaction already existed there, so the edge section and the picked style both had to change.
