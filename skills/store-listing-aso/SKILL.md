---
name: store-listing-aso
description: Audit and improve a mobile app's store listing on Google Play and the App Store (ASO), produce captioned marketing screenshots from real app captures, and check Play Console for pending work before and after a listing change. Covers title, short and full description keywords, competitor comparison, screenshot lineup and captions, store size and framing rules, rendering screenshots with HTML and headless Chrome, capturing a clean simulator (status bar, demo data, ads and paywall off), Publishing overview and managed publishing, trader status, tags, contact details, Data safety (collected vs shared, the end-to-end encryption exemption, the Delete account URL page), whether to add other-language listings, App Store header and search results creative assets (sizes, safe areas, rendering a looping header video), the crops of the Play feature graphic and the website share image (og:image) in Play search and Facebook previews, App Store keyword field and extra storefront localizations, Play metadata policy, Android vitals thresholds, and what blocks a first App Store submission. Use when the user asks "optimize my store listing", "why doesn't my app show up in Play search", "make store screenshots", "redo the screenshots with captions", "design the App Store header", "the feature graphic or share image is cut off", "check Play Console", "what blocks my first App Store submission", or before and after a release.
---

# Store listing and ASO

Most installs of a utility or study app come from store search. Store search ranks on the words in the listing, and converts on the first 2 or 3 screenshots and the rating. This skill audits the listing against the top competitors, rewrites the text, rebuilds the screenshots from real captures, and checks the console for anything left unsent.

## Activation triggers

- "Optimize the store listing", "add keywords", "my app is not found by its own name".
- "Make or redo store screenshots", "add captions to screenshots", "screenshots for a new device size".
- "Design the App Store header", "header and search results asset", "creative assets for iOS 27".
- "Check Play Console", "is there anything left to do in the console", after the user edits a listing.
- Before the first public release, and after a big UI change.

Not for: website SEO (landing-page-seo), indexing and launch posts (seo-indexing-and-launch), paid user acquisition, App Review rejections about hidden features (app-store-remote-config-review).

## Required inputs

Ask only for what the repo, the live store page and the console cannot answer:

1. Store links and package or bundle ID. Which stores are live, which are pre-release.
2. Main market language and country.
3. Whether the user wants the agent to change anything in a console, or only to draft and check. Default: draft and check only (see Approval points).
4. Device available for captures (an already-running simulator or emulator). Never create or boot a new one without asking.

## Artifacts read

- The live store page in the target language (`?hl=<lang>&gl=<country>` on Play) and the top 5 results for 2 or 3 keyword searches.
- App facts the text will claim: data files, config, feature flags, current version, pricing, what the paid tier unlocks. Every claim in the listing must come from code or data.
- Existing listing files in the repo (store screenshots folder, release notes, metadata) and the website's About page, so wording stays consistent.
- Project notes about features that are built but switched off (for example a future data set behind a remote flag). Do not advertise them.

## Workflow

### 1. Audit the listing (report before editing)

Run [references/listing-audit.md](references/listing-audit.md). Report one table comparing the app to the top 5 competitors: title length and keywords, short description length, full description length and sections, rating and count, screenshot style. Then list fixes in priority order with an owner (agent drafts, user pastes or uploads). Typical order: full description, title, short description, review prompt timing, screenshots, release notes, Data safety.

Zero ratings with a review prompt in the code: break the prompt's analytics event down by result before changing thresholds. In 11/2026 one app's prompt was skipped by design right after an exit interstitial, and that skip took 25 of 42 prompt chances (only 2 real requests in 28 days), while the passed-exam threshold blocked only 8. The fix: when every review condition is met, skip the exit interstitial on that exit so the prompt shows instead. Not yet measured after release.

