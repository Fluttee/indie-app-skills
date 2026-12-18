# RevenueCat: apps, products, entitlement, offering, keys

The dashboard changes often. Labels below come from the docs as of Oct 2026.

If the project already has a Test Store setup (the app uses a `test_` key), an entitlement and offering may exist. **Reuse them, attach the new store products, do not create duplicates.**

Changing a product ID after Test Store products exist (checked 2026-12-04): a product identifier cannot be renamed, so create new Test Store products, attach them to the entitlement, and point each offering package at the new product (Offering > Edit > Product). The package identifiers can stay. The display name must be unique within the app: a new product with the same display name as an old one is refused ("already has a product with ... as its display name"), so give it a different one. The Test Store price field is a number input (type `4.99`, a dot) and cannot be edited after saving. Keep the old products attached to the entitlement so old test purchases still count. Redeploy any server code that lists product IDs, or new purchases are ignored.

## 1. Add the store app

**Project > Apps & providers > + New**

| Store | Fields |
|---|---|
| Google Play | App name (e.g. `My App (Android)`), package name, Service Account Credentials JSON |
| App Store | bundle ID, `.p8` In-App Purchase key, Key ID, Issuer ID, optional ASC API key |

Play credentials can take up to 36 hours to validate. Steps 2 to 4 work meanwhile.

## 2. Products

**Product catalog > Products > + New product**, pick the store app. Import when credentials are valid, otherwise enter manually.

App Store products: Import needs an App Store Connect API key on the iOS app (the In-App Purchase key is not enough). Without it, Import says "No new products available to import": create them by hand with the exact product IDs. Their status then reads "Could not check" (seen 2026-12-04), with a hover note "Connection issue... App Store Connect API credentials". It is only a dashboard warning: sandbox and live purchases work in that state (verified 2026-12-18 on three apps that sold for weeks without the key).

To clear it: on the App Store app, **App Store Connect API**, upload a Team Key `.p8` (App Manager or higher), Key ID and Issuer ID; Vendor number is optional. Save, and the products read their ASC status (e.g. Approved) at once (2026-12-18). After the first upload, the account's other projects offer **Select existing key**, no second upload.

Before creating a key, reuse one: the Team Keys list (Users and Access > Integrations > App Store Connect API) shows name, creator, role and last use, but a `.p8` downloads only once, so a key is usable only if its file is still on hand. To test a local file without the UI, sign an ES256 JWT (`iss` = Issuer ID, `aud` = `appstoreconnect-v1`, header `kid`) and `GET /v1/apps`: 401 means revoked or another team. Reading `/v1/users` is not a sign of Admin: an App Manager key read it too (2026-12-18). Watch the upload: the In-App Purchase key's file input comes first on the page, and a file sent there replaces the purchase key.

| Plan | Identifier | Type |
|---|---|---|
| Lifetime (Play) | `lifetime` | **Non-consumable** |
| Monthly (Play) | `monthly:monthly-autorenew` (`subscriptionId:basePlanId`) | Subscription |
| Lifetime / monthly (App Store) | `lifetime`, `monthly` | Non-consumable / Subscription |

**Non-consumable is critical** for Play one-time products. As Consumable, RevenueCat consumes the purchase and the user can buy and pay again. Fixable later by editing the product.

## 3. Entitlement

**Product catalog > Entitlements.** Open the existing one or create it. The identifier must equal the app config exactly (`<entitlement_id>`). **Attach** every product of every store. Leave Test Store products attached.

## 4. Offering

**Product catalog > Offerings.**

1. Create `default` if none exists (identifier is permanent).
2. **+ Add package** per plan, using the standard identifiers: `$rc_lifetime`, `$rc_monthly`. Attach each store's product to the package.
3. **Order matters:** paywalls usually render packages in offering order and preselect the first. Put the main offer first (lifetime, see `pricing.md`). Reordering needs no app release.
4. Make sure it is the **Default / current** offering (`⋮ > Make default`). An app reading `offerings.current` ignores every other offering.
5. Do not add packages for plans you do not sell (e.g. Weekly). A leftover Test Store weekly package can be removed or ignored if the app filters plans by config.

## 5. API keys

**Project settings > API keys**, or the store app's **Public API key**.
- `goog_...` Android, `appl_...` iOS. Public, safe in the binary and repo.
- `test_...` Test Store key. Fine for debug. **Crashes release builds.** Prices shown are the Test Store product prices set in RevenueCat.

## 6. Verify a purchase

**Customers**, turn on **Sandbox data**, find the test user, check the transaction and that the entitlement is active.

Before the first test purchase, check **Project settings > Sandbox testing access**. With "Allowed App User IDs only" and an empty list, sandbox purchases are recorded but grant no entitlement. Pick **Anybody** while testing Android (only License testing accounts can make Play sandbox purchases). Revisit it before iOS ships, since TestFlight users also buy in sandbox.

Refunds and revocations reach RevenueCat only through **Google developer notifications** (and App Store Server Notifications on iOS). Without them a refunded one-time purchase stays active in RevenueCat. Connect them before testing refunds (setup and verification in `google-play.md`, "Real-time developer notifications"). A purchase refunded before they were connected is not resent: open it in Customers and use **Refund**, which refunds and revokes through the store.

## Test purchase succeeds but no entitlement

Symptom: the store sheet says the payment went through, the app reports Pro is not active, and the SDK log shows no error. In Customers (Sandbox data on) the transaction is listed under **Unattached products** and the customer has no current entitlements.

Check in order:
1. Project settings > Sandbox testing access (see above). This is the usual cause when the entitlement page already lists the product.
2. Product catalog > Entitlements: the store product is attached.
3. The product identifier matches the store (`subscriptionId:basePlanId` on Play).

## Paywall says "packages not available"

Check in order:
1. Store credentials valid.
2. Store product Active (Play) or Ready to Submit / approved (App Store).
3. Offering is current, package has this store's product attached.
4. App installed from the store by a tester account.
5. Android subscriptions: app matches IDs after stripping `:basePlanId`.

## Monitoring after launch

Charts: compare conversion of lifetime vs monthly after a few weeks. If monthly dominates, consider swapping the package order.

Sources:
- https://www.revenuecat.com/docs/offerings/products-overview
- https://www.revenuecat.com/docs/getting-started/entitlements
- https://www.revenuecat.com/docs/offerings/overview
- https://www.revenuecat.com/docs/platform-resources/non-subscriptions
