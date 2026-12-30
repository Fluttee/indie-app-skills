---
name: revenuecat-iap-launch
description: Set up and ship in-app purchases with RevenueCat for a mobile app (Flutter purchases_flutter, React Native react-native-purchases) on Google Play and the App Store. Covers choosing plans and prices, creating one-time products and subscriptions field by field in Play Console and App Store Connect, the Google Cloud service account, RevenueCat products, entitlements, offerings and API keys, wiring keys into the app, the Play `productId:basePlanId` matching bug, Test Store key pitfalls, internal testing, and store data disclosure. Use when a user asks "how do I set up IAP / RevenueCat", "what price should I charge", "subscription does not show on Android", "why does the paywall show $99.99", "can I delete the service account", or "is uploading to internal testing enough to test purchases".
---

# RevenueCat IAP launch

Getting IAP live is mostly dashboard work across three consoles (Play Console or App Store Connect, Google Cloud, RevenueCat) plus a few lines of app config. Most failures come from IDs that do not match exactly, a product created with the wrong type, a key from the wrong environment, or testing from a build the store does not recognise.

This skill audits what the app already expects, plans the catalog and prices, walks the user through each console field by field, wires the keys, and runs a purchase test on the internal track.

The skill is project-agnostic. Examples use the IDs `lifetime` (one-time), `monthly` (subscription) with base plan `monthly-autorenew`, and a premium tier called "Pro". Always replace them with the exact strings from the app's config.

## Activation triggers

- "Set up IAP", "set up RevenueCat", "create products on Play Console / App Store Connect".
- "What price should I set", "monthly or lifetime first", "should I sell a weekly plan".
- "Subscription does not show on Android", "paywall says packages are not available".
- "Why does iOS show $99.99", "where does the price come from".
- "Can I delete the service account / JSON key".
- "Build the AAB and upload to internal testing, is that enough?"
- "Test purchase went through but Pro did not unlock", "refunded but the user is still Pro", "set up real-time developer notifications".
- "Firebase shows revenue but RevenueCat does not", "remove sandbox purchases from Analytics".
- "The server must know who is Pro", "sell a credits / points pack", "set up the RevenueCat webhook".

Not for: App Review rejections about remote config or hidden features (use `app-store-remote-config-review`), server-side receipt validation without RevenueCat, or ad monetization (use `admob-ads-launch`).

## Required inputs

Read the codebase first. Ask only for what it cannot answer:

1. Which platforms launch now. Android first and iOS later is common.
2. What Pro unlocks (remove ads, extra content), which drives plan choice and copy.
3. The target market and currency, for pricing research.
4. Whether merchant accounts / Paid Apps Agreement already exist.

## Artifacts read

```bash
EX=(-g '!build' -g '!.dart_tool' -g '!node_modules' -g '!Pods' -g '!*.g.dart')
rg -n "${EX[@]}" -i "purchases_flutter|react-native-purchases|Purchases\.(configure|setup)|getOfferings|offerings\.current|entitlements|priceString"
rg -n "${EX[@]}" -i "appl_|goog_|test_[A-Za-z0-9]{10,}|revenuecat|entitlement_id|product_id"
```

- The config holding the API keys, entitlement ID and product IDs (`app_config.json`, `.env`, constants). Note every exact ID string the code compares against.
- How the app picks plans: `offerings.current` vs a named offering, and whether it matches `storeProduct.identifier` with `==` (Play subscriptions break this, see step 6).
- What gates the Pro UI (a flag like `canOfferPro`, key present, platform check) and what remote config can override.
- The paywall: price source, terms text, restore button, Terms and Privacy links.
- Package identifier / bundle ID, `versionCode`, signing config.

## Workflow

### 1. Plan the catalog