Review prompt rules (checked 12/2026):
- Never ask "Do you like the app?" or which star count before the store's review card, and never route low stars to a feedback form first. Google's In-App Review API guidelines forbid any question before or while the card shows. No copy that asks for 5 stars or begs not to rate low, however playful: both stores treat it as steering ratings.
- An app-made invite (after a milestone, for example) may show a "Feedback" button next to "Rate" and "Later", as equal choices with no sentiment question deciding which one appears, so an unhappy user has a way to reach the author. Hide it when feedback cannot be sent, and count it as "Later" for the pause. A neutral title ("Rate the app") and the app's own thank-you voice work better than an opinion question. Decided 12/2026, not yet seen through a store review or measured.
- When the owner wants better ratings over more ratings, raise the thresholds (launches, days since install, core actions done) so only learners who stayed are asked. Apply the same thresholds to any app-made "rate us" dialog (after a milestone, for example), and treat its "Later" as a pause (about 7 days) for every prompt, the store card included. One case: a device asked on day 3 by the app's own dialog, which tapped "Later", got the store card 6 hours later and left 4 stars.
- Keep those numbers (launches, core actions, days, "Later" pause, days between store requests, requests per year) in a remote config group, not as constants, so they can be tuned from real data without a release. Give each key a range and fall back to the built-in value when a remote value is outside it or of the wrong type, so one bad value cannot make the app ask on every launch. A `max requests per year` of 0 works as an off switch. Values apply on the next cold start after the config is activated, and only builds that read the group follow it (decided 12/2026).
- Log one prompt event at every chance to ask, with a `source` (which good moment) and a `result` naming the first check that held it back, so the thresholds can be tuned from data. Order the checks so the reported reason is the real one: pause or cooldown first, then eligibility (moments, days), then anything situational (an interstitial just shown) last. One app checked the interstitial before eligibility, so users not yet eligible were logged as blocked by the ad and the ad looked like the main blocker (12/2026). `requested` only means the app asked: the stores cap the card and never say whether it showed.
- A good moment often opens something else too: an unlock screen, a "turn on reminders?" sheet after the first daily task. Asking right then puts the store card over it. Let the code that opens the other screen say so (a bool), count the moment, skip that ask and log it as its own result (`busy`), so the next moment asks. Search every place that calls the prompter for a push or sheet in the same handler (found in two of three places in one game, 12/2026, covered by widget tests, not yet seen on a device).
- A game with few returning players: add more kinds of good moments (daily challenge, level finished) before lowering the days since the first one (decided 12/2026, not yet measured).
- Trace a star-only rating (no text, so no name and no reply): Play Console Ratings gives the day, device model, Android version and app version of each rating in its breakdown tables (a row whose average is below 5). For the exact time, Download reports > Reviews > the month: the CSV lists star-only ratings too, with `Review Submit Date and Time` in UTC to the second, the device codename (not the model number) and the version code (checked 2026-12). In GA4 Explore, a Free form filtered by that device model, with rows Date + hour, App version, Event name and the prompt event's result parameter, shows the device whose prompt result was "requested" that day. User explorer then shows that device's whole history. Works while few users share the model. The star count itself never reaches the app.

### 2. Rewrite the text

