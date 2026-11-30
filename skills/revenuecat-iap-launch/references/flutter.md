# Flutter: purchases_flutter

Checked against `purchases_flutter` 10.13.2 (10.x line). Re-check the package source of the version in use before relying on the notes below.

## How the app should read plans

- `Purchases.getOfferings()` then `offerings.current`. Keep only packages whose product ID is in the app config.
- Price: `package.storeProduct.priceString`. Never hardcode prices. The value comes from the store behind the API key (Play, App Store, or the RevenueCat Test Store for `test_` keys).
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
- `purchaseCancelledError`: no error message, the user closed the sheet on purpose.
- `paymentPendingError`: say the purchase is pending and Pro will unlock when the store confirms it.
- **One error surface.** If the service writes the error into paywall state and the page also shows a snackbar for the same result, the user reads it twice. Pick one.
- **Clear stale errors.** Clear the error when the user picks another plan or starts a new purchase, so an old failure does not sit under the new choice.
- **Purchase without entitlement.** When the store returns success but the entitlement is not active, tell the user the store recorded the payment and to reopen the app or tap Restore. Do not call it a failure. See `revenuecat.md`, "Test purchase succeeds but no entitlement".
- Verify these on a device: cancel the sheet, use a declined test card, then switch plans.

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