- Pick plan types from how long users need the app (`references/pricing.md`). Short-lived needs (exam prep, a trip, a one-off project) favor **lifetime + monthly**. Ongoing value (sync, content updates, a service with running costs) favors **monthly + yearly**.
- Skip weekly unless the market already uses it: weekly auto-renew draws 1-star reviews and refund requests in price-sensitive markets.
- Lifetime only is the simplest launch: no renewal, expiry, EULA or base plan handling.
- Use the **same product ID on both stores** when the app config has one ID per plan.
- **App Store product IDs are unique across the whole developer account**, not per app (Play's are per app). Short IDs like `monthly`, `pro_yearly` or `lifetime` collide with any other app on that account, and Apple refuses them at Create ("already used by another subscription or in-app purchase associated with this provider"). Seen 2026-12-04 on a company account with many apps.
- **A clash also blocks an App Transfer for good.** Apple's App transfer criteria: "In-App Purchase product IDs on the app can't be the same as product IDs on any apps in the recipient's account." IDs cannot be renamed and a deleted ID is never freed, so the only ways out are keeping the app on its account or a new app that users install again. This matters most for an app on a borrowed (company or client) account that should move to the owner later (`apple-app-transfer`).
- **Rule: every App Store product ID starts with the bundle id**, e.g. `<bundle_id>.pro_monthly`. Play can keep short IDs (per app). The app and the server map both stores' IDs to one plan. Before fixing the catalog, list the IDs already on the Apple account and on any account the app may move to. When one app teaches a rule like this, tell the owner at once about every other app on the same account, not only in that app's TODO.
- No free trials or intro offers unless the paywall can show the offer price and period. Apple rejects paywalls that hide trial terms.
- Pricing method, plan order and when a free trial fits: `references/pricing.md`.

### 2. Store setup

Product IDs and base plan IDs can never be reused after deletion. Give the user exact values to type. App Store IDs start with the bundle id (see "Plan the catalog"): check them against every app on the account before Create.

- Google Play: `references/google-play.md` (one-time product, purchase option, subscription and base plan, license testing, internal testing).
- App Store Connect: `references/app-store-connect.md` (agreements, non-consumable, subscription group, prices per storefront, review screenshots in the local currency, `.p8` key, sandbox, EULA, rejections 2.1(b) and 3.1.2(c)).
- Write store names, descriptions and benefits from the paywall copy so the store and the app say the same thing.

### 3. Google Cloud service account (Android)

Follow `references/google-play.md#service-account`. Key points to state to the user:
- Reuse the Firebase GCP project.
- The JSON key is a secret: never in the repo or chat. Check `.gitignore` if the user drops it into the repo folder.
- Deleting the local JSON after upload is fine. Deleting the service account or its key in Google Cloud breaks purchase validation.
- Credentials can take up to 36 hours to validate.

### 4. RevenueCat setup

Follow `references/revenuecat.md`. The traps:
- Play one-time product type must be **Non-consumable**, or RevenueCat consumes it and the user can be charged twice.
- Play subscription identifier is `subscriptionId:basePlanId`.
- Entitlement identifier must equal the app config string character for character.
- The offering must be **current/default**, and the first package is usually the preselected one on the paywall. Put lifetime first when it is the main offer.
- Reuse objects that already exist from the Test Store setup; do not create duplicates.
- Adding a package to the current offering reaches every installed build at once, including one in App Review. Before adding a new plan, check that the shipped code maps packages by known product IDs and skips the rest; a paywall that lists every package would show a plan the old build cannot unlock.
- Dashboard, new project (checked 2026-12-03): the project comes with a Test Store app and its `test_` SDK key (API keys page, masked until Show key). The get-started wizard suggests products `monthly`, `yearly`, `lifetime` and an entitlement named after the app: when the app expects other IDs, take "Go to dashboard" and create them by hand.
- Test Store product price and duration cannot be edited after saving: a wrong one means a new product ID. The display name must be unique in the app too: a clash only shows a short toast and saves nothing (checked 2026-12-30). The price field follows the browser locale (`2,99` with a comma locale), so read the input's value before Create Product.
- A Test Store subscription runs on a short clock: a yearly bought at 10:25 UTC showed "Active · renews in 1 hour" in the customer profile (checked 2026-12-03), so the app shows today as the renewal date. Not a bug. Test purchases are hidden until "Show sandbox data" on the customer page.
- A Test Store purchase reaches the REST v1 subscriber (`GET /v1/subscribers/{id}`), so a server sync can be tested end to end before any store exists: with the sync's sandbox filter off, it wrote the store row within seconds (checked 2026-12-03). Not checked: whether the purchase is flagged `is_sandbox`, so test with the filter off and turn it back on before selling. Better: let sandbox count only for a list of test account ids, since the Test Store key in the app lets anyone make such a purchase (`references/server-webhook.md`). A promotional grant has no store transaction, so it does not test a sync keyed on transactions.
- New project defaults (checked 2026-12-03): Project settings, General, "Handling multiple app user IDs" was "Transfer to new App User ID"; an app that ties one purchase to one account wants "Keep with original App User ID" (the sandbox override toggle under it stays off). The secret key for a server sync: API keys, New secret API key, API version **V1** for the `/v1/subscribers` endpoint.
- In the offering editor, New Package adds the package at the top. The first offering created was marked current (a check icon in the list); confirm it, and do not rely on package order if the app orders plans itself.
- A Test Store purchase on the iOS simulator opens a native "Test Store Purchase" alert (product ID, title, price; Test valid purchase, Test failed purchase, Cancel). A Flutter driver that only sees the widget tree cannot tap it: tap it with a simulator HID tool (for example `axe tap -x <x> -y <y> --udid <udid>`, points not pixels). After a valid purchase the entitlement was active at once for a non-consumable (checked 2026-12-09). On Android the same dialog is a native one that `adb shell uiautomator dump` lists ("Test valid purchase", "Test failed purchase", "Cancel"), so `adb shell input tap` on its bounds buys; a lifetime package turned Pro on at once (checked 2026-12-25, Pixel, Android 17). Run the buy flow on a Free account and read every screen that shows the plan: it found a "plan ended" banner still showing and an out-of-date feature note that the unit tests had missed.
- A second paid plan next to an existing one (for example a one-time plan beside a subscription): list every place the app checks the first plan's entitlement (feature locks, limit retries, upgrade offers, banners) and decide each one for the new plan. Derive limits from one provider (plan to device limit, plan to locks) instead of `isPro` checks spread around. On the plan page show the plan in force first, then only the plans that still add something to it, then what is included and the usage against its limits (found 2026-12-09: a one-time plan meant to include the subscription's perks still had the free history lock and was still offered the subscription).
- A pack of credits or points bought again and again is **Consumable**, with no entitlement. The server adds the credits from the webhook or a REST sync, never the app.
- An app with no server and no account (an offline game) hands out consumables itself from `CustomerInfo.nonSubscriptionTransactions`: once per transaction, and only for a Buy started on this install. Follow `references/consumables-without-server.md`.

