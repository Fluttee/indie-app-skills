# Google Play: products, service account, internal testing

Menu names as of Oct 2026. Play Console moves things around, so look for the nearest label.

## Before creating products

- **An AAB with the BILLING permission must be on any track.** Internal testing is enough. `purchases_flutter` and `react-native-purchases` add the permission. If Play says billing is not set up, upload the current build first.
- **Merchant account:** Settings > Payments profile.
- **Product IDs and base plan IDs are permanent.** They cannot be changed, and a deleted ID cannot be reused. Type them exactly as the app config expects.

## One-time product (lifetime)

**Monetize with Play > Products > One-time products > Create one-time product**

| Field | Value |
|---|---|
| Product ID | `lifetime` (same as the app config) |
| Tags | empty |
| Name | the paywall plan name, e.g. `Pro Lifetime` |
| Description | what Pro unlocks + "one payment, does not renew" |
| Icon | empty |
| Tax, compliance, and programs | default |

**Next > Purchase option:**

| Field | Value |
|---|---|
| Purchase option ID | `lifetime-buy` |
| Purchase type | **Buy** |
| Advanced options | no Quantities and limits, **Digital content** |

The first Buy option is marked backwards compatible automatically. RevenueCat needs that, nothing to do.

**Availability:** default (all countries).
**Pricing:** Set prices > Bulk edit pricing > select all countries > enter the local price > Apply. Play converts the other countries.
**Activate.**

## Subscription (monthly)

**Monetize with Play > Products > Subscriptions > Create subscription**

| Field | Value |
|---|---|
| Product ID | `monthly` |
| Name | e.g. `Pro Monthly` |

Then on the subscription page:

| Field | Value |
|---|---|
| Benefits (max 4, shown on Play) | one benefit per line, from the paywall |
| Description | internal only, e.g. `Pro monthly, auto-renewing` |
| Tax and compliance | default |

Benefits must not mention a price or a trial, Google rejects them.

**Add base plan:**

| Field | Value |
|---|---|
| Base plan ID | `monthly-autorenew` |
| Type | **Auto-renewing** |
| Billing period | **Monthly** |
| Grace period, Account hold | default |
| Resubscribe | **Allow** |
| Price | bulk edit like the lifetime product |

The **Set prices** dialog opens in the developer account's local currency (seen 2026-12-04: VND). Switch it to USD before typing a USD price, or the number is read as the local currency. Leave the other countries to Play's conversion unless a country needs a hand price.

**Save > Activate** the base plan. An inactive base plan is invisible to the app. Skip **Offers** (trials, discounts) unless the paywall can show offer terms.

### First-period offer ("first month at a lower price")

Checked 2026-12-13 on Play Console. Subscription > **Add offer** > pick the base plan:

| Field | Value |
|---|---|
| Offer ID | e.g. `first-month-199` (permanent) |
| Eligibility | New & existing subscribers > **New customer acquisition**, then "Never had this subscription" or "Never had any subscription" (stricter: a yearly subscriber cannot take the monthly offer) |
| Phase type | **Single payment**, duration 1 month |
| Price override | Fixed amount > Set all prices > select all > switch the currency to USD > price |

- **Discounted recurring payment** needs at least 2 billing periods ("Enter a value greater than 1"), so one discounted month is a Single payment phase.
- In RevenueCat SDKs the phase shows as `defaultOption.introPhase` with a price above 0; read `billingCycleCount` with a fallback of 1.
- Save, then **Activate** the offer. Only eligible users get it, the store picks it as the default option.

Use one base plan per subscription product. If the app strips `:basePlanId` to match IDs, two base plans on one product collapse to the same ID.

The app and RevenueCat will see this product as `monthly:monthly-autorenew`.

## Service account

Reuse the Firebase Google Cloud project.

### 1. Enable APIs

console.cloud.google.com > select the project > **APIs & Services > Library**, enable:
1. Google Play Android Developer API
2. Google Play Developer Reporting API
3. Cloud Pub/Sub API (for real-time notifications)

"Manage" instead of "Enable" means it is already on.

### 2. Create the service account

**IAM & Admin > Service Accounts > + Create service account**

| Field | Value |
|---|---|
| Name | `revenuecat` |
| ID | auto |
| Description | `RevenueCat Play billing` |

Grant roles **Pub/Sub Editor** and **Monitoring Viewer** (some accounts need **Pub/Sub Admin** instead). Skip the third step, **Done**.

