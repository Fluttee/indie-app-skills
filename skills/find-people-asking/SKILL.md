---
name: find-people-asking
description: Find public posts where someone asks for what an app does, and draft replies a person sends by hand. Covers which sites' rules leave room for an automated search (Hacker News, Bluesky) and which do not (Reddit, GitHub, Dev.to and others), working endpoints and fields, how to measure demand before building, and how to keep an AI agent from inventing links or spamming. Use when building social listening, lead finding or "who is asking for this" features, when choosing a source to search, or when asked "can we read Reddit for leads".
---

# Find people asking

Search is the easy part. Most launches have nobody asking on the sites a tool may read, so measure first.

Rules read and endpoints called on 2026-12-16. Terms change: read them again before a release.

## Sources

| Site | Use | Why |
| --- | --- | --- |
| Hacker News, `hn.algolia.com/api/v1/search_by_date` | Yes | Public, no key. The site's guidelines refuse text written or edited by AI, so offer no draft. No terms or rate limit found for the search API |
| Bluesky, `api.bsky.app/xrpc/app.bsky.feed.searchPosts` | Yes | Its `robots.txt` allows crawling the public API. No login needed. `public.api.bsky.app` answered 403 for this method. Commercial posts must say so |
| Reddit | No | Data API Terms: commercial use needs a separate agreement. `robots.txt` blocks all, `search.json` answers 403. Public API access ends in March 2027 (TechCrunch, 2026-09-30); GummySearch closed because it could not agree terms with Reddit |
| GitHub | No | Acceptable Use section 7 names only researchers and archivists |
| Dev.to | No | Terms: viewing only, not for a commercial purpose |
| Lemmy.world | No | `robots.txt` blocks `/search/`; not a marketing channel by its terms |
| Mastodon | No | Word search gives nothing without a login, only hashtags. Terms not read |
| Stack Exchange | Not decided | API terms and rules on AI text not read |
| X | Paid | Official recent search with the user's own key: 0.005 USD for each post returned, last 7 days. The terms forbid reading the site by machine |
| Threads | After review | Official keyword search, free, but the app must pass Meta's App Review. Before that it finds only the user's own posts |
| Facebook | No | No API for groups or public posts (group API removed in 2024, third-party sources). Automated reading needs Meta's written permission |
| Quora, Product Hunt, Indie Hackers, Lobsters, Voz | No | `robots.txt` blocks it, or no free way to read |

For the rest, open the site's own search page in the person's browser with the words filled in. X, Threads and Facebook were opened this way on 2026-12-17 and work.

### Reading those pages with an extension

Only when the owner accepts the risk: the terms of X and Meta forbid it and an account can be blocked. Tell the user that next to the tick box, and leave it off until they tick it.

- X (`/search?q=...&f=live`): `article[data-testid="tweet"]`, date and link in `a[href*="/status/"] time`, text in `[data-testid="tweetText"]`, ads hold `[data-testid="placementTracking"]`, no results shows `[data-testid="emptyState"]`.
- Threads (`/search?q=...&serp_type=default&filter=recent`): the page carries JSON in `script[type="application/json"]` under `searchResults`; each `post` has `code`, `taken_at`, `user.username`, `caption.text`. About 5 posts.
- Facebook (`/search/posts/?q=...&filters=<base64>`): JSON under `serpResponse`; each `story` has `permalink_url`, `creation_time`, `actors`, `to` (the group) and the text in `comet_sections.content.story.message.text`. On screen the link and date are hidden. The filter for recent posts is the base64 of `{"recent_posts:0":"{\"name\":\"recent_posts\",\"args\":\"\"}"}`.
- Reddit: page not checked.
- One tab, a few searches a site, sites in turn, a pause on each page. A page that is not a list of posts means stop on that site, and say which site: "nobody is asking" and "could not read" are different answers.
- Give the agent two calls, one that starts the browser and one that waits up to 40 seconds and returns what is there. One call for the whole search may outlast the agent's patience.
- `chrome.runtime.reload()` on an unpacked extension made it vanish in headless Chrome for Testing. Send the extension's version with each call and ask the person to press Reload instead.

An AI with a web search tool is not a substitute: results came without dates, and Reddit could not be searched.

## Fields

- Hacker News: `tags=(ask_hn,comment)`, `numericFilters=created_at_i>SECONDS`, `hitsPerPage`. Text is HTML in `comment_text` or `story_text`. Link: `news.ycombinator.com/item?id=` plus `objectID`.
- Bluesky: `q`, `sort=latest`, `since`, `limit` (25 works). Text in `record.text`. Link: `bsky.app/profile/HANDLE/post/` plus the last part of `uri`.
- All words must match. Two to four words work, longer searches find nothing.

## Measure before building

Ten searches for each app, 60 days, then let a model keep only posts where a real person asks or has the problem. On six small apps, 907 posts gave about 35 for one app (Android developers who need testers) and 0 to 3 for each of the others. Most of the rest were other makers' ads. It took one script and about 0.56 USD.

## Keep it honest

- The app fetches, the agent gives words and picks **by number**. It can then not save a link it made up.
- One post for each person: people repeat the same request for days.
- Cap a run at about 5 people. The same reply to many is spam.
- The reply answers first, then says the app is the writer's own.
- Tell "nobody asks" apart from "a site did not answer", for each site.
- If the app is not out yet, the drafts say so, and there is little point in sending them. Wait for the launch.
- Give the agent no tool that sends.
- Draft a reply only when the person asks for one: most posts found are never answered.
- Left alone, the model speaks for the maker: it promised to join a stranger's test group with a phone nobody mentioned. Forbid promises and claims about the maker, and forbid mentioning that rule, or the reply opens with "I can't promise".
