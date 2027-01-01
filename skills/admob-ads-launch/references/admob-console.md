# AdMob console: privacy messages, Firebase link and test devices

Labels below come from the AdMob help pages (checked Nov 2026) and one console walk-through. Tell the user to look for the nearest label if the screen differs.

Help pages:

- Overview: <https://support.google.com/admob/answer/10107561>
- European regulations: <https://support.google.com/admob/answer/10113207>
- Privacy policy URL: <https://support.google.com/admob/answer/10113106>
- IDFA explainer: <https://support.google.com/admob/answer/10115331>
- US state regulations: <https://support.google.com/admob/answer/10860309>
- Which message shows when: <https://support.google.com/admob/answer/10114020>

## 0. Privacy policy URL (do first)

1. **Privacy & messaging** > **European regulations** card > **Manage** (or **Create** for the first message).
2. **Select apps**. In the **Privacy policy URL** column, click each app's row (iOS and Android separately) and enter `<privacy policy URL>`.
3. **Save**, then **Confirm**.

The page must not load consent-requiring scripts. Without the URL, the European message cannot be published.

Seen 2026-12-13: an app added to AdMob before it is on a store can show `about:blank` in that column, and a message for it was still Published with that value. So read the column for every app in the message, not only new ones, and replace `about:blank`.

One message per account is enough: a single European regulations message can hold every app (`%%APP_NAME%%` fills the name, the privacy URL is per app). To merge, add the apps to the message you keep and Publish: AdMob asks "You're already showing this message type on one or more of the apps you've selected", and **Confirm** turns the other messages for those apps into Draft (not deleted). Keep the languages in the kept message (Additional languages, select all).

Blank page: an ad blocker extension stops Privacy & messaging from loading. The AdMob menu shows but the content stays empty, with no error, while Apps and Ad units still work (seen 2026-12-26 in Microsoft Edge; it loaded at once after the owner dealt with the blocker). Ask the owner to allow `admob.google.com` in the blocker, then reload. An earlier note blamed Edge itself for "Blocked" answers from the browser extension on these pages; whether the ad blocker caused those too is not verified. The message list and editor may render in a cross-origin iframe, so work from screenshots when page search finds nothing.

## 0b. Link to Firebase (every app, each platform)

Done for 7 apps on 2027-01-01. The Firebase project must already hold an app with the same package name or bundle id.

1. **Settings** > **Linked services** (`https://admob.google.com/v2/settings/product-linking/list`) > **Manage app links**. Each app and platform has its own row: **Linked** or **Not linked**.
2. Expand the row and turn on the **Firebase** switch. A dialog opens, nothing is linked yet.
3. **Link options**: keep **Link to an existing Firebase app and project**.
4. **Firebase project**: pick the app's project. In all 7 cases the list held only the project with the matching app. If the project is missing, check that it has an app with this id and that the Google account can open it (not verified).
5. The card shows the Firebase app's name, package or bundle id, and platform. Check all three, then **Link app**.
6. "You've successfully linked" appears. Reload the list: the row says **Linked**.

