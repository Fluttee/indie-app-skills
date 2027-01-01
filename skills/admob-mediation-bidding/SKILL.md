---
name: admob-mediation-bidding
description: Find why AdMob earnings are low (eCPM split by format and country, the eCPM Trends peer report) and add bidding mediation (AppLovin, Pangle, Mintegral, Unity Ads) to a Flutter app that uses google_mobile_ads. Covers the official gma_mediation_* adapters, the Maven repositories Pangle and Mintegral need, SKAdNetwork IDs for iOS, what the owner must do in each network and in AdMob (accounts, mediation groups, app-ads.txt lines, GDPR ad partners), and how to verify with Ad Inspector. Use when a user says "my eCPM is very low", "others get 1.7 and I get 0.17", "add mediation", "add AppLovin / Pangle / Mintegral / Unity", or "match rate is low".
---

# AdMob: low eCPM and bidding mediation

Checked 2027-01-01 on Flutter 3.50.4, `google_mobile_ads` 9.1 and 9.2.

## 1. Diagnose before changing anything

The blended eCPM on the AdMob home page mixes every format and country. Split it first.

1. Reports > AdMob Network, last 7 days. Dimensions: App + Ad unit. Read eCPM, impressions, match rate and show rate per unit.
   - Banner and native usually earn a few cents per 1,000 in low-price countries, interstitial and rewarded about 10 to 50 times more. An app where banners and natives are 90% of impressions has a low blended eCPM even when each format is priced normally.
   - Judge the app by revenue per daily user (Ads ARPDAV), not by eCPM.
