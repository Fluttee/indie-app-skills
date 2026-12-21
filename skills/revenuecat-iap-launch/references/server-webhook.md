# Server-side Pro with the RevenueCat webhook

For apps with accounts where the server decides who is Pro or adds credits from a purchase. Built and tested on 2026-11-30 against a Postgres function plus an Edge Function, with unit tests on the parser and SQL tests on the apply step. Not yet run against live RevenueCat events (the Test Store setup did not send them in that project); recheck the payload fields on the first real events.

## Shape

- RevenueCat webhook (dashboard, Integrations) to one HTTPS function. The dashboard sends a fixed `Authorization` header value: generate a long random secret, store it as a server secret, compare it in constant time. Never in the repo or chat.
- The function parses the event and calls one database function with plain values (event id, user id, kind, action, product, transaction id, expires at, price, currency). Only the service role may call it.
- The app still trusts the SDK's `CustomerInfo` right after a purchase, so Pro shows before the webhook lands. The server value is the source for everything the server does.

## Parse

- Skip `environment != "PRODUCTION"` unless the buyer is on a server list of test accounts (a secret like `REVENUECAT_SANDBOX_USERS`, account ids). Never use one on/off flag for everyone: the Test Store public key (`test_...`) ships inside the app bundle when it sits in a bundled `.env`, release builds included, so anyone can make a Test Store "purchase" and the server grants real Pro or consumables. A list also lets license testers keep testing on the production server after release. (Found in a code review 2026-12-08, fix written and unit tested; not yet exploited or deployed.)
- User: `app_user_id`, then `aliases`, then `original_app_user_id`; take the first that is a real account id (anonymous ids start with `$RCAnonymousID`).
- Product: `new_product_id` (a plan change), else `product_id`. On Play it is `productId:basePlanId`: strip after `:` before matching.
- Kind: by product id, or by `entitlement_ids` containing the Pro entitlement.
- Transaction: `transaction_id`, else `original_transaction_id`, else `event:<id>` (a temporary grant during a store outage has none).

| Event `type` | Action |
|---|---|
| `INITIAL_PURCHASE`, `RENEWAL`, `NON_RENEWING_PURCHASE`, `PRODUCT_CHANGE`, `SUBSCRIPTION_EXTENDED`, `TEMPORARY_ENTITLEMENT_GRANT` | grant |
| `CANCELLATION` with `cancel_reason = CUSTOMER_SUPPORT`, or any `CANCELLATION` of a one-time product | refund |
| other `CANCELLATION` | cancel (auto-renew off; Pro runs to the period end) |
| `UNCANCELLATION` | uncancel |
| `EXPIRATION` | expire |
| `REFUND_REVERSED` | unrefund |
| `TEST`, `BILLING_ISSUE`, `SUBSCRIPTION_PAUSED`, `TRANSFER`, others | ignore |

- A Pro grant without `expiration_at_ms` is skipped: there is no end to store.
- Answer 200 for skipped events, or RevenueCat retries them.

## Apply (idempotent, order-free)

Events repeat and arrive out of order. Each step only moves state forward:
- Store each event id once (unique); a repeat returns "duplicate" and changes nothing.
- One purchase row per store transaction (unique), with its own `expires_at`.
- Pro end (`pro_until` or similar) only grows on grant: `set pro_until = new where pro_until is null or pro_until < new`. An older renewal sent late cannot shorten Pro.
- A refund ends Pro now only if the refunded period is the one running; a refund of an old period leaves a newer one.
- Credits pack: grant adds one ledger row linked to the purchase row; refund adds a negative row for what that purchase gave. A refund that arrives before its purchase is kept, and the later grant then gives nothing.
- Do not floor the refund at the balance (`least(given, balance)`): buy a pack, spend it, get a refund, and the spent credits are kept for free, again and again. Let the balance go below zero instead (decided 2026-12-22): spends that check `balance < cost` block by themselves, and credits earned pay it back. Before dropping a `balance >= 0` check, search every function for `least(x, balance)` (fines, fees): with a negative balance it returns a negative amount, which adds credits or breaks a `>= 0` check on a column that copies it (found in two functions that way). Use `greatest(least(x, balance), 0)`. Also let an admin add credits to a balance below zero.
- No account for the user id: return "no_user" and log it, so it can be fixed by hand.
- Keep the credit amount in server config, not in the product id, so it can change without a new store product.

## Without webhooks: REST sync (free plan)