### 4b. Server-side Pro (apps with accounts)

When Pro changes rules on the server (matching, quotas, what other users see), the server must decide who is Pro, not the app. Follow `references/server-webhook.md`: the webhook, event mapping, idempotency, refunds of consumables, the sandbox filter, and what the app trusts before the webhook lands.

Webhooks need RevenueCat's paid Pro plan (docs and dashboard, checked 2026-11-30). On the free plan, use the REST sync in the same reference ("Without webhooks"): the app asks the server to read its purchases from `GET /v1/subscribers/{id}` and apply them. Ask the owner which one before building.

### 4c. Tightening the free plan

When users say Free is enough (done in one sync app, 2026-12-16; the effect on sales is not measured yet):

- Pick the number from real use, not a round guess: read counts per account per day first. A limit above the heaviest user's best day changes nothing (a proposed 100 a day sat above a maximum of 87), and one every light user meets costs activation.
- Count what opens the paywall before or with the change: one event with a `source` (card, locked item, each limit, settings). Without it, nobody knows which limit sells.
- Find every plan that shares the row being lowered. A one-time plan that fell through to the free row would lose what it paid for: give it the number by name, and make the script that lowers the limit stop when that part is missing.
- Order: ship the app that handles the limit, then lower it on the server. Older builds treat the refusal as a retryable error. Change the default and only rows still at the old default, so numbers set by hand stay.
- A refused daily item must not wait in the upload queue: the queue would spend the next day's allowance before anything new. Keep it on the device, marked as not sent, with a Send by hand, and stop the rest of that flush before it uploads files for nothing.
- Let a send by hand retry after the limit. A "same as the last copy" check otherwise answers "limit reached" to someone who just bought.
- A lock on local items has to hold on every way in: list, multi-select and Select All, a separate picker window, the keyboard, a detail pane, and every list the app writes for outside itself (its own keyboard, widgets, a quick tile, shortcuts). Filter those where the app writes them, write them again when the plan changes, and lock nothing while the plan is not known yet. In Flutter, `IgnorePointer` blocks taps only, not focus: add `ExcludeFocus`, or Return still acts on the row.
- Lock, never delete, and keep Delete working on locked items.
- Make every plan number remote in the same build, or the next change waits for a store release again: what the server enforces in its limits row, what the app enforces or says (a history lock, "Up to N devices") in Remote Config, with the build's value as default and a range that rejects typos. Texts take the number as a placeholder with plurals. Firebase Remote Config has no Windows or Linux support in Flutter: those keep the build's value.

