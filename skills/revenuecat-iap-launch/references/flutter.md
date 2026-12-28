# Flutter: purchases_flutter

Checked against `purchases_flutter` 10.13.2 (10.x line), and the sections marked 12.x against 12.x (2026-11-30). Re-check the package source of the version in use before relying on the notes below.

## Upgrading to 12.x

From the 12.x CHANGELOG and package source (2026-11-30):
- iOS and macOS need Swift Package Manager: CocoaPods support is dropped. Flutter 3.44 and later enable SPM unless the app turns it off; 3.41 to 3.43 must enable it. Stay on 11.x until the app can use SPM. Not built on iOS yet.
- Android `minSdkVersion 24` in the plugin's Gradle file. An app with a lower `minSdk` fails to build.

## How the app should read plans

- `Purchases.getOfferings()` then `offerings.current`. Keep only packages whose product ID is in the app config.
- Price: `package.storeProduct.priceString`. Never hardcode prices. The value comes from the store behind the API key (Play, App Store, or the RevenueCat Test Store for `test_` keys).
- Yearly "per month" line: use `storeProduct.pricePerMonthString` (purchases_flutter 12.0.0, null for non-subscriptions), formatted by the store like `priceString`. Dividing `price` by 12 and formatting with intl gives a different style from the store prices (for example `3,33 $` next to `$39.99`). Checked 2026-12-01 in unit tests; the device value was not seen yet because the test account was already Pro.
- Pro check: `customerInfo.entitlements.active.containsKey(entitlementId)`.
- Purchase with the original `Package`, not a rebuilt product.

## Play subscription ID matching

On Google Play, `storeProduct.identifier` for a subscription is `productId:basePlanId`. Comparing it with `==` to the config's `monthly` drops the plan silently. iOS and Play one-time products have no `:` and are unaffected.

```dart
/// Google Play subscriptions come back as `productId:basePlanId`. The config
/// only knows the product ID, so drop the base plan before matching.
@visibleForTesting
static String storeProductId(String identifier) =>
    identifier.split(':').first;
```

Matching is fine, but do not key the packages by the product ID alone: one Play subscription can hold several base plans (`pro:monthly`, `pro:yearly`), and both become `pro`, so the second package replaces the first and its button buys the wrong plan. When an app may sell more than one base plan of a subscription, key the map by `package.identifier` (unique in an offering: `$rc_monthly`, `$rc_annual`) and show the plan's period from `package.packageType`. The sample below keys by product ID, which only holds with one base plan per subscription. (From the Play base plan model and the RevenueCat identifier format; checked in code review 2026-11-30, not on a live store with two base plans.)

```dart
for (final package in offering.availablePackages) {
  final product = package.storeProduct;
  final productId = storeProductId(product.identifier);
  if (!_isSupportedProduct(productId)) {
    continue;
  }
  _packagesByProductId[productId] = package; // purchase() still sends this Package
  products.add(
    IapProduct(
      id: productId,
      title: _titleFor(productId),
      price: product.priceString,
      periodLabel: _periodLabelFor(productId),
      isSubscription: productId != _config.lifetimeProductId,
    ),
  );
}
```

Effects: paywall keys and analytics `product_id` are the same on Android and iOS. Limit: two base plans on one subscription product collapse to one ID, so use one base plan per product.

Testing: `Purchases.getOfferings()` is static and cannot be faked in unit tests. Unit-test `storeProductId` (`monthly:monthly-autorenew` to `monthly`, `lifetime` unchanged) and verify the paywall on a device installed from the internal track.

## Paywall terms

Build the terms from the plan types on screen. Translate the copy to the app language:

```dart
const subscriptionTerms =
    'Subscriptions renew automatically each period shown and can be '
    'managed or cancelled in your App Store or Google Play account settings.';

Text(
  [
    if (hasSubscription) subscriptionTerms,
    if (hasOneTimePurchase)
      'Lifetime is a one-time purchase and does not renew.',
    'Prices are provided by the app store.',
  ].join(' '),
)
```

Extracting `subscriptionTerms` avoids the `no_adjacent_strings_in_list` lint. The paywall also needs Restore, Terms and Privacy links.

## Config gating

A pattern that keeps Pro hidden safely:

```
canInitialize = integrationEnabled && supportedPlatform && apiKey.isNotEmpty
canOfferPro   = canInitialize && purchaseEnabled
```