2. Same report, dimensions App + Country. Country mix explains a lot: traffic from Egypt, Algeria or Vietnam earns far less than the US.
3. Reports > eCPM Trends. Add the Format and Country dimensions, remove Date, filter Country to the app's main country. This compares each format with "peers" in the same country.
   - The peer group comes from "Manage peer settings" (category, platform). It may default to a category that does not fit (a study app compared with action games). Changing it is an account setting: ask the owner. Ticking a parent category ticks all its subcategories (Education: 9, including Driver's Education and Study Guides & Test Prep, 31,970 apps on 2027-01-01). With a country filter some peer formats are hidden for privacy.
4. Mediation > Mediation groups. Only "AdMob (default)" means no other network bids.
5. Blocking controls: check the maximum ad content rating and the blocked categories before blaming demand.

Show rate well under 100% on full-screen formats means ads are loaded and thrown away (preloaded but never shown). It does not lower eCPM by itself, but it wastes requests.

## 2. Which networks

Start with networks that bid through AdMob with no waterfall work: AppLovin, Pangle, Mintegral, Unity Ads. They are strong in Southeast Asia, the Middle East and Africa. Meta Audience Network needs business verification; add it later.

Adding adapters does nothing until each network has an account and an AdMob mediation group uses it, and every adapter makes the app bigger. Ship only the adapters of networks whose account is approved and mapped in AdMob: an unused network SDK earns nothing but still has to be named in the privacy policy, Data safety and App Store privacy, and may be refused later anyway (decided 2027-01-01 after AppLovin and Pangle refused and Mintegral was still pending). Add the next network in a later release, with its disclosures.

## 3. Code (Flutter)

```bash
flutter pub add gma_mediation_applovin gma_mediation_pangle gma_mediation_mintegral gma_mediation_unity
```

Versions on 2027-01-01: applovin 2.7.1, pangle 4.4.0, mintegral 2.3.0, unity 1.13.0. All need `google_mobile_ads` ^9.1.0, Android minSdk 24 (Flutter 3.50's `flutter.minSdkVersion` is 24) and iOS 13.

- No Dart code is needed: `MobileAds.instance.initialize()` starts the adapters. Google's guides list optional calls only (`GmaMediationApplovin.setDoNotSell`, `GmaMediationUnity.setCCPAConsent`).
- GDPR consent from UMP reaches the networks by itself (TCF string or Google Additional Consent), per each adapter's guide.
- Android: Pangle and Mintegral host their SDKs in their own Maven repositories. Without them the build fails with `Could not find com.pangle.global:pag-sdk` (seen 2027-01-01). Add to `android/build.gradle.kts`:

```kotlin
allprojects {
    repositories {
        google()
        mavenCentral()
        maven { url = uri("https://artifact.bytedance.com/repository/pangle/") }
        maven {
            url = uri("https://dl-maven-android.mintegral.com/repository/mbridge_android_sdk_oversea")
        }
    }
}
```

- iOS: add each network's SKAdNetwork IDs to `SKAdNetworkItems` in `Info.plist`, next to Google's. Machine-readable lists:
  - AppLovin: `https://skadnetwork-ids.applovin.com/v1/skadnetworkids.json` (153 IDs on 2027-01-01)
  - Unity: `https://skan.mz.unity3d.com/v3/partner/skadnetworks.plist.json` (76)
  - Mintegral: `https://dev.mintegral.com/skadnetworkids.json` (105, all in AppLovin's list)
  - Pangle: `https://pangleglobal.com/integration/ios14-readiness` (a web page). Its own IDs `238da6jt44` and `22mmun2rn5` are in AppLovin's list. Not checked against its whole list.
  - The union of the three JSON lists was 157 IDs and held all 50 of Google's. Append only the missing ones, then run `plutil -lint` and check every entry matches `^[a-z0-9]{10}\.skadnetwork$`. Joining ID files with `cat` glued the last line of one file to the first of the next (no trailing newline) into one bad entry that `plutil` still accepts.
- iOS with Swift Package Manager (no Podfile): the adapters' `Package.swift` ranges apply, not the podspec pins. The first iOS build adds the network SDKs to `ios/Runner.xcworkspace/.../Package.resolved`: commit it with the change.
- AppLovin adds `ACCESS_WIFI_STATE` to the merged Android manifest.
- Privacy policy, Play Data safety and App Store privacy must cover each network SDK in the app; Google's AdMob disclosure pages cover only the Google Mobile Ads SDK.
  - Unity's Play answers (docs.unity.com/en-us/grow/ads/privacy/google-data-safety, read 2027-01-01): collected and shared, approximate location, personal identifiers, purchase history, page views and taps, other app activity, app diagnostics and device IDs. This goes beyond a typical AdMob-only form (user IDs, purchase history and other actions become "shared"; purposes add advertising). Its Apple answers (docs.unity.com/en-us/grow/ads/privacy/apple-privacy-survey) date from 2021; only Device ID is marked as tracking.
  - Mintegral's compliance statement on dev.mintegral.com needs a login (2027-01-01): read it in the account before shipping its adapter.
  - Whether a network SDK receives purchase history or a user ID when the app never passes them is not verified; the answers above follow each network's own page.

## 4. What the owner does (Claude does not create accounts)

For each network:

1. Sign up: AppLovin `https://dash.applovin.com/signup`, Pangle `https://www.pangleglobal.com/`, Mintegral `https://dev.mintegral.com/`, Unity `https://cloud.unity.com/`. An individual developer signs up as a person (own name in the company field), not as the company that publishes the store listing if that is someone else's.
   - AppLovin answered a new signup with "not accepting new publisher accounts" by email (2027-01-01). Plan without it; the adapter does nothing without an account and can stay in the app.
   - Mintegral approves accounts by hand; the signup ends on a "staff will contact you" page.
2. Keys for bidding:
   - AppLovin: Account > Keys, SDK Key and Report Key. No app or zone is needed for bidding.
   - Pangle: add the app per platform (App ID), a placement per ad unit with pricing type In-App Bidding (Placement ID). Applications > Add opens a batch table; the status "Live" is disabled until the account's company info is filled in (2027-01-01). That form (Company info > Qualification Info) asks for a company qualification type and number, and says Pangle does not accept individual developers or sole proprietorships. An individual developer cannot use Pangle: check this before signing up.
   - Mintegral: App Key (APP Setting), App ID per platform, a placement and ad unit per ad unit with bidding type Header Bidding. Native uses "Native (Custom Rendering)".
   - Unity (dashboard checked 2027-01-01): Monetization > Apps > Add app with the store URL. A project holds one app per platform, so make one project per app (the Project field has "Add project"). Answer the child-directed question. Then Placements > Create placement, pick the app, keep Rewarded, Interstitial and Banner ticked: it makes `BP_Rewarded_<Platform>`, `BP_Interstitial_<Platform>`, `BP_Banner_<Platform>` and shows the Game ID (one per app and platform). Ticking a single format opens a manual form instead; keep all three, unused placements cost nothing. Unity has no native format in AdMob mediation.
   - Unity offers "Power Unity Ads with Developer Data" ("Enable and continue") in these dialogs: optional extra terms, not needed for mediation; "Continue" skips it.
3. AdMob (checked 2027-01-01): a mediation group targets one format and one platform but can hold ad units of many apps, so one group per format and platform is enough (for example "Unity bidding - Android Interstitial").
   - Mediation > Create mediation group, pick format and platform, name it, Add ad units. Ticking an app in the picker adds all its units of that format; check the list on the right.
   - Bidding > Add ad source > search the network > Select. The first time for a network, a dialog asks to "Accept terms" (Google's Ads Data Processing Terms for secure signal sharing) and to acknowledge the bidding agreement: the account owner clicks these.
   - "Map ad units" then lists every unit: Add mapping, type the network's ID for that app (Unity: Game ID), Add mapping on the unit row, mapping name and placement ID (Unity: `BP_<Format>_<Platform>`), Save, then Done and Save the group.
   - A mapping is saved at once and shared by every group that uses the unit. Unity rewarded shows as its own source "Unity Ads (bidding) (Rewarded)", so the Game ID is typed again there.
   - iOS groups have an extra "IDFA availability" segment; keep All.
4. Add each network's `app-ads.txt` lines to the developer website's `app-ads.txt`. Unity: Organization settings (Monetize) lists the seller lines (164 lines on 2027-01-01). The same page checks the site's app-ads.txt and fails with "badUrlForm" while the organization's developer website is blank. The Developer website field is on that Monetize page (General settings, pencil), not in the Administration > Organization settings page. One URL per organization; after it was set the page said the file is up to date the same day (2027-01-01).
5. AdMob > Privacy & messaging: the networks must be GDPR and US states ad partners, or they get no consent in those regions. The defaults may already cover them (2027-01-01): GDPR "Automatically include common ad partners" already ticked Unity Ads (vendor 1549) and Mobvista/Mintegral (867), and US states "Use active ad partners" follows the sources in use. Search the partner list before changing anything.
6. Unity payout (checked 2027-01-01): Monetization > Payments > payout profile, a Tipalti form in four steps (Address, Payment Method, Tax Forms, Done). For an individual in Vietnam it offered Local Bank Transfer in VND (bank name, SWIFT, account number, date of birth), minimum payout USD 100, fee USD 5 plus FX. W-8BEN: leave Part II (treaty) empty for a country with no US income tax treaty in force (Vietnam: signed 2015, not in force as far as known; check the IRS treaty list). Use a full street address (house number or hamlet) and type the signature name exactly as in Part I. The profile showed "Verified" right after submitting.

## 5. Verify

- Build Android and iOS once after adding the adapters.
- Ad Inspector (shake or call `MobileAds.instance.openAdInspector`) on a test device: every adapter listed as initialized, then single ad source testing per network with its test mode on.
- After 1 to 2 weeks: match rate and eCPM per format in the AdMob Network and Mediation reports. Not verified yet how much eCPM rises for a given country.
