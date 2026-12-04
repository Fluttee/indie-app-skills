---
name: apple-app-transfer
description: Release an iOS or macOS app under someone else's Apple team (a company account) and move it to your own account later with App Store Connect App Transfer, without users losing their Keychain data. Use before the first build on a borrowed team, and when planning the transfer.
---

# Apple App Transfer

Read on 2026-11-17 and 2026-11-18: the App Store Connect Help pages on app transfer, "Delete an App ID", and two Apple DTS threads (706128 revised 2026-04-07, 726936). Not done end to end yet: nothing here is checked on a real transfer.

## Before the first build on the borrowed team

The cheap moment is before users exist. After a release, each fix needs a migration build that most users install before the transfer.

- **Point of no return.** "You cannot delete an explicit App ID for an app you uploaded to App Store Connect." After the first upload (TestFlight counts), the bundle ID stays on that team until a transfer, and a transfer needs at least one version released on the App Store. A TestFlight-only app cannot move
- **Keychain (iOS).** Normal keychain access groups start with the App ID prefix (the Team ID), so items are unreadable after the first update signed by the new team. Items in an app group keychain access group (`group.<id>`) stay readable once the app group is transferred too (DTS 706128: "That's no longer the case", about there being no supported way). Save every item there from the start. In Flutter, `flutter_secure_storage` takes `IOSOptions(groupId:)`; per-call options replace the constructor's, so set it on each `IOSOptions`. Every extension that reads the items needs the App Group entitlement
- **macOS.** "Once your Mac app has shipped with the app group entitlement, you can't transfer the app, even if you've removed the entitlement in your latest build" (DTS 726936). Never give a Mac app (or Mac Catalyst app) an App Group if it may move. So the Keychain route above is iOS only: Mac users lose their Keychain items, and macOS 14+ asks for access to the sandbox container when the signing team changes (Apple's sandbox file access docs, not read in full). Accessibility and other privacy grants are tied to the signature too
- **Settings** that need no secrecy belong in the app's own container (`UserDefaults`, `shared_preferences`), not the Keychain: they survive a team change on both platforms
- **Every target** on the borrowed team in Xcode, extensions included. An extension built once on a personal free team registers its bundle ID there, and a free team cannot delete it: the other team then gets "is not available"
- **A written agreement** with the team owner: the Account Holder starts the transfer on request, deletes the App Group on request, generates Sign in with Apple transfer identifiers, keeps its keys until yours are live. Only the Account Holder can start a transfer, and a suspended or lapsed account cannot

## Transfer rules (App Store Connect Help)

- Both Account Holders; recipient's Apple Account and Team ID; both accepted the latest agreements; neither account pending or changing
- One released version, no pre-order, no version in Processing for Distribution, Waiting for Review, In Review, Accepted, Pending Developer Release or Pending Apple Release. In-app purchase product IDs cannot clash with the recipient's: "In-App Purchase product IDs on the app can't be the same as product IDs on any apps in the recipient's account" (App transfer criteria, read 2026-12-04). IDs cannot be renamed and a deleted ID is never freed, so a clash blocks the move for good (stay, or a new app users install again). Prevent it before the first product: every App Store product ID starts with the bundle id (`<bundle_id>.pro_monthly`), and the recipient account never gets a product with an ID of an app that may move to it
- Before: TestFlight off, every build and tester removed, Test Information cleared
- 60 days to accept; metadata frozen while pending; up to 2 business days of processing; the app stays on sale
- Moves: bundle ID, App ID, ratings, reviews, updates to users. Does not: TestFlight, promo codes, certificates, profiles, APNs keys
- App Group: after the transfer the old team deletes it and the new team registers it at once (another team can take the ID in between, DTS 706128). The old team can then ship no app that uses it

## After the transfer

- APNs: a new key on the new team, into the push provider the same day
- Universal Links: add `<NEW_TEAM_ID>.<bundle id>` to the AASA file before the transfer, and keep the old one while users run builds signed by the old team (months), as their app ID still has the old prefix
- Sign in with Apple: ungroup before the transfer. The old team generates transfer identifiers with its client secret; the new team exchanges them within 60 days of accepting (Apple's "Transferring your apps and users to another team", not read in full)
- Test the update path: install the store build, use it, update to a build signed by the new team, check the session, local data, push, links

## Not verified

- Whether extension App IDs move with the app
- Whether App Group container files survive the delete and register again (one report of about a quarter of users losing them; DTS said that path is not supported)
- Whether start at login survives a new signature on macOS
