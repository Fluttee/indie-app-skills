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
| Product ID | `lifetime` (same as Play and the app config). Deleted IDs cannot be reused. |
| Price | local price tier |
| Localization | display name and short description in the app language |
| Review Information | paywall screenshot + note for the reviewer |

Status becomes **Ready to Submit**. The **first IAP must be submitted with an app version**: on the version page, section In-App Purchases, select it.

## Subscriptions

1. **Monetization > Subscriptions**: create a Subscription Group (e.g. `Pro`) with a localization.
2. In the group, one Auto-Renewable subscription per period: `monthly` (1 month), `weekly` (1 week) if sold. Each needs price, localization and a review screenshot.
3. Plans in one group are mutually exclusive, Apple handles upgrades and downgrades.
4. Auto-renewable subscriptions need a **Terms of Use (EULA)** link: add the terms URL to the app description, or fill App Information > License Agreement.

## Keys for RevenueCat

- **Users and Access > Integrations > In-App Purchase:** create a key, download the `.p8` (one download only), note Key ID and Issuer ID.
- Optional: **Integrations > App Store Connect API**, Team Key with App Manager role, lets RevenueCat import products.
- **App Store Server Notifications:** App Information > paste the RevenueCat URL, Version 2.

## Sandbox testing

- **Users and Access > Sandbox > Test Accounts:** create an account with an email never used as an Apple ID.
- On the device: Settings > Developer > Sandbox Apple Account.
- Sandbox renewals are accelerated: 1 week renews after about 3 minutes, 1 month after about 5 minutes, as of the last check. Recent iOS versions let you change the renewal rate per sandbox account.

## Until iOS is real

While iOS still uses a RevenueCat `test_` key:
- Prices on the paywall come from the RevenueCat Test Store product, e.g. $99.99. That is not the App Store price.
- A release build with a Test Store key crashes, so do not ship iOS until the `appl_` key and App Store products exist.

## App Privacy

Add **Purchases > Purchase History** (App Functionality). If the app shows ads with IDFA, Device ID used for tracking must also be declared.