### 4d. Own paywall or RevenueCat Paywalls

Asked as "can the paywall's benefit list be changed without a release?" (checked 2026-12-20, docs and community answers, not built yet):

- Adding a benefit almost always means a new gated feature, which needs code and a release anyway. A remote benefit list only saves a release for rewording or reordering, so it is rarely worth building by hand.
- If the paywall must change remotely, prefer RevenueCat Paywalls over a home-made remote list: the whole page (copy, benefit order, images, plans, preselected plan) is edited in the dashboard, and Experiments can A/B test price and plan mix.
- Flutter `purchases_ui_flutter` (Paywalls, Customer Center) does not run on macOS or web; the core `purchases_flutter` does. An app with a macOS build keeps its own paywall there, so there are two paywalls to keep in step.
- Paywall copy is typed by hand, so it does not follow a remote switch that moves an item between Free and Pro. Listing a benefit the plan does not unlock is a store rejection risk.
- The app's own funnel events (paywall `source`, checkout started, cancelled, failed with error code) must be wired again through the Paywalls callbacks; RevenueCat's paywall stats live apart from the app's analytics.
- The UI package version must match the core SDK version, and paywall widget tests have to be rewritten.
- Experiments needs RevenueCat's Pro plan, free below a monthly tracked revenue threshold that sources give differently ($1,000 or $2,500, not verified): check the plans page first.
- Move when there are real buyers and a price or plan test to run. With a handful of checkouts a month, no A/B test reaches a result.

### 5. Wire the keys

- Public SDK keys (`goog_`, `appl_`) are safe in the binary and the repo.
- Remote config must not turn IAP, buying or Restore on or off (decided 2026-11-30 after a review of two apps). Turned off remotely, an "integration" switch makes paying users lose Pro when the app falls back to a no-op service that says not Pro, and a "buying" switch hides the Pro entry and with it the paywall's Restore. Keep those switches in the build config. Remote config may hide one extra, such as a consumable pack. To stop selling, pull the product in the store console or on RevenueCat.
- Restore goes on the paywall, where a user who reinstalled lands before buying again. A separate Restore row in Settings or on the "you have Pro" screen is redundant when the Pro entry in Settings always leads to the paywall. Keep the Pro entry visible wherever a store exists.
- Reinstall with anonymous users (no `logIn`), per RevenueCat's restoring-purchases doc (read 2026-12-11): a reinstall gets a new App User ID with no purchases. The purchase is never lost, but Pro comes back only after Restore, or `syncPurchases()` if the owner wants it silent. Keep the project's Restore behavior on "Transfer to new App User ID" (the default). Not verified: whether Android Auto Backup also brings back the SDK's anonymous ID. If the app caches Pro in its own backed-up prefs (an expiry key), that cache comes back first and turns ads off at launch. If the ID did not come back, the first CustomerInfo says not Pro, the cache is cleared and ads come back until the user taps Restore. For keeping game progress and consumable balances, see `mobile-game-cloud-save`.

