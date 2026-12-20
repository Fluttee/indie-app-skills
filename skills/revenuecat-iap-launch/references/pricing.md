# Pricing and plan order

## Method

1. **Benchmark the local store.** Open the top 4 to 5 competitors on the App Store page for the target country (`apps.apple.com/<cc>/app/id...`), read "In-App Purchases". Note rating count, plan types and prices. Play does not list IAP prices publicly, the App Store list is the easier source.
2. **Match the usage pattern.** Short-lived needs (exam prep, a trip) favor one-time purchases. Ongoing value (sync, content updates) favors subscriptions.
3. **Anchor lifetime against monthly.** Price monthly so that the typical usage period costs about the same as lifetime (e.g. 2 months ≈ lifetime). Lifetime then looks like the obvious deal.
4. **Undercut the market leader's equivalent offer slightly**, and point out what Pro adds beyond it.
5. **Skip weekly** unless competitors already sell it.
6. Changing a price later (as of 2026-12-09, store rules not rechecked): a one-time product's price changes with no buyer to tell, so start it lower and raise it once it sells. A subscription price rise is announced to existing subscribers, and above some limits they must agree or the subscription ends, so settle subscription prices before there are many subscribers.
7. Prices live only on the stores. The app reads them at runtime, so price changes and promotions need no release. Start at the planned price, try a lower one or a temporary store promotion if conversion is low.
8. **"Set it at the higher price and show a discount" on a one-time product** (checked 2026-12-14):
   - Neither store has an automatic sale price for a non-consumable that RevenueCat shows. App Store intro and promotional offers are for subscriptions only. Offer codes work for non-consumables (iOS 16.3+ per Apple's docs), but the buyer must type a code, so they suit launch posts, not the paywall; forum reports show redemption errors, so test in the sandbox. Play has discount offers on one-time products, but RevenueCat did not support them (its support, 2026-09); its workaround is a second product at the lower price, which on the App Store burns a product ID on the whole account for good
   - A struck-through "was" price that was never charged is a fake reference price. The EU Omnibus rules want the struck price to be the lowest price of the 30 days before the cut. Not legal advice: read it as "show a struck price only after really charging it for 30 days or more"
   - What works: sell the lower price as a **launch price with an end date** ("Launch price", "Price goes up on <day>"), keep the day in Remote Config so it can move or turn off without a release, and raise the price in every store on that day. Do not put the future price as a number in the app or on the site: store prices differ per country, and the later price may change. A real sale later is a temporary price change in the stores
   - When a subscription sits next to it, keep the mark small: a "Launch price" pill like the "Save N%" one on the yearly option, no countdown or banner on every tab. A loud countdown pushes buyers from the renewing plan to the one-time one (owner's decision 2026-12-14, not measured)

## Free trial: when it fits

Decided on two apps (2026-12-20), reasoning only, no measured result yet. A store free trial helps only when all four hold:

1. **The plan is a subscription.** Neither store puts a free trial on a one-time product. If buyers pick lifetime, a trial cannot reach them.
2. **Pro has to be used to be felt.** "No ads" is understood without trying; more devices, longer history or bigger limits show only after use.
3. **The need lasts.** For a short need (exam prep, a 2-week project) a trial covers much of the need, and users cancel before paying. A paid first-period discount fits better there.
4. **Free does not already show what Pro gives.** A rewarded ad that removes ads for a while is already a trial of "no ads".

Also check where buyers drop. A trial still goes through the store payment sheet and needs a payment method, so it does not fix a drop at that sheet.

When it fits:
- Trial on the yearly plan only, monthly without one, so the trial pulls toward yearly.
- Length: at least as long as the Free limit it lifts takes to bite (a Free history of 3 days needs more than a 3-day trial). 7 days is the usual pick for a daily-use utility; 3 days suits impulse apps where the value shows at once.
- Wait for a baseline: some subscribers without a trial, so the trial can be judged on paid subscribers, not trial starts. Stop rule: turn the offer off in the consoles if paid subscribers do not rise in 4 to 8 weeks.
- The paywall must state the terms and show them only to eligible users (`flutter.md`, "Offers on the paywall"). A paywall that reads offers from the store lets the trial turn on and off with no release.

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