- Linking authorizes Google to share the app's Firebase data with AdMob, as the dialog says. The owner decides.
- Say so in the privacy policy, in the Ads section: "If you share usage data, Google may also use it in AdMob to improve ads." Store forms (checked 2027-01-01 on forms that already declare AdMob's own data, App interactions and Device ID shared for ads): no new row was needed.
- No new release is needed with Google Mobile Ads SDK 18.1.0 or later (Android) or 7.44 or later (iOS). The dialog says data can take up to 48 hours.
- Then check GA4 > Events for `ad_impression`. Expect no data for the days before the link.
- The page needs a wide window. On a very busy Mac it stayed blank to the browser extension until the load dropped.

## 1. European regulations (all apps)

**Privacy & messaging** > **European regulations** > **Create**:

| Field | Value |
| --- | --- |
| **Select apps** | Every app that shows ads (iOS and Android), **Confirm** |
| **Default language** | English |
| **Additional languages** | The app's own languages, if the list has them |
| **User choices > "Do not consent"** | **ON**, all countries. Some EU regulators expect a reject button on the first screen |
| **Close (do not consent)** | OFF |
| **Targeting** | **Countries subject to GDPR (EEA, UK, and Switzerland)**. Not **Everywhere** unless the app wants every user to see a consent dialog |
| **Message name** | `GDPR - <app>` (internal only) |
| **Edit and format** | Default |

**Publish**. The settings gear on the card holds ad partners and purposes. Leave Google's defaults unless the user runs mediation partners that must be listed.

Without this message: UMP fails on every launch with `no form(s) configured for the input app ID`, `canRequestAds` still returns `true`, and EEA/UK/Swiss traffic gets limited or no ads under Google's EU User Consent Policy.

## 2. IDFA explainer (iOS app only)

**Privacy & messaging** > **IDFA** > **Create message**:

| Field | Value |
| --- | --- |
| **Select apps** | The iOS app only |
| **Default language** | The app's main language |
| **Message name** | `IDFA - <app>` |
| **Edit and format** | Short, neutral title and body (below) |

**Publish**.

- The explainer has a **Continue** button that leads to the system ATT alert. The alert text is `NSUserTrackingUsageDescription` from `Info.plist`.
- It shows only while ATT is not determined. To see it again on a test device, delete and reinstall the app.
- When it is live, UMP's consent form call shows the explainer and triggers ATT itself. The app's own ATT call afterwards finds the status already set and does nothing, so the user is never asked twice.
- With the European message too: EEA users see the European message first.
- Copy must follow App Store Guideline 5.1.1(iv): explain, do not offer rewards or pressure. Example: title "More relevant ads", body "Next, you can allow the advertising ID so ads fit you better."

## 3. US state regulations (optional)

**Privacy & messaging** > **US state regulations** > **Create**:

| Field | Value |
| --- | --- |
| **Select apps** | Every app that shows ads |
| **Default language** | English (only English and Spanish exist) |
| **Targeting** | **All current and future supported US states** ON |
| **Message name** | `US states - <app>` |

**Publish**. Shown only when a user in a covered state opens the app's privacy options entry point (`showPrivacyOptionsForm`), never at launch. Low value for an app whose users are outside the US, but cheap.

## Test devices

**AdMob > Settings > Test devices > Add test device**:

- iOS: the **IDFA**. Matches only when the user allowed tracking for that app. Otherwise the IDFA the SDK sees is all zeros.
- Android: the advertising ID.
- Changes apply within minutes, no app update needed.

For devices that deny tracking, or for testers you cannot ask, use the hashed ID from the SDK log in the app config instead (`references/flutter.md`).

## After release

- Link the iOS app to its App Store listing (App settings). Unlinked new apps get very little fill.
- Android, App settings > App store details > Add: on the day the app went public on Play, searching by package name found nothing, while pasting the full listing URL (`https://play.google.com/store/apps/details?id=<package>`) found it (2026-12-13). The steps: pick the app, confirm the package name, Save. The verify step then said app-ads.txt did not match even though the file was right: that is the crawl delay below, check again after 24 hours. App settings > **Verify app** the next morning (about 13 hours later) passed (2026-12-14). Apps public for weeks with the file already live verified at once when linked. An app with no store linked stays "Requires review, Limited ad serving, Add store to lift limit" for good: AdMob does not link it by itself, so link every app as soon as its listing is public. After verifying, AdMob reviews the app (2 to 3 days).
- iOS, the same two effects (2026-12-31): searching by the numeric App Store id found nothing, the full URL (`https://apps.apple.com/us/app/<name>/id<number>`) found it, and Verify app then failed two days after release although the file and the listing's developer website were right. The app list showed it Ready, ad serving enabled, the next day (2027-01-01).
- Check app-ads.txt on the developer website matches the publisher ID (AdMob > Apps > app-ads.txt).

## Max ad content rating (Blocking controls)

Checked Nov 2026 in the console:

- **Blocking controls > All apps > Content > Maximum ad content rating** (G, PG, T, MA) applies to every app in the account. A new account showed MA (all ads).
- Moving the slider shows an estimate such as "-18% impressions, -47% revenue" for MA to PG. It is based on the past 30 days of the whole account, so with other live apps it measures them, not the new app. Do not lower "All apps" for one new app.
- To limit one app, use a blocking control for that app only, or set `maxAdContentRating` in the SDK's `RequestConfiguration` (needs a new build). Not verified: the exact menu name for the per-app control.
- Levels: G for all ages, PG adds cartoon violence, T adds general health, social networks, scary imagery and fight sports, MA adds alcohol, weapons and sexual content. **Sensitive categories** blocks single topics without changing the level.

## app-ads.txt on a subdomain

- The crawler takes the host of the developer website in the store listing and probes up to one subdomain level, so a listing website `https://<app>.<domain>` can serve `/app-ads.txt` itself: <https://support.google.com/admob/answer/9363762>.
- Serve it as `text/plain` at the site root. AdMob verifies only once the app is public on the store, up to 24 hours after; during a closed test "not verified" is expected.
