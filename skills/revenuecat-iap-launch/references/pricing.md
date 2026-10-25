# Pricing and plan order

## Method

1. **Benchmark the local store.** Open the top 4 to 5 competitors on the App Store page for the target country (`apps.apple.com/<cc>/app/id...`), read "In-App Purchases". Note rating count, plan types and prices. Play does not list IAP prices publicly, the App Store list is the easier source.
2. **Match the usage pattern.** Short-lived needs (exam prep, a trip) favor one-time purchases. Ongoing value (sync, content updates) favors subscriptions.
3. **Anchor lifetime against monthly.** Price monthly so that the typical usage period costs about the same as lifetime (e.g. 2 months ≈ lifetime). Lifetime then looks like the obvious deal.
4. **Undercut the market leader's equivalent offer slightly**, and point out what Pro adds beyond it.
5. **Skip weekly** unless competitors already sell it.
6. Prices live only on the stores. The app reads them at runtime, so price changes and promotions need no release. Start at the planned price, try a lower one or a temporary store promotion if conversion is low.

## Plan order

Put **lifetime first** (preselected) when:
- users need the app for a short period, so monthly buyers cancel after one or two months,
- auto-renew complaints and refunds are a risk in the market,
- the leader already sells one-time purchases.

Monthly stays as the cheaper entry option for users who need a few weeks or cannot pay the lifetime price at once.

## Fees

- Apple: 15% with the Small Business Program (opt-in), otherwise 30%. As of the last check.
- Google: subscriptions 15% from the first sale. One-time products 15% on the first USD 1M per year (enrollment in the 15% tier may be required), 30% above. As of the last check.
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
