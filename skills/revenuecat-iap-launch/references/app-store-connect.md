# App Store Connect: products, keys, sandbox

Menu names as of Oct 2026.

## Agreements

**Business > Agreements, Tax, and Banking:** sign the Paid Apps Agreement, add bank and tax info. Nothing sells until the status is **Active**.

Enroll in the **App Store Small Business Program** (15% instead of 30%). It is opt-in, Apple does not apply it automatically.

## Non-consumable (lifetime)

**Apps > the app > Monetization > In-App Purchases > +**

| Field | Value |
|---|---|
| Type | **Non-Consumable** |
| Reference Name | internal, e.g. `Pro Lifetime` |
| Product ID | `<bundle_id>.lifetime`. Unique across the whole developer account, not per app; deleted IDs are never freed; a clash with the recipient account blocks an App Transfer for good (`SKILL.md`, "Plan the catalog"). |
| Price | local price tier |
| Localization | display name and short description in the app language |
| Review Information | paywall screenshot + note for the reviewer |

Status becomes **Ready to Submit**. The **first IAP must be submitted with an app version**.

How to submit them together (checked Nov 2026): the version page had no In-App Purchases section, even with the build selected. Instead:

1. On each product page press **Add for Review**. The first one opens a **Draft Submission**, the next ones offer "Draft Submission (n)" or "Create New Submission": pick the draft
2. Do the same on the **subscription group** page, otherwise the draft says "Your auto-renewable subscription must be submitted with its subscription group"
3. On the version page (build selected) press **Add for Review** into the same draft
4. The Draft Submission panel lists every item and enables **Submit for Review** once nothing is missing

Before step 3, check the version number. For a new app, App Store Connect starts the version page at **1.0** ("1.0 Prepare for Submission", seen 2026-12-04). The page lists only builds with the same version string (`CFBundleShortVersionString`). If the builds carry a shared app version such as `1.1.0`, edit the version number on the page to match before selecting the build. The page can be edited until the first submission. The rename itself was not tried here yet.

The API `state` of a product can still read `MISSING_METADATA` while the page shows Prepare for Submission. Trust the page.

Changing the display name or description of an **approved** in-app purchase (seen 2026-12-28): the localization gets a second row, "Prepare for Submission", while the approved text stays live. Press Add for Review on the product, then Submit for Review in the draft: it can go alone, with no new app version. Update the Review Notes in the same visit, they often repeat the old text.

Cancelling a submission (App Review > the submission > Cancel Submission) pulls every item out of it: the products and the group turn **Developer Rejected** and the version too. Pressing Add for Review on the version page alone then sends only the app. To resubmit after a cancel (for example to change a review screenshot), redo steps 1 to 4 for every product, the group and the version, and check the draft lists all of them before Submit for Review. If an app-only submission already went out, cancel it and redo the full draft.

## Subscriptions

1. **Monetization > Subscriptions**: create a Subscription Group (e.g. `Pro`) with a localization.
2. In the group, one Auto-Renewable subscription per period: `<bundle_id>.monthly` (1 month), `<bundle_id>.weekly` (1 week) if sold. Never a bare `monthly`: another app on the account may hold it (Create fails with "already used by another subscription or in-app purchase associated with this provider"), and it blocks a later App Transfer to an account that has it. Each needs price, localization and a review screenshot. The Subscription Duration is a native select that ignores clicks from browser automation: set it through the select's value setter and a `change` event.
3. Plans in one group are mutually exclusive, Apple handles upgrades and downgrades. Monthly and yearly of the same tier go on the **same level**: a switch between them is then a crossgrade. Levels are for tiers (Basic below Pro).
   - A yearly plan: pick the Subscription Duration **1 year** (charged once a year, up front). App Store Connect also offers a plan billed monthly with a 12-month commitment; do not pick it for a paywall that sells one yearly charge (decided 2026-12-04).
   - With price, availability, localization and review screenshot all filled, the status still reads **Prepare for Submission** (seen 2026-12-04). It changes only once the products are added to a version's review.
   - Review screenshot: capture the paywall from an account without the subscription (an account with it shows no Buy). The upload saves at once: the Save button stays disabled afterwards, and the image is still there after a reload. Keep the capture and how it was made in the app repo. Without a Test Store key: an integration test that pumps the real app on an in-memory purchase service at the store's US price gives the same screen (accepted by the upload 2026-12-27, App Review not seen yet). Save it without an alpha channel.
4. Auto-renewable subscriptions need a **Terms of Use (EULA)** link: add the terms URL to the app description, or fill App Information > License Agreement.

## Rejections around purchases

From third-party release notes, collected 2026-12-01, not seen in a rejection here yet:

- **Guideline 3.1.2(c), missing Terms of Use**: Apple wants the EULA link in the **App Store metadata**, not only on the paywall. Add it to the description of **every** localization, with the Privacy Policy link and each plan's title, length, price, trial and auto-renew terms. Apple's standard EULA works as the link: `https://www.apple.com/legal/internet-services/itunes/dev/stdeula/`. The description can be edited while the version waits for review.
- **Guideline 2.1(b), purchases not submitted**: the version went alone, the products stayed Ready to Submit. Cancel and redo the full draft as above. A new build is not needed unless the code changed.
- The description, the terms page and the paywall must name the same plans as App Store Connect. No "no subscription" while selling one, no Lifetime tier that does not exist: a product ID missing from the store is dropped from the offering without an error, so the paywall shows one plan fewer than the text promises.
- `curl` getting 403 on the whole terms site, home page included, is usually bot blocking, not a dead link. Open it in a browser before changing it.
- Reply to App Review after the fix is submitted, not before. If they ask for a recording, show the paywall with every plan's title, length, price and the Terms and Privacy links.