### 3. JSON key

Row `revenuecat` > **⋮ > Manage keys > Add key > Create new key > JSON**. Copy `client_email` from the downloaded file.

The file is a private key:
- Never commit it or paste it in chat. If the user saved it inside the repo, check `.gitignore` covers it.
- After uploading to RevenueCat, deleting the local file is fine (or keep it in a password manager).
- **Do not delete the service account or the key in Google Cloud.** RevenueCat uses them to validate every purchase. Rotate by creating a new key, uploading it, then deleting the old one.

Who does what (the owner's flow on two apps, 2026-12-04 and 2026-12-13): the agent turns on the APIs, creates the service account, invites it in Play Console and, with the owner's go, presses Create new key (the browser saves the file to the Downloads folder; the agent checks the file name only, never opens it). The owner drops the file into RevenueCat and saves. The agent does not upload a key anywhere. Owners forget this split between apps, so say it up front.

### 4. Invite it in Play Console

Account level (not inside the app): **Users and permissions > Invite new users**.
1. Email: the `client_email`.
2. App permissions > Add app > the app.
3. Permissions:

| Permission | Why |
|---|---|
| View app information and download bulk reports (read-only) | read app and products |
| View financial data, orders, and cancellation survey responses | validate purchases |
| Manage orders and subscriptions | refunds, renewals |
| Manage store presence | optional, lets RevenueCat create products |

4. **Invite user > Send invitation.** No acceptance needed.

### 5. Upload to RevenueCat

See `revenuecat.md` step 1. Validation can take up to 36 hours. "Invalid credentials" during that window is normal. Editing and saving a product description in Play Console sometimes speeds it up (unconfirmed trick).

### Real-time developer notifications (required before testing refunds)

Without them RevenueCat never hears about refunds of one-time products, and learns about subscription changes late. Set them up after credentials are valid:

1. **RevenueCat** Play app > **Google developer notifications**: pick a topic ID (or the one listed) > **Connect to Google**. RevenueCat adds its own subscription to the topic.
2. **Google Cloud** > Pub/Sub > Topics > the topic > **Permissions > Add principal**: `google-play-developer-notifications@system.gserviceaccount.com`, role **Pub/Sub Publisher**. Grant it on the topic only, not the project. Connecting from RevenueCat does not always add it, and without it Play cannot publish. Check first: `gcloud pubsub topics get-iam-policy <topic> --project=<project-id>`. On 2026-12-13, with the service account on Pub/Sub Admin, Connect to Google added the grant itself and the test notification arrived.
3. **Play Console** > app > **Monetize with Play > Monetization setup**:
   - Tick **Enable real-time notifications**.
   - Topic name: the full `projects/<project-id>/topics/<topic>`.
   - Notification content: **Subscriptions, voided purchases, and all one-time products** when the app sells a one-time product.
   - Save, then **Send test notification**.
4. **Verify:** RevenueCat shows "Connected to Google" and a recent **Last received** time. "Test notification couldn't be sent" means step 2 is missing or has not applied yet. Wait a minute and send again.

A purchase refunded before the notifications were connected stays active in RevenueCat, because Google does not resend old notifications. Fix it from RevenueCat Customers > the transaction > **Refund**, which refunds and revokes through Google.

### Errors

- `iam.disableServiceAccountKeyCreation`: an Organization policy blocks keys. An org admin turns it off under IAM & Admin > Organization Policies.
- RevenueCat does not recognise the package: the Play app has no store listing or no uploaded build yet.
- Right after the upload, on a new app still in review that sells only one-time products (2026-12-13): the two catalog checks passed and "Could not validate access to Google Play subscription purchases because the Google Play package name was not found" failed, with the package name correct. Not verified yet whether it clears by itself once the app is published or the 36 hours pass; press Check credentials again then. Another new app still in its first review, with subscriptions and a one-time product already Active, showed "Valid credentials" right after the upload (2026-12-13). A third app, never reviewed, with one build on Internal testing and only a one-time product, failed the subscription check at the upload and showed "Valid credentials" on **Check again** well under an hour later (2026-12-26): wait and check again before changing any permission. Dropping the JSON file is not enough, the owner must also press **Save changes**: the check runs on the unsaved file, so its results do not prove that it was saved.
- RevenueCat **Connect to Google** fails with code `7628` ("Your Google service account credentials do not have permission to add Google Play as a publisher to your Google Cloud Pub/Sub topic"): RevenueCat has usually made the topic already. Grant **Pub/Sub Publisher** on that topic to `google-play-developer-notifications@system.gserviceaccount.com` (Real-time developer notifications, step 2), then press Connect again. Verified 2026-12-04: the service account kept Pub/Sub Editor and Monitoring Viewer, no Pub/Sub Admin needed. Raising the service account to Pub/Sub Admin is the older advice; prefer the topic-only grant.
- Play Console "Test notification couldn't be sent": the topic lacks Pub/Sub Publisher for `google-play-developer-notifications@system.gserviceaccount.com` (see Real-time developer notifications, step 2).
- Paywall shows prices but Buy fails with "The item you were trying to buy could not be found" (`responseCode: 4`, `ITEM_UNAVAILABLE`): the buying account is usually missing from **Settings > License testing**. Tick it and save, then retry after a few minutes. Full checklist in `SKILL.md`, "Diagnosing item not found on Play purchase".
- No prices at all, every Billing call fails with `SERVICE_UNAVAILABLE` (response code 2), even "Error getting billing config" (seen 2026-12-13, Billing via `purchases_flutter`, Samsung on Android 13): the app was live on Play but **not available in the device's country** (Play showed "This item isn't available in your country"), the release APK was sideloaded with the upload key, and the Play account had been added to License testing a few minutes before. Force-stopping the Play Store did not help. Not verified which cause it is (country or a license tester list not applied yet); retry after an hour, or test from an account and device in a country where the app is sold. Plan purchase tests before excluding the owner's own country.

## Internal testing

Uploading the AAB is not enough to test purchases.

1. **Before building**
   - Commit the IAP changes so the AAB matches git.
   - `versionCode` must be higher than any build already uploaded (Flutter: the `+N` in `pubspec.yaml`).
   - Release signing configured (`android/key.properties`, `signingConfigs.release`).
2. **Build and upload**
   ```bash
   flutter build appbundle --release
   # build/app/outputs/bundle/release/app-release.aab
   ```
   Upload to Internal testing and roll out.
   - A new app's first review covers internal releases too. Sending more changes while that review runs made Play cancel it and start again ("Restart review", seen 2026-12-13). When a production release is already in its first review, wait for it before sending the IAP build. Creating products, the service account invite and License testing do not touch the review.
3. **Testers**
   - Internal testing > Testers: add the Gmail, open the opt-in link, accept.
   - Account-level **Settings > License testing** (2026-12-13: reached from Home > Manage account > "See license testing page", URL `/console/u/0/developers/<id>/license-tester`; saving warns it affects every app on the account): add the same Gmail (make sure its list or email is ticked, then save), License response **RESPOND_NORMALLY**. Skipping this makes purchases fail with "item not found" even though prices load. License testers pay with test cards, and subscriptions renew every 5 minutes (up to 6 renewals) for both weekly and monthly, as of the last check.
   - Install **from the Play link**. `flutter run` or sideloaded builds often cannot buy.
4. **RevenueCat**
   - Play credentials valid, products show no errors.
   - After a test purchase: Customers (with **Sandbox data** on) shows the transaction and the entitlement is active.
5. **Cases**
   - Paywall shows the local Play price.
   - Buy lifetime: Pro unlocks, ads disappear.
   - Buy monthly: Pro unlocks, renewal after about 5 minutes, cancel in Play Store, Pro ends after the period.
   - Cancel the purchase sheet: no false error.
   - Uninstall, reinstall, Restore: Pro returns.
   - Offline launch: cached Pro still applies.
   - Declined test card ("always declines"): no Pro, and the message points at the payment method, not at the device.
   - Refund an order in Play Console > Order management with **Remove entitlement** ticked: RevenueCat logs the refund within a minute or two, Pro is gone after reopening the app, and Restore does not bring it back. This needs Real-time developer notifications connected, otherwise RevenueCat keeps the refunded purchase active.
   - A test purchase that succeeds but grants no Pro: check RevenueCat Sandbox testing access (`revenuecat.md`, "Test purchase succeeds but no entitlement").

## Data safety

Add **Financial info > Purchase history**. It covers subscriptions too.

Sources:
- https://support.google.com/googleplay/android-developer/answer/16430488 (one-time products)
- https://support.google.com/googleplay/android-developer/answer/12154973 (subscriptions)
- https://www.revenuecat.com/docs/service-credentials/creating-play-service-credentials