### 6. Code fixes the rollout usually needs

See `references/flutter.md` for code. Check each and propose before editing:
- **Play subscription ID matching.** `storeProduct.identifier` is `monthly:monthly-autorenew` on Play, so `== 'monthly'` drops the plan silently. Strip the `:basePlanId` before matching, keep purchasing with the original `Package`.
- **Paywall terms** must cover every plan type shown: auto-renew terms for subscriptions, "one-time, does not renew" for lifetime, price comes from the store.
- **Entitlement cache without expiry** keeps a lapsed subscriber Pro while offline. Low risk once subscriptions are sold: store the expiry with the flag (`references/flutter.md`, "Entitlement cache").
- **Log in before selling.** With accounts, call `Purchases.logIn(userId)` and block purchases until it succeeds, or the purchase lands on an anonymous id the server never sees (`references/flutter.md`, "Accounts").
- **Server plan with store Pro.** When the server holds the plan, Pro in the app is the store's entitlement or the server plan with its grace. Serialize `logIn` and `logOut`, and wait for both sources before saying Pro ended (`references/flutter.md`, "Accounts" and "Server plan and store Pro together").
- **Intro offers on iOS** show for everyone: check eligibility before showing the offer price (`references/flutter.md`, "Offers on the paywall").
- **Purchase error copy and placement.** A declined payment on Play maps to "not allowed to purchase", which blames the device. Show one error surface, and clear it when the user picks another plan (`references/flutter.md`, "Purchase errors on the paywall").
- **Show that a purchase is running, then that it worked.** After the store's own sheet closes, the receipt check still takes time: about 9 s in a TestFlight sandbox purchase (2026-12-27), and a sheet that only disables its button looks broken. Put a spinner and "Processing..." on the Buy button, a spinner on the Restore row, and end on a short thank-you state with a Done button instead of closing silently. If the user closed the sheet first, say it in a SnackBar. Three of six apps checked that day had only a disabled button. Two traps found while fixing them: a SnackBar shown while a dialog is open sits dimmed behind it, so say errors inside the dialog; and `mounted` stays true while a dialog animates out, so check `ModalRoute.of(context)?.isActive` before a `pop`, or a late answer closes the screen under it. A busy flag kept in widget state is lost when the user closes and reopens the sheet, so a second Buy can start and a consumable can be paid twice. Guard it in the purchase service, around buy, restore and consumables together: while one runs, a second call waits for it, starts nothing and answers cancelled, so only the first caller reports (unit tested 2026-12-27, not seen on a device).
- **Remove Ads must not make rewards free** (found in a game, 2026-12-11). A common shortcut, `showRewarded()` returning "earned" at once while ads are removed, turns every rewarded-ad reward (boosters, extra lives, unlocks) into an unlimited free item for buyers. Make "removed" turn off banners, native ads and interstitials only. Keep the ads SDK starting (consent included) after the purchase, keep rewarded ads loading, and give the reward only when the ad was watched. If buyers should get something in place of those rewards, give a bounded perk instead, such as boosters refilled over time up to a cap. Count the refill only while the entitlement is active, and drop its timer on a refund so buying again does not pay back the gap. Sell only the one-time (lifetime) package as "Remove Ads", never fall back to a renewing plan from the offering.

### 7. Internal testing