- Pick the key per platform (`ios_api_key` / `android_api_key`). Both platforms usually share `integration_enabled`, so enabling it for Android also starts RevenueCat on iOS with whatever key iOS has.
- Use `canOfferPro` for every Pro entry point (router guards, settings row, shortcut button) and to tell the ads layer whether Pro can remove ads.
- Copy that mentions Pro (e.g. "watch an ad or open Pro") must check the same flag, or users without Pro see a dead suggestion.
- Remote config: combine as `local && remote` for `integration_enabled` so it can only turn IAP off. Keep `purchase_enabled` as an emergency switch. Do not let remote config disable Restore (required for non-consumables).
- Tests that assert config values should read them from the JSON, not hard-code them, or flipping a flag breaks the suite.

## Purchase errors on the paywall

- **Map error codes to the real cause.** On Play, a declined payment (for example the "always declines" test card) returns `BILLING_UNAVAILABLE`, which the SDK reports as `PurchasesErrorCode.purchaseNotAllowedError`. A message like "this device or account cannot make purchases" sends the user the wrong way. Phrase it so it also covers a payment problem, for example "The store could not complete the payment. Check your payment method in Google Play and try again."
- **Log the error code in analytics.** A `purchase_failed` event with only "failed" cannot be explained later: a real user who retried a lifetime purchase and failed twice left no clue (seen 2026-12). Add the `PurchasesErrorCode` name (`code.name`, short enough for GA4's 100-character values) as a parameter such as `error_code`, and register it as an event-scoped custom dimension. GA4 lets you register a parameter that has not been sent yet by typing its name in the Event parameter field (checked 2026-12-18). Custom dimensions only count from the day they are registered.
- `purchaseCancelledError`: no error message, the user closed the sheet on purpose.
- `paymentPendingError`: say the purchase is pending and Pro will unlock when the store confirms it.
- **One error surface.** If the service writes the error into paywall state and the page also shows a snackbar for the same result, the user reads it twice. Pick one.
- **Clear stale errors.** Clear the error when the user picks another plan or starts a new purchase, so an old failure does not sit under the new choice.
- **Purchase without entitlement.** When the store returns success but the entitlement is not active, tell the user the store recorded the payment and to reopen the app or tap Restore. Do not call it a failure. See `revenuecat.md`, "Test purchase succeeds but no entitlement".
- Verify these on a device: cancel the sheet, use a declined test card, then switch plans.

## Accounts (12.x)

For apps with their own sign-in, where a server reads purchases by user id:
- Call `Purchases.logIn(userId)` after sign-in and `logOut()` on sign-out (skip `logOut` when `Purchases.isAnonymous`, it throws).
- After `logIn`, send who they are: `Purchases.setEmail(email)` when there is one, and `setFirebaseAppInstanceId` for the new customer too, since attributes belong to a customer. Do not await them in the login, catch errors, and check the account is still the same after reading the instance id (it is async).
- Do not allow a purchase until `logIn` has succeeded for the current user. A purchase made before it (offline at start, a failed login) lands on the anonymous `$RCAnonymousID`, and the webhook cannot match it to an account. Keep the wanted user and the logged-in user apart, and log in again before each purchase if they differ.
- Listen to `addCustomerInfoUpdateListener` before the first `logIn`, and push `logIn`'s returned `customerInfo` too, so a Pro from another device shows at once.
- On account switch, a cached Pro of the previous user must not count. With Riverpod, an `AsyncValue` keeps the old value while it reloads for the new user: read `value.isReloading ? null : value.value` (a plain refresh of the same user keeps its value). Checked with Riverpod 3.x.
- Run `logIn` and `logOut` one after another through one chain (`_chain = _chain.then(...)`): a sign-out then a quick sign-in can otherwise finish out of order and leave the SDK on the wrong id. Keep the wanted user id, and drop any `CustomerInfo` (from the listener or `logIn`) that arrives while the SDK is not logged in as that id, so another account's Pro never shows. `logIn` returns false offline: then show no store Pro at all (the stream stays unanswered) rather than a cached one. Checked 2026-12-03 on purchases_flutter 12.1.0 in unit tests with a fake SDK, not on a device.
- With a PIN or lock screen before the account loads, log in only once the app's auth state is "signed in", and log out only on a real sign-out: the states in between (starting, locked) must do neither.

## Server plan and store Pro together

For apps where the server holds the plan (a `plan` row with an end date, filled by a webhook or a REST sync). Checked 2026-12-03 on purchases_flutter 12.1.0 and riverpod 3.4.3 in unit and widget tests, not on a device.

- Pro in the app = the store's active entitlement on this device, or the server's plan up to its end plus the same grace the server uses. The store part opens Pro right after a purchase, before the server knows. Re-evaluate when the grace ends with a timer (cap it at a day; a long `Timer` can overflow on some platforms).
- Cache the server plan with the user id, and check the id when reading it back.
- A "Pro ended" notice waits until the server has been read in this session and the store has answered. A plan cached on the device may miss a renewal, and the store may have a purchase the server has not synced yet: either one shows the notice to someone who still pays. Offline, it says nothing. Remember a closed notice per account and end date, and stop showing it some weeks after the end.
- The delete account dialog says that deleting does not cancel the store subscription (only when Pro comes from a store, not a plan given by hand).

## Offers on the paywall (12.x)

- Play: `storeProduct.defaultOption` is the offer Play picked for this user (only eligible offers come back). Its `introPhase` / `freePhase` give the offer price and cycles.
- App Store: `storeProduct.introductoryPrice` is listed for everyone, eligible or not. Call `Purchases.checkTrialOrIntroductoryPriceEligibility(ids)` and show the offer only for `introEligibilityStatusEligible`; treat unknown as not eligible, so the paywall never promises a price it will not charge. Not tested on a real App Store sandbox yet.
- Show the offer price, how long it lasts and the normal price after it (store rules).

## UI after a purchase

- When Pro flips, a screen that switches from paywall to Pro screen unmounts the paywall mid-`await`. Capture `ScaffoldMessenger.of(context)` (and anything else from `context`) before the `await`, and show the result through it.
- A purchase from a modal bottom sheet: back and a tap outside respect `PopScope(canPop: !buying)`, but a drag-to-dismiss calls `Navigator.pop` directly and skips it (Flutter 3.50.1 `_ModalBottomSheet`). After the `await`, capture `ModalRoute.of(context)` before it and pop only `if (route.isCurrent)`, or a blind pop closes the page under the sheet.
- Disable Buy while any store call runs (a restore too), not only while buying, or the tap silently does nothing.
- The server learns of a purchase through the webhook, seconds later. Re-read server state once after a short delay (a few seconds) after a purchase or restore. In widget tests that delay is a pending `Timer`: end the test with `await tester.pump(<longer than the delay>)`, or the test fails with "A Timer is still pending".

## Entitlement cache

Caching only a boolean Pro flag keeps a lapsed subscriber Pro while offline until the next online launch. Store the expiry date from `EntitlementInfo.expirationDate` if that matters.

What the SDK already does (checked 06/11/2026, purchases_flutter 10.13.2 on Android SDK 10.22.1, `DateHelper.isDateActive` bytecode; iOS not checked):

- `getCustomerInfo()` offline returns the SDK's own disk cache. `isActive` is worked out when that cache is read: it compares the expiry with the last request date while that request is within a short grace window, and with the current time after it. So an expired plan stops being active offline without app code.
- The app's own cache only matters before the SDK answers and when the SDK throws (offline with no SDK cache). The SDK result must always replace it.
- A renewal shows up by itself: the SDK refreshes `CustomerInfo` on launch or foreground when its cache is stale and fires `addCustomerInfoUpdateListener`. Save the new expiry from that callback.

Cache pattern:

- Save `isPro` and the expiry in one write (`box.putAll`), so a crash never pairs a new state with an old expiry.
- `expirationDate` is ISO 8601, null for lifetime. If a non-null value does not parse, treat it as expired rather than lifetime.
- On read, a cached expiry at or before now reads as not Pro. An old cache that has no expiry key keeps its boolean until the SDK answers.
- Inject the clock (`DateTime Function() now`) so tests can cover the exact expiry moment.

## Android build

- The merged release manifest already contains `com.android.vending.BILLING` from the plugin. Confirm in `build/app/intermediates/merged_manifests/release/`.
- `versionCode` is the `+N` in `pubspec.yaml`, bump it above the last uploaded build.
