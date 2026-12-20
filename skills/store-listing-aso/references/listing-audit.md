# Listing audit

Run against the live store page and the top results. Record a dated table.

## Collect

1. Open the app's store page in the market language: `https://play.google.com/store/apps/details?id=<package>&hl=<lang>&gl=<country>`. Note title, short description, full description length, rating and count, downloads band, screenshots (count, captions, first 3), "What's new", Data safety summary.
2. Search 2 or 3 phrases users type before they know the brand (the generic category phrase, the phrase with the main number or standard, a phrase per user segment). Note where the app ranks (or "not in top 15") and the top 5 apps.
3. For the top 5: title, short description, full description length, rating and count, screenshot style.
4. Search the brand name alone on both stores. A same-genre app with the same brand can appear after launch: in 12/2026 one launched on Play 6 days after the audited app, and with 10+ installs against 0+ it ranked #1 for the brand. Play orders brand results by installs and engagement, not by who came first. Disambiguate on the website (JSON-LD `@id`, `sameAs` to both store pages, a line in `llms.txt`); a takedown needs a registered trademark.
5. Rate how hard each keyword is with the App Store's top results: `https://itunes.apple.com/search?term=<phrase>&entity=software&country=us&limit=200` gives order (close to, not the same as, store search) and `userRatingCount` per app. A phrase whose top 3 have 0 to 5 ratings is winnable for a new app; one whose top 6 have 5K to 85K is not (checked 12/2026). Find the app's own position by `trackId` in the same list.
6. In the app: check when the in-app review prompt can show. Thresholds that need many successful sessions mean a young app with few users never asks anyone.

## Compare

| | This app | Top 5 range |
|---|---|---|
| Title | text (n/30) | keywords they share |
| Short description | n/80 | |
| Full description | n characters | |
| Rating | value (count) | |
| Screenshots | raw or captioned, first image | |

## Typical findings, by impact

1. Full description of one or two sentences: the app has almost no indexed keywords. Highest impact on Play.
2. Title uses only the brand when the brand is a generic phrase or unknown: add the top keywords up to 30 characters.
3. Short description well under 80 characters.
4. Zero ratings: review prompt too strict or too late; ask friends and early users for honest reviews; reply to every review.
5. Raw screenshots, first image a dashboard: caption them and lead with the core action.
6. "What's new" written for the developer ("fix tab bar color") or listing every change: write one to three general lines for users at the next release, and keep the detailed list in a changelog.
7. Title or icon with emoji, ALL CAPS, "#1", "Best", "Free" or a discount: against Play's metadata policy ([store-rules.md](store-rules.md)). Fix before anything else on Play, since it can get the update rejected.
8. App Store keyword field padded with words Apple already matches: words in the name or subtitle, plurals next to their singular, "game" in a game category. In 12/2026 one English set wasted about 25 of 100 characters this way. Japanese, Korean and Chinese fields often sit at 40 to 60 characters because their words are short: fill them to about 100. Check with code (split on commas, compare with the name and subtitle words; for those three languages test substrings).
9. Data safety says data cannot be deleted while the user can actually request deletion: correct the declaration.

## Measure lengths

```python
for name, text, limit in [("title", TITLE, 30), ("short", SHORT, 80), ("full", FULL, 4000)]:
    print(name, len(text), "/", limit)
```

Count after final edits, on the exact string that will be pasted.