Building the AAB and uploading it is not enough. Checklist in `references/google-play.md#internal-testing`:
- Bump `versionCode` above anything already uploaded.
- Add the tester to the internal track (opt-in link) **and** to account-level License testing.
- RevenueCat Project settings > Sandbox testing access allows the tester (**Anybody** while testing), or test purchases grant no entitlement.
- Connect Google developer notifications before testing refunds, or RevenueCat never sees the refund. That includes Pub/Sub Publisher on the topic for Google Play's notification account, and a test notification that shows up as "Last received" in RevenueCat.
- Install from the Play link, not `flutter run` or a sideloaded APK.
- Test: correct local price, buy lifetime, buy monthly and watch the 5-minute renewal, cancel, declined card, reinstall and restore, refund from Order management revokes Pro, transaction shows in RevenueCat Customers with sandbox data on.
- Write the results, the setup order that worked and any issue found into the project's docs, and tick the project's release checklist.

### 8. Store data disclosure

- Play Data safety: Financial info > Purchase history.
- App Store App Privacy: Purchases > Purchase History.

## Diagnosing "wrong price" or "no packages"

- The app should never hardcode prices. It shows `storeProduct.priceString`, which comes from whatever store the API key points to.
- A `test_` key reads the **RevenueCat Test Store**, so the price is whatever is set on the Test Store product in RevenueCat (for example $99.99), not the App Store price. Fix it in RevenueCat > Product catalog > Products > Test Store product, or switch to the `appl_` key once App Store products exist.
- "Packages not available" order of checks: credentials valid, product Active on the store, offering is current and the package has the store's product attached, app installed from the store by a tester account, Play subscription ID matching (step 6).

## Diagnosing "item not found" on Play purchase

Symptom: the paywall shows the local Play price, but tapping Buy opens a Play sheet "The item you were trying to buy could not be found" and the log shows `ProxyBillingActivity ... responseCode: 4` (`ITEM_UNAVAILABLE`, RevenueCat `ProductNotAvailableForPurchaseError`). The product query works, so app code, RevenueCat and the service account are not the cause.

Check first: **the buying account is selected in account-level Settings > License testing** (the list or email is ticked and saved). Being on the internal testing list is not enough, and this is the step most often missed. Adding it can take a few minutes to apply.

Then: the purchase option or base plan is Active and available in the account's country, the app was installed from the Play link by that account, and on devices with several Google accounts, test with only the tester account signed in. If all pass, contact Google Play Developer Support with the package, product IDs and response code.

## Diagnosing "Firebase shows revenue, RevenueCat shows none"

Checked 2026-11-29 (firebase_analytics 12.x, purchases_flutter 10.x, iOS).

