---
name: metric-change-verdicts
description: How to turn "this period vs the period before" numbers (users, new users, revenue, ad impressions) into an honest word like "Up 57%", "Not clear yet" or "Too small to call" on an analytics dashboard or report, plus the chart and data rules that keep it honest. Use when building a dashboard headline, KPI tiles with change arrows, a weekly report email, or any "what changed" summary over daily app metrics. Also covers alerting on one odd day: when a daily number is far from an app's own usual day.
---

# Honest change verdicts for daily metrics

Decided and built on 2026-12-02 for a dashboard over GA4, AdMob and store data (two small apps, a few hundred users a month), after a design review and a second opinion. Verified by unit tests and by running it on one real data set. The thresholds are decisions, not tuned on many apps: mark them as such if you reuse them.

## Why a raw percent lies

- Small counts swing: 3 to 6 users is "+100%" and means nothing.
- The newest days are not final (GA4 settles in about 2 to 3 days, AdMob and stores lag too), so the latest period looks lower than it is.
- A source connected mid-window makes the earlier period look tiny: "Ads shown up 8.6×" when AdMob only had half the window.
- Ad impressions are bursty: one big day makes the whole period look up.

## The ladder (counts: users, new users, impressions)

Apply in order, first match wins:

1. Before or now is missing, or the earlier window is not fully loaded: say "Not enough history to compare" (never compute a change).
2. `before + now < 100`: "Too small to call".
3. `|change| < 10%`: "About the same".
4. Poisson z test, `z = |now - before| / sqrt(now + before)`; `z < 3`: "Not clear yet".
5. Bursty counts (impressions): split each period into two halves; both halves must move the same way, else "Not clear yet".
6. A drop while the latest day is still open: "Not clear yet" (it may fill in).
7. Otherwise "Up X%" / "Down X%". From 2× use "Up 3.1×"; from 0 say "Up from 0". Mark it strong when the change is at least 25%.

## Money

- Floor: about 1 USD per 7 days of range. Both periods under it: "Too small to call".
- Money needs a backing count that moved the same way (impressions for ad revenue, else users). Revenue up while impressions are down is "Not clear yet": it is usually one high eCPM day.
- Leave out estimates that can include test purchases (for example the GA4 in-app purchase estimate) when a store figure exists, and say so in a footnote.

## Showing the call on a tile

Readers want how much it moved, not the number before (owner feedback, 2026-12-02). So a tile always shows the change ("↑ 42%", "↓ 17%", "↑ 3.1×", "New") and the call only sets its color: full green or red when called, the same color faint for anything not called (under the flat threshold, may be chance, too small), grey only at 0%. The owner rejected grey for "about the same": not sure means faint, not grey. The reason and the number before go in a tooltip. Words like "Not clear yet" in place of the number were rejected. Edge cases: a move that rounds to "0%" gets no color; switch to "×" when the rounded percent reaches 100, so 1.996× is not shown as "↑ 100%".

- On the web, faint can be `color-mix(in srgb, var(--good) 60%, transparent)`. Email clients do not support `color-mix`: use fixed faint hex colours, plus a dark-mode class with its own pair.
- Week-by-week tables get a change column against the week before with the same rules (money backed by impressions when ads are counted, else weekly users, else new users; floor 1 USD a week). The running week gets no change: it is not a full week. A headline over the page speaks for the last full week. (Built 2026-12-02.)

## One odd day (spike or drop alerts)

Decided and built on 2026-12-31 after a second opinion, on five small apps. Compare a day with the app's own usual day, from earlier days only.

Counts (new users, impressions), day `y`:

- History: the 28 days before, at least 7. Zeros count, days not loaded do not.
- Usual day `b = max(median of 14 days, floor)`, floor 5 users or 50 impressions. A median, so one spike does not raise the next days' usual.
- The app's own noise: `s = 1.4826 * MAD(day-to-day differences of ln(y + 0.5)) / sqrt(2)`, `phi = sqrt(max(0.2^2, s^2 - 1 / max(median of 28 days, 5)))`.
- `zP = 2 * (sqrt(y) - sqrt(b))` covers small counts, `zM = ln((y + 0.5) / (b + 0.5)) / phi` covers noisy apps; `z = sign / sqrt(1/zP^2 + 1/zM^2)`.
- Jump: `y >= 1.75 * b`, at least 15 more users (200 impressions), `z >= 2.5`. May use a day that is not final: say "so far".
- Drop: `y <= b / 1.75`, `z <= -2.5`, two days in a row, final days only.
- Both ways: also 1.75 times away from the median of the same weekday in the last 4 weeks (when 2 or more exist), or a quiet weekend is a "drop" every week.

Purchases of a small app are mostly zero days, so a median or SD is useless. Call a new high instead: at least 10 USD and twice the best of the 56 days before, with 14 or more days of history. No alert for a revenue drop, and leave out estimates that can include test purchases.

Rejected: mean + 3 SD and median + 3.5 MAD (earlier spikes and near-zero series break them), plain Poisson (far too many false alerts on noisy apps), a flat "twice the 7-day average" (misses 200 on an app that is usually at 116).

Pitfalls found in review:

- Check the minimum volume for a drop on the raw median, before the floor. Checked after it, an app with 20 impressions a day reads as "dropped from 50" every day (minimum used: 20 users, 200 impressions).
- Say "recent best", not "best ever": only the loaded days were compared.
- When the usual day is the floor, say "usually 5 or fewer", not "usually 5".
- Count "the last 7 days" from the source's own last day, or a late store report hides a sale.

Showing it: one line an app and number ("New users 376 so far, usually 144 · Dec 30"), drops first, 3 lines at most, nothing when there is nothing. Try it on the page for a few weeks before sending emails.

### Sending it by email

Built on 2027-01-01 (tests only, not yet seen on real mail):

- Check once a day at a fixed morning hour, not after every sync: daily numbers arrive late anyway, and nobody wants mail at night (owner decision). Send nothing on a day without a swing.
- One email per episode: days of the same item, number and direction, each at most 7 days after the one before. Store the episode in the same transaction as its email and recipients, and claim each send before it goes out, so a run cut off midway never sends twice.
- Keep without an email what is not news: the first check, a number the last check did not have (new app or source), more than 7 days without a check, a day over 14 days old (a source catching up after an outage).
- Decide "has this number" the same way the swing is computed. Ours skipped every item that mixed a store figure with an estimate, so those never got an email (found in review).
- A check that sees only the newest odd day can split one long episode in two when several late days land at once.

## Headline

- One claim per group (users, money, ads), the strongest in that group, at most two claims.
- Order by group priority, not by z: impressions always have the biggest z and would win every time.
- Always include a strong drop.
- Fallbacks: "No clear change." or "Too early to call." when every item is missing or open.

## Unique users are not a sum of days

- "Active users" for a period must be the distinct count for that window (GA4 7-day and 28-day active users), not the sum of daily users. Read the earlier period's count at the date 7 or 28 days before.
- Adding per-app distinct counts counts one person in two apps twice: say it in a footnote.
- Sum of daily users divided by distinct users gives "days each", a cheap stickiness number.
- Pitfall: when a per-item series already has its 7 and 28 day windows replaced by the distinct counts, dividing that series' windows by the distinct counts always gives 1.0. Build "days each" from the summed daily track, the same way for one item and for the total, and test that a one-item total and its item show the same value (found on production, 2026-12-02).

## Change text next to an arrow

- The arrow carries the direction, so drop the sign: "↑ 14%", "↓ 55%", "↑ $1.69", not "↑ +14%". From 100% up, "↑ 3.6×" reads better than "↑ 260%". Use one helper for every place that shows a change (page tables, tiles, email) so they never drift apart.
- An `aria-hidden` arrow plus an unsigned number tells a screen reader nothing about direction: add a visually hidden "up" or "down" next to the arrow (2026-12-02; not yet checked with a screen reader).