Webhooks need the paid Pro plan. Verified on 2026-11-30 against a Test Store account, built as one Edge Function plus the same apply function:
- The app calls a server function with the user's access token after a purchase, after Restore, and when the SDK shows a Pro end later than the server's (a renewal, or a purchase whose sync was lost). The server takes the user id from the token only, so nobody can sync another account, and reads the purchases from RevenueCat, so nothing the app sends is trusted.
- The server calls `GET https://api.revenuecat.com/v1/subscribers/{app_user_id}`. A public SDK key works for this GET (tested with a Test Store key, and with a Play `goog_` key on 2026-12-22, which also lists the Test Store purchases); use a v1 secret key (`sk_`) in production, kept as a server secret.
- Response, under `subscriber`:
  - `subscriptions.<product>`: the latest period, with `expires_date`, `refunded_at`, `is_sandbox`, `store_transaction_id`, `price {amount, currency}`. Play keys may be `productId:basePlanId`.
  - `non_subscriptions.<product>`: a list of every consumable bought, with `id` (RevenueCat's), `store_transaction_id`, `is_sandbox`, `price`, `store`.
  - **A refunded consumable disappears from the list**, with no `refunded_at` anywhere (verified 2026-12-21 on Google Play: a license-tester order refunded in Play Console Order management; RevenueCat's customer history showed "issued a refund", the REST answer no longer listed it, and `other_purchases` fell back to the previous purchase). A sync that only looks for `refunded_at` never takes credits back. App Store not checked yet.
  - So infer the refund: a consumable the server holds as active that RevenueCat no longer lists is refunded, and one held as refunded that it lists again (without `refunded_at`) comes back. Guards, each one from a review of the first version (2026-12-22): read the held rows **before** calling RevenueCat, so a purchase stored during the call is never judged by an older answer; skip rows younger than about 10 minutes; skip when the answer has no `first_seen`, no `non_subscriptions` or no `subscriptions`; skip rows stored before `first_seen` (the customer was deleted and made again); skip the webhook's `event:<id>` rows (no store transaction to match); if reading the held rows fails, still apply the grants; look back a fixed window (60 days). This needs the transfer setting "Keep with original App User ID", or a restore on another account looks like a refund.
  - The daily scheduled sync must also visit accounts with a consumable bought within that window, or a refund waits until the user opens the app and taps Restore.
- Map each entry to the same apply call as a webhook event: a Pro period becomes grant to `expires_date`, or refund when `refunded_at` is set. Each consumable becomes a grant. Key on `store_transaction_id`, so syncing again gives nothing twice. Skip `is_sandbox` unless the account is on the sandbox test list (see the webhook rules above).
- Keep a purchase with the account that bought it. RevenueCat moves a purchase to whoever restores it on the same store account, so the sync of a second account lists the first one's transaction. In the apply function, a grant for a transaction owned by another user returns "duplicate"; a refund or an end still applies to the owner. Also set Project settings, General, "Transferring purchases seen on multiple App User IDs" to "Keep with original App User ID" (the default is "Transfer to new App User ID"; checked 2026-11-30).
- Renewals reach the server only when the user opens the app. A daily scheduled sync covers the rest (built and run on 2026-11-30):
  - pg_cron calls a private function that reads the function URL and a shared secret from Vault and posts with pg_net, header like `x-sync-secret`. The function compares it in constant time and refuses when its own copy is shorter than 32 characters, so a missing secret never opens the path.
  - It syncs accounts whose Pro end is between 3 days ago and 1 day ahead, oldest first, one at a time, with a limit and a time budget below the Edge Function wall clock (150 s on the free plan). One account failing is counted, not fatal; the rest of a cut-short run waits for the next day.
  - An account whose Pro lapsed longer ago and renewed later is only fixed when the user opens the app.
- When a webhook is turned on later, both paths work together, but check first that a webhook's `transaction_id` equals the REST `store_transaction_id` for each store. Otherwise a consumable is credited twice. Not verified yet.
- A one-time unlock sold next to a subscription (a non-consumable with its own entitlement, built 2026-12-09, not yet run against real store refunds):
  - Keep it in its own table, not as another plan in the subscription's table: code that checks "has a plan row" would grant the subscription.
  - Each sync sends the full list of that product's transactions in `non_subscriptions`. One the account held that is no longer listed is marked refunded, reversibly: listed again, it comes back. Skip the step when `non_subscriptions` is missing from the answer, so a partial answer refunds nothing.
  - A transaction refunded on one account may be taken by another that lists it later (the store moved it); an active one stays with its owner.
  - A daily sync driven by subscription end dates never visits an account that has only the one-time unlock. Sync from the app whenever the SDK and the server disagree, in both directions (a purchase the server missed, a refund it has not heard of).
  - Checked 2026-12-09: a Test Store non-consumable shows up in `non_subscriptions.<product>` of the REST v1 subscriber right after the purchase, and a sync built this way stored it (a `store` row) within seconds.
  - Verified for a Play consumable on 2026-12-21: RevenueCat drops a refunded one-time purchase from `non_subscriptions` (see above). Not checked for a non-consumable or on the App Store; handle both a drop and `refunded_at`.
  - A screen that unlocks a server-side feature must ask the server before saving, not only the SDK: the SDK can say owned while the server refuses (sync not done, another account owns the purchase).
- The Test Store yearly subscription lasts about 1 hour (expires 1 h after purchase), which is handy for testing ends and renewals.

## Using Pro on the server

- A helper like `is_pro(user)` (security definer, returns only a boolean) lets views show a Pro badge to other users without exposing the wallet or the end date.
- Queue or matching priority: add a separate ordering value (join time minus a configurable head start for Pro) instead of changing the stored join time. Rules that measure how long someone waited must keep using the real join time.

## Tests

- Parser: each event type, Play `:basePlanId`, sandbox skip, missing user or expiry.
- Apply (SQL): duplicate event, renewal out of order, refund of a spent pack (balance below zero), a fine or fee while below zero, refund before purchase, unknown user, and that a normal user cannot call the apply function.
- Sync: a held consumable missing from the answer becomes a refund, one listed again comes back, and each guard above refuses to guess.