- Firebase "Total revenue" = purchase revenue + ad revenue. Ad revenue (AdMob `ad_impression`) never appears in RevenueCat.
- Firebase auto-logs `in_app_purchase` and `app_store_subscription_renew` from StoreKit on the device and does **not** drop sandbox transactions. TestFlight and debug test devices, and the App Review device (a US storefront purchase right after first open), all show as purchase revenue. Sandbox subscriptions renew on a compressed schedule, so one test subscription keeps adding renewals.
- RevenueCat hides sandbox by default. Toggle "Sandbox data" on the Overview to compare. If revenue only shows with it on, there are no real sales yet.
- No switch stops Firebase from auto-logging IAP on iOS (firebase-ios-sdk issue #2435, closed). RevenueCat's Firebase/GA4 integration on top of it double counts.
- Cleaning past sandbox revenue: a GA4 Data deletion request only lists **registered** text parameters, so it cannot delete `value` or `price`. What works is GA4 → Explore → User explorer, add Purchase revenue as a metric, find the users with revenue, and delete each user. Google removes them from the user report within 24 hours and from servers within 63 days. Google's docs (UA User Explorer page, User Deletion API) say previously aggregated reports are not affected, so the revenue card most likely keeps the old number for that date range. Not confirmed on a GA4 property yet.
- Daily renewals of a weekly plan point to TestFlight (Apple's TestFlight renewal rate), not a Sandbox Apple Account. Those subscriptions do not show under Sandbox Account and cannot be cancelled from Settings. Apple says they stop after about 6 renewals, though some keep renewing longer.
- To block it at the source on iOS: `package_info_plus` reports `installerStore == "com.apple.testflight"` when the receipt is a sandbox receipt (TestFlight, Xcode runs), so the app can call `setAnalyticsCollectionEnabled(false)` there. Not verified: whether App Review devices report the same value.
- Deleting sandbox customers in RevenueCat changes nothing: it does not touch Firebase, does not cancel the Apple subscription, and sandbox is already excluded when the toggle is off.
- Going forward: read IAP revenue in RevenueCat (sandbox off), ad revenue in Firebase or AdMob.

## Tracing a real buyer to what they did in the app

Checked 2026-12-21 (purchases_flutter 10.13, firebase_analytics 12.x, iOS, an app without accounts). The attribute rules below: 2026-12-28, purchases_flutter 12.x, unit tests on the method channel, not seen in a live dashboard yet.

Rule: every app with purchases sends the Firebase app instance id, and every app with login also sends the account's email. Otherwise a buyer cannot be found from the RevenueCat customer page.

- An app with no `logIn` and no attributes shows a buyer in RevenueCat as `$RCAnonymousID:...` with every attribute empty. That is expected: neither Apple nor RevenueCat ever gives the buyer's name or email, and IDFA is empty once ATT is denied. The customer page still shows country, product, local price and the time of first open and purchase.
- Find the buyer in GA4 without code: Explore → User explorer, add a filter Transactions > 0, open the user whose Purchase revenue matches the RevenueCat price, sort the timeline Ascending. Clicking an event shows its parameters (for example the paywall `source`). Sandbox buyers show up here too, so match on time, country and amount.
- For later buyers, link the two once per launch: after `Purchases.configure`, read `FirebaseAnalytics.instance.appInstanceId` and pass it to `Purchases.setFirebaseAppInstanceId(id)`. Fire and forget, inside try/catch, skip a null or empty ID, so analytics never blocks startup or buying. It is a subscriber attribute, so calling it every launch is fine, and buyers from older builds get linked when they open the new one. Put `appInstanceId()` on the app's analytics interface (no-op returns null) instead of reaching for the Firebase singleton in the IAP layer.
- `appInstanceId` is null while analytics consent is denied, so read it after the saved usage data choice has been applied, not right after `configure`. A user who shares no usage data gets no link. `setFirebaseAppInstanceId` also needs `configure` to have finished, but must not wait for `getCustomerInfo`, which fails offline.
- With accounts: `Purchases.setEmail(email)` after `logIn` of that account, so the email never lands on the previous customer. See `references/flutter.md`, "Accounts".
- An empty value erases a RevenueCat attribute: skip null and empty.
- Deleting the account in the app does not delete the RevenueCat customer. If that is the choice, the privacy page and the account deletion page must say that RevenueCat keeps the email and the purchases. The privacy page also names the email and the analytics id among what RevenueCat gets.
- Do not also turn on RevenueCat's Firebase or GA4 integration only to trace buyers: Firebase already auto-logs iOS IAP, so purchase revenue gets counted twice (see the section above). The attribute alone is enough to look the user up.

## Evidence rules

- Quote the exact ID strings from the app config next to every value the user must type.
- Cite file:line for the matching code, the price source and the Pro gate.
- Console menu names change often. Say which ones come from docs rather than a screen the user confirmed, and tell them to look for the nearest label.
- Mark fees, sandbox renewal timings and policy statements "as of the last check" and link the official page.

## Failure handling

- Play will not let the user create products: no AAB with the BILLING permission uploaded yet. Upload any build to internal testing first.
- `iam.disableServiceAccountKeyCreation`: an Organization policy blocks keys. An org admin has to lift it.
- Pub/Sub permission errors when connecting Google developer notifications: Pub/Sub Editor to Pub/Sub Admin.
- Play "Test notification couldn't be sent": grant Pub/Sub Publisher on the topic to `google-play-developer-notifications@system.gserviceaccount.com`.
- Refund done but Pro stays: notifications were not connected at refund time. Connect them, then use Refund on that transaction in RevenueCat Customers.
- Consumable refunded, RevenueCat shows the refund, but the server keeps the credits (REST sync, no webhook): RevenueCat drops a refunded consumable from `non_subscriptions` instead of setting `refunded_at` (Play, 2026-12-21). Infer it from the missing row: `references/server-webhook.md`.
- Credentials stay invalid after 36 hours: recheck the three required Play permissions on the app, then use RevenueCat's Check credentials.
- Release build crashes on iOS: a `test_` Test Store key in a release build. Do not ship that platform until it has an `appl_` key.
- A QC build before any store product exists (Flutter, Android): `flutter build apk --profile`. Flutter's profile build type is debuggable (`android:debuggable` true in the APK manifest), and the SDK ran on the `test_` key with only its "development only" warning, no crash (checked 2026-12-25, Flutter 3.50.4, Pixel, Android 17). The APK is signed with the debug key, so it cannot replace a release install.
- The same on iOS crashes: a Flutter iOS profile build compiles the native SDK as Release, and `checkForSimulatedStoreAPIKeyInRelease` stops the app seconds after launch ("Test Store API key used in Release build"; checked 2026-12-30, purchases_flutter 12.6.0, iPad, iOS 17). For an internal build only, pass the SDK's documented flag through Flutter: `FLUTTER_XCODE_SWIFT_ACTIVE_COMPILATION_CONDITIONS='$(inherited) BYPASS_SIMULATED_STORE_RELEASE_CHECK' flutter build ios --profile` (checked: the guard's text is gone from the binary and the app keeps running). Never on a store build. The plugin passes no `dangerousSettings`, so `forceAllowTestStoreInReleaseBuilds` cannot be set from Dart. Look at the app about 20 seconds after launch: a first screenshot can still show it open.

## Approval points

Ask before:
- Editing code or config.
- Committing, pushing, bumping the version or uploading builds.
- Deleting anything in Google Cloud, Play Console, App Store Connect or RevenueCat.

## Output

1. What the app expects: IDs, entitlement, offering rule, Pro gate, with file:line.
2. The plan and price table with the reasoning.
3. Per-console field tables the user can copy.
4. The diff for any approved code change, tests and analyzer results.
5. The test checklist and the data disclosure items still open.

## Acceptance checks

- [ ] Every product ID, base plan ID and entitlement ID matches the app config exactly.
- [ ] Play lifetime product is Non-consumable in RevenueCat.
- [ ] Offering is current, packages in the intended order, each with the store product attached.
- [ ] Play subscriptions match by product ID after stripping `:basePlanId`.
- [ ] No `test_` key on a platform that is being released.
- [ ] No service account JSON in the repo, `.gitignore` covers wherever it was dropped.
- [ ] Paywall shows store prices, renewal and one-time terms, Restore, Terms and Privacy.
- [ ] Google developer notifications connected and a Play test notification received in RevenueCat.
- [ ] App Store Server Notifications: the RevenueCat URL is in App Store Connect > App Information, both Production and Sandbox.
- [ ] Final sweep before calling IAP done, on every RevenueCat app of the project (iOS and Android): credentials show "Valid", and the notifications line shows "Last received" or "Connected to Google", not "No notifications received" on a store that already sells. Open App Store Connect too: RevenueCat cannot tell a missing URL from a quiet app. On 2026-12-13 one app with live subscriptions had no App Store URL for weeks: the step was in its plan, got blocked on the Reveal password, and was never handed to the owner.
- [ ] A step the agent cannot finish (a password, a file only the owner has) goes into the project's task list as the owner's step at once, with the exact menu path. Never leave it only in chat.
- [ ] RevenueCat Sandbox testing access lets the tester buy (revisit before iOS ships).
- [ ] A real purchase, restore and refund were tested from the store-installed build.
- [ ] Data safety / App Privacy declare Purchase history.
