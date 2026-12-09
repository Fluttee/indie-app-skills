# Pricing and plan order

## Method

1. **Benchmark the local store.** Open the top 4 to 5 competitors on the App Store page for the target country (`apps.apple.com/<cc>/app/id...`), read "In-App Purchases". Note rating count, plan types and prices. Play does not list IAP prices publicly, the App Store list is the easier source.
2. **Match the usage pattern.** Short-lived needs (exam prep, a trip) favor one-time purchases. Ongoing value (sync, content updates) favors subscriptions.
3. **Anchor lifetime against monthly.** Price monthly so that the typical usage period costs about the same as lifetime (e.g. 2 months ≈ lifetime). Lifetime then looks like the obvious deal.
4. **Undercut the market leader's equivalent offer slightly**, and point out what Pro adds beyond it.
5. **Skip weekly** unless competitors already sell it.
6. Changing a price later (as of 2026-12-09, store rules not rechecked): a one-time product's price changes with no buyer to tell, so start it lower and raise it once it sells. A subscription price rise is announced to existing subscribers, and above some limits they must agree or the subscription ends, so settle subscription prices before there are many subscribers.
7. Prices live only on the stores. The app reads them at runtime, so price changes and promotions need no release. Start at the planned price, try a lower one or a temporary store promotion if conversion is low.

## Plan order

Put **lifetime first** (preselected) when:
- users need the app for a short period, so monthly buyers cancel after one or two months,
- auto-renew complaints and refunds are a risk in the market,
- the leader already sells one-time purchases.

Monthly stays as the cheaper entry option for users who need a few weeks or cannot pay the lifetime price at once.

## Fees

- Apple: 15% with the Small Business Program (opt-in), otherwise 30%. As of the last check.
- Google, rest of the world: subscriptions 15% from the first sale. One-time products 15% on the first USD 1M per year (enrollment in the 15% tier may be required), 30% above. As of the last check.
- Google, US, UK and EEA (from 2026-06-30) and Australia and Japan (from 2026-09-30): a service fee plus a 5% billing fee, split by whether the buyer's install is "new" (first install or update from Play on or after that date) or "existing". Subscriptions about 10% + 5%. One-time products about 20% + 5% (new installs) and 25% + 5% (existing installs), 15% + 5% and 20% + 5% in the Play Games Level Up or Apps Experience programs. Read on 2026-12-09 from [Service fees](https://support.google.com/googleplay/android-developer/answer/112622); the table's column mapping was read from extracted text, so confirm it in a browser before quoting a number. A one-time plan priced at USD 39.99 keeps about 28 to 30 USD there, not 34. Budget the net per region when you price a lifetime or one-time plan
- Displayed prices include local taxes the store withholds. Net per sale is roughly 70 to 75% of the price, check the store reports for exact numbers.

## Worked example template

Fill this per project before recommending prices:

| Competitor (store, country) | Ratings | Plans and prices |
|---|---|---|
| Market leader | | |
| Competitor B | | |
| Competitor C | | |

Then:

| Plan | Price | Why |
|---|---|---|
| Lifetime | slightly below the leader's comparable one-time offer | what Pro adds beyond it, fits the usage period |
| Monthly | about lifetime ÷ typical months of use | cheaper entry for short or uncertain use |
| Weekly | only if competitors sell it | otherwise refund and review risk |

State which plan goes first in the offering and why.