## Prices in other storefronts (checked Nov 2026)

When the base country is a low-price currency, Apple's calculated prices snap to the nearest standard tier abroad. Two plans that differ at home can land on the same tier: a 1:2 weekly/monthly pair in a cheap currency showed $0.99 for both in the US and the same price in 153 of 175 storefronts.

- After setting prices, compare plans per storefront, not only the base country. The pricing page "Download" or the per-plan "Starting Price" list shows every storefront.
- Subscription: Edit Price > "Recalculate prices for all countries or regions" from a US price, then set the home country back by hand on the next step.
- Non-consumable: Price Schedule > Base Country or Region > Edit, choose the US and its price, then set the home country by hand. This replaces the schedule, including Apple's pending exchange-rate changes. Fine before the product is live.
- Check the ratios after: weekly below monthly, lifetime well above monthly (about 2x or more), everywhere.

## Review screenshots in the local currency (checked Nov 2026, Xcode 27, iOS 27 simulator)

The simulator could not sign in to a sandbox account (Anisette provisioning fails, 401), so StoreKit uses the US storefront and the paywall shows dollars. To capture the paywall with the home prices:

1. Write a StoreKit Configuration file (`.storekit`, JSON) with `settings._storefront` (e.g. `VNM`), `settings._locale`, and the products: same product IDs, `displayPrice` in the local currency, subscriptions in one group. Xcode can also make a file synced from App Store Connect (File > New > StoreKit Configuration File), but only in the Xcode UI.
2. Add a shared scheme copied from `Runner` with `<StoreKitConfigurationFileReference identifier = "<path>">` in `LaunchAction`. The path is relative to the folder that holds the `.xcodeproj` (`../Runner/X.storekit` for `ios/Runner/X.storekit`). A wrong path fails silently: the simulator log (`storekitd`) shows `deleteConfiguration` but no `saveConfigurationData`.
3. A Flutter app picks the `Runner` scheme when no flavor is given, so `flutter run` and `flutter build` are not affected by the extra scheme.
4. The file only applies when Xcode launches the app (Run, or AppleScript `run` on the workspace document with the scheme and run destination set). `flutter run` ignores it.
5. To drive the Xcode-launched Flutter app through the VM service, attach the flutter tool first: expression evaluation fails with "No compilation service available" on the raw URL. Read the URL from the simulator log ("Dart VM service is listening on ..."), run `flutter attach -d <udid> --debug-url <url>`, and use the URL it prints.
6. Test purchases under the file are local and the backend cannot validate them: capture only.

## Keys for RevenueCat

- **Users and Access > Integrations > In-App Purchase:** create a key, download the `.p8` (one download only), note Key ID and Issuer ID.
  - The key belongs to the developer account, not to one app. Before making a new one, check the account's other RevenueCat apps: on 2026-12-13 one key showed "Valid credentials" on three apps of the same account. Reuse it rather than piling up keys. After an App Transfer the app needs a key from the new account.
- Optional: **Integrations > App Store Connect API**, Team Key with App Manager role, lets RevenueCat import products and show their ASC status (without it: "Could not check", purchases still work). One key serves every app of the account; reuse one whose `.p8` you still have (`revenuecat.md`, Products). After an App Transfer the app needs a key from the new account.
- **App Store Server Notifications:** App Information > Set Up URL, paste the RevenueCat URL in both Production and Sandbox. On 2026-12-13 the dialog had only the URL field, no version choice (Version 2 is the only one for new setups).
  - RevenueCat shows the URL masked; **Reveal** asks for the RevenueCat account password (seen 2026-12-13). That step is the owner's: the agent cannot type a password. Ask the owner to reveal and paste it, or to reveal it so the agent pastes it in App Store Connect. After the owner enters it once, Reveal works without asking again for a while in that browser, also on the account's other projects (seen 2026-12-13): do every app that needs the URL in that window.

## Sandbox testing

- **Users and Access > Sandbox > Test Accounts:** create an account with an email never used as an Apple ID.
- On the device: Settings > Developer > Sandbox Apple Account.
- Sandbox renewals are accelerated: 1 week renews after about 3 minutes, 1 month after about 5 minutes, as of the last check. Recent iOS versions let you change the renewal rate per sandbox account.

## Until iOS is real

While iOS still uses a RevenueCat `test_` key:
- Prices on the paywall come from the RevenueCat Test Store product, e.g. $99.99. That is not the App Store price.
- A release build with a Test Store key crashes, so do not ship iOS until the `appl_` key and App Store products exist.

## App Privacy

Add **Purchases > Purchase History** (App Functionality, plus Analytics if purchase events go to analytics). If the app shows ads with IDFA, Device ID used for tracking must also be declared.