- **Title** (Play 30 characters, App Store name 30): brand plus the 1 or 2 strongest keywords. Changing the store title does not change the name under the icon on the device; that comes from the build.
- **Short description** (Play 80) or **subtitle** (App Store 30): use nearly all of it, keyword first, a concrete benefit.
- **Full description** (Play 4,000): Play indexes it for search. Aim for 2,500 to 3,500 characters, short sections with plain uppercase headings and bullet lines, keywords placed naturally, a data source line and a disclaimer when the content comes from an authority the app is not affiliated with. The App Store does not index the description; use the 100-character keyword field there instead (comma separated, no spaces, no words already in the name).
- The App Store keyword field counts characters, not bytes: a 99-character Vietnamese set (about 125 UTF-8 bytes) saved fine in 11/2026. It can only be edited while a version is being prepared, not while one waits for review.
- Keyword field rules, the extra localizations each App Store storefront lists, Play's title and screenshot policy, and Android vitals thresholds: [references/store-rules.md](references/store-rules.md). Check the title and short description against Play's policy (no emoji, ALL CAPS, "#1", "Best", "Free", "% off") before showing the draft.
- **What's new** (Play 500 characters per language, App Store 4,000): keep it general, one to three short lines on what got better for the user (for example "Faster access to your lessons, smoother reminders and small fixes"). Do not list every change. Put the detailed list in a changelog (a website page or an in-app screen) and let the store text point there, so curious users visit the app or site instead of reading it all on the store. This is the owner's rule from 11/2026. Its effect on conversion has not been measured. When a version takes something away (a lower free limit), keep the line true but general ("Plan updates and improvements"), and do not list the limits in the notes or the store description (the owner's rule, 2026-12-16): the app and the pricing page show them.
- Do not mention features hidden behind flags, future data, or exact dates that are not published.
- Show the user the full text with character counts and wait for approval. An approval of the text is not permission to paste it (see Approval points).

### 3. Screenshots

Details, sizes and the render script: [references/screenshots.md](references/screenshots.md).

- Lineup first: the first 2 or 3 images show up in search results, so lead with the core action and its outcome rather than a dashboard. Keep the set varied: at most 2 images of the same screen type. Typical set of 8: core action, home or progress, explanation or detail, result and review, list of content, reference or lookup, secondary feature, stats.
- Caption each image: a 1 to 4 word headline about the benefit and a one-line subtitle. Same font, color and device size on every image.
- Capture clean, real screens: ads and paywall off in the build used for captures, status bar override (9:41, full battery and signal), realistic demo data, no debug banners, no system dialogs. Accuracy matters: App Store guideline 2.3.3 requires screenshots of the app in use.
- Frame: for the App Store use no device frame or only an Apple-looking one; a generic or Android-looking frame on iPhone screenshots risks rejection. A rounded screen with the real status bar reads as an iPhone and is safe on both stores.
- Sizes: read each device tab's "Supported sizes" line in App Store Connect before rendering. The required iPhone tab changes over time (late 2026: medium display, 1206x2622, no 6.9-inch tab).
- Captures: no ads and no Pro. Turn ads off, leave Pro off. Drive a Flutter app with the flutter-vm-drive skill so captures can be redone.
- Render with HTML and headless Chrome (`scripts/render_store_shots.py`, needs Pillow; options for landscape, the Dynamic Island and matching an existing set), then build a contact sheet and show it. Commit the inputs (raw captures, shots files, fonts CSS, a README with the commands) in the app repo so the set can be rendered again. Show full-resolution crops when the user doubts sharpness; small previews look blurry.
- Keep sets the user wants to keep (for example the tablet set) and replace the old files only after approval. File names may change with the new order, so list the old files before deleting.

### 3b. App Store header and search results (optional)

Specs, safe areas, what the device preview crops, and a render recipe for a looping header video: [references/creative-assets.md](references/creative-assets.md).

- Recommend the header; for a new app keep screenshots as the search results asset.
- Headline inside the art safe area, 2 lines at most, no subtitle line, nothing important in the bottom fifth.
- Save every revision as a new file and ask the user to check it in the console's Preview on iPhone and iPad, both orientations.
- Play feature graphic and website share image: centre the logo and a 2-line headline, no subtitle; Play search and Facebook comment previews crop the sides (details in the same reference).

### 4. Check the console

Run [references/console-check.md](references/console-check.md) read-only. The most common miss: listing edits saved but never sent for review, or approved but not published because managed publishing is on.

Data safety answers and the Delete account URL page: [references/data-safety.md](references/data-safety.md). An app that makes accounts needs a public deletion page before the form can be finished.

When the user asks the agent to fill the console (listing text and graphics, a translation, Data safety, trader status, countries): [references/play-console-filling.md](references/play-console-filling.md). It covers why inherited graphics look grey in a translation, how the asset library assigns uploads, and the "Save draft" step Data safety needs after each dialog.

A game's first release: decide the countries that license games (China mainland, Vietnam, ...) with the owner before filling availability on either store: [references/game-country-licensing.md](references/game-country-licensing.md).

First release on a new personal Play account (closed test of 12 testers for 14 days) and the foreground service declaration: [references/play-first-release.md](references/play-first-release.md).

First App Store submission (version page items that block Submit, first-upload binary rejections): [references/app-store-first-release.md](references/app-store-first-release.md).

### 5. Follow-up

- Measure 2 to 4 weeks after the change: store listing visitors, install conversion, search ranking for the target keywords. Do not run a store listing experiment before there is enough traffic (a few hundred visitors per variant).
- Change one listing field per measuring window (for example the full description first, the title 2 weeks later), so the effect of each change can be told apart.
- Read a conversion drop by traffic source before blaming the listing. When visitors shift from shared links (high intent) to Play Explore (browsing), overall conversion falls while the listing is unchanged. Seen 11/2026 on one Play app: Explore visitors went from 8 to 65 in 28 days and conversion from 77% to 57%, then held at 57% for 2 weeks. A jump in device impressions with fewer installs points the same way: Explore shows the app, but only the icon, title and rating decide the tap.
- A keyword already in the App Store name that still ranks outside the top 50 is a competition problem (the top apps had 78K to 418K ratings, checked 11/2026), not a missing keyword. Moving it to the subtitle does not help. Ratings and downloads are the lever.
- In the audit, check whether another app in the results uses the exact same title. Two identical titles split the clicks, and the one with more ratings ranks first.
- Before proposing a new title, compare it with every title in the results for near copies too: swapped word order ("TestCircle" and "CircleTest") plus the same keyword phrase makes two apps look alike. Seen 12/2026: a drafted title was a competitor's live title with the brand's two words swapped, and the audit had listed that competitor without noticing.
- Other languages: add a listing only when the app itself supports that language. A translated listing for a single-language app brings installs that uninstall and rate low, and it replaces the default listing for users whose phone is set to that language. Custom store listings per traffic source are a better next step.
- Keep the website's in-app screenshot gallery in sync with new captures (landing-page-seo).
- Before blaming the listing for a Play ranking drop, check Android vitals: over 1.09% crash rate or 0.47% ANR rate across devices in the last 28 days lowers visibility (details in [references/store-rules.md](references/store-rules.md)).

## Evidence rules

- Competitor numbers (rating, count, text length) come from the live pages, dated. Search results change by country and day.
- Character counts are measured, not estimated. Count with code (`len()` on the exact string).
- Every feature or number in the text is traced to code or data; list the source when asked.
- State what was not verified (console screens the agent could not open, Data safety answers inside the questionnaire).
- Fetching Play pages: a plain `curl -sL` with a desktop browser User-Agent returned the full detail and search pages in 12/2026, while a generic web-fetch tool got an empty 38-character body for every detail page. The downloads band sits just before `Downloads` in the header block ("0+" means almost no installs).
- Scraping the Play web page: `aria-label="Rated ... stars"` (localized, for example "Được xếp hạng") also appears on the "Similar apps" cards. An app with too few ratings shows no rating in its header, so the first match on the page is another app's rating. Read the rating from the header block only. The full description is inside `data-g-id="description"`; count keywords there with code to compare against competitors.
- App Store Connect downloads by source: Analytics → Acquisition → Sources, metric menu → Downloads → First-Time Downloads gives totals per source (App Store Search, App Referrer, Web Referrer, App Store Browse). The default view is product page views as a daily average, which hides the totals (checked 11/2026).
- Play Console installs by source: Grow users → Overview, click the "Acquire" card to open Device acquisitions by Traffic source (Google Play search, Google Play explore, Paid and direct, Not attributed). As of 12/2026 it also counts installs from the direct install buttons on Play home, search results and top charts (a console banner announced this as new), so it is the number to use. The old Store analysis page only links here, and store listing visitors miss installs made without opening the listing. Seen 12/2026: no "Google Play search" row there while a signed-out web scrape showed the app at #15 to #26 for its keywords. The web ranking overstates what users see in the Play app, so trust the console row.

## Failure handling

- The app is driven by script for captures and the script fails mid-flow: stop before any submit or purchase step, check state, then continue. Chain irreversible steps only after an explicit success check, never with `&&` after a step that can fail silently.
- Captures differ in system chrome (status bar, cutout, breadcrumbs): make the set consistent before rendering.
- Headless Chrome needs absolute `file://` paths for local images and fonts.
- Headless Chrome on macOS lays a page out at least 500 CSS px wide: `--window-size=390,844` gives a 390 px screenshot cropped from a 500 px layout, so a phone-width check looks cut off on the right (Chrome 159, 2026-12-22, measured `innerWidth` with `--dump-dom`). For phone widths use `--force-device-scale-factor` with a wider window and scale down, or DevTools device emulation.
- A console page redirects to the home page: the URL guessed was wrong; navigate through the menu instead.

## Approval points

Ask before:
- Pasting text, uploading images, saving, sending for review, or publishing in any console. "OK" on a draft approves the content only.
- Creating, booting or erasing a simulator or emulator, or changing app config to turn ads or paywalls off (restore it after).
- Answering or changing policy declarations (Data safety, trader status, content rating).
- Deleting old screenshot files in the repo.

## Output

1. Audit table with competitor comparison and prioritized fixes.
2. Listing text with character counts, ready to paste.
3. Screenshot sets per store size, a contact sheet, and the lineup with captions.
4. Console check results: pending changes, required declarations with deadlines, optional improvements.
5. A short list of what the user does next, carried forward until done.

## Acceptance checks

- [ ] Title, short description and full description fit the limits, carry the target keywords, and every claim is traceable to code or data.
- [ ] Screenshots match each store's size rules, have one consistent style, show the real app, and lead with the core action.
- [ ] A header asset, if made, matches a supported size, has no alpha or forbidden content, and was checked in the console Preview.
- [ ] Config changed for captures (ads, paywall, status bar) is restored and the capture build is stopped.
- [ ] Console check done; the user knows whether changes are submitted and published.
- [ ] Nothing was submitted, published or declared without the user's explicit request.