## Data loading

- To compare 28 days with the 28 before, load `2 × 28 + max source lag` days. Keep the sync backfill span separate from this load span so the sync does not start fetching twice as much.
- Keep per-day `final` and `complete` flags through to the UI: marked open days, "not all loaded" for partial days.
- In tables, a number that may still change keeps the normal text colour with a dotted underline and a "May still change" title; the note under the table says "Underlined numbers may still change". Grey read as wrong (owner, 2026-12-02); the underline itself is not yet checked with readers.

## Charts

- Line for "now vs before": solid line now, dashed line for the period before aligned day 1 to day 1, dotted segments and hollow dots for open days.
- Straight segments, not curves: a smoothed curve draws values for times that were never counted. Bars only for a detailed one-period view.
- Hover: a thin vertical line at the day, not a shaded column (that reads as a bar). The readout floats next to the pointer, one fact a line (day, value, the period before with its date). Readers found a fixed readout above the chart odd (checked with the owner 2026-12-02).
- Floating readout pitfalls: give the box `width: max-content; max-width: 100%`, or its width is measured at the previous `left` and the flip-left decision flickers; clamp `left` to `[0, chartWidth - boxWidth]`, or it runs off the left edge on a phone; position it on pointerover too, not only pointermove.
- Keep numbers in normal text color while the last days may change; say which days in the chart legend ("Nov 29 to Dec 1 may still change") with a dotted swatch. Greying the big numbers made them look broken, since the newest day is almost never final.
- Put each caveat (estimates, currency conversion, double counting) under the chart it is about, not in a list under the page. If that chart is hidden (no data source), fall back to the page footer.
- Money of a small app jumps (no sale for days, then one purchase): a line joining the days draws peaks that are not there. Draw this period as stacked daily bars (ads + in-app) and keep the period before as the dashed line over them; the readout lists each layer (owner approved 2026-12-02).
- An axis top label ("$5.00") can contain the same text as a value: tests that check a value is gone must match the value's own markup, not the bare text.

## Long tables

- `position: sticky` on `thead th` sticks to the nearest scroll container. A table wrapped in `overflow-x: auto` (for phones) then never sticks to the page. Drop the wrapper's overflow on wide screens with a media query and keep the sideways scroll on phones only. An inner `max-height` scroll box is worse: it moves with the page and the header leaves the screen with it (checked in Chromium, 2026-12-02).
- Give the sticky cells the card's background and an inset bottom shadow for the rule line, since `border-collapse` borders do not travel with sticky cells.

## Tabs under a strict CSP (no new script)

Metric tabs can be radio inputs plus CSS: `<input type="radio" id="m-users" name="focus" class="sr-only">` as siblings of the tab labels and chart panels, then `#m-users:checked ~ .charts .chart-users { display: block }`. Server-rendered, cacheable (no query per tab), keyboard usable with a `:focus-visible` ring on the label. Keep range (7 or 28 days) as a query value from a fixed set so the page cache keys stay bounded.

Default to 7 days, with 28 one link away: people open the dashboard for a quick look at the recent days and use 28 to close the month (owner decision, 2026-12-02, after starting on 28). Put the default period first in the links and leave the default out of the URL, so old links keep working.

## Not verified yet

- The odd-day rule on new data: its thresholds were set on the same series it was checked on, with no real drop and no real impressions among them. In a simulation a doubled day was caught about 3 times in 4 on an app with 20% daily noise, and only 1 in 3 at 30%.
- The thresholds (100 total, 10%, z 3, 25%, 1 USD per week) on bigger apps.
- Whether readers confuse "Active users 323" (distinct) with the chart's "70 a day" (daily average).
