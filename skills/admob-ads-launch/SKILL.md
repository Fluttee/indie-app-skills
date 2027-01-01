---
name: admob-ads-launch
description: Launch and debug Google AdMob ads in a mobile app (Flutter google_mobile_ads, native iOS and Android) with the User Messaging Platform (UMP) and iOS App Tracking Transparency (ATT). Covers the consent and ATT order at startup, the AdMob Privacy & messaging messages (European regulations, IDFA explainer, US state regulations) field by field, test devices on iOS (IDFA vs hashed ID), why a new app shows no ads, reading AdMob and UMP logs from a physical iPhone or iPad without sudo, and telling a TestFlight install from a developer build. Also covers linking each AdMob app to Firebase, a required step for every app, or GA4 shows no ad revenue. Use when a user says "no ads on iOS", "the ATT prompt never shows", "the app is not in Settings > Privacy > Tracking", "UMP error: no form(s) configured", "test device does not get test ads", "No ad to show", "do I need the GDPR message", "set up AdMob privacy messages", "link AdMob to Firebase", "GA4 shows $0 ad revenue", "no ad_impression event", "no ATT or ads on the first launch only", "rejected: select Yes for Advertising in Age Rating", or "the Android release build crashes at launch since ads were added" (WorkDatabase, R8).
---

# AdMob ads launch

Most "no ads" and "no ATT prompt" reports on a new app come from three things, often together:

1. **No message in AdMob Privacy & messaging.** UMP then fails on every launch with `no form(s) configured for the input app ID`. Code that asks for ATT only after UMP succeeds never shows the ATT prompt, so the app never appears in Settings > Privacy > Tracking.
2. **No fill on a brand-new app.** Real ad units return code 1 `No ad to show` until the app has traffic and, on iOS, is linked to its App Store listing. Without IDFA (ATT denied or never asked) demand is lower still.
3. **Test devices that cannot match.** The AdMob console registers an iOS test device by IDFA, which is all zeros until the user allows tracking. The hashed ID from the SDK log works without IDFA.

This skill reads the app's ads code, fixes the startup order, walks the user through the AdMob console, and verifies on a real device.

The skill is project-agnostic. Replace every placeholder (`<bundle id>`, `<udid>`, `<privacy policy URL>`) with the project's values.

## Activation triggers

- "No ads on iOS", "ads work on Android but not iOS", "only test ads show".
- "ATT prompt never shows", "app is not listed under Tracking".
- UMP errors: `no form(s) configured`, error code 4 in the consent callback.
- `Request Error: No ad to show` / load error code 1.
- "I added my iPad as a test device but get no test ads".
- "Do I need the European regulations message if my users are not in Europe?"
- "Set up the IDFA explainer / privacy messages".
- "Add a banner" or "add native ads in a list" in Flutter: banner, keyboard and dispose order, the small template's sizes, keep-alive, a key when rows above load later, expiry and theme changes (`references/flutter.md`).
- "The iOS build fails after adding the AdMob ID to `.env`": an xcconfig cannot read `#` lines (`references/flutter.md`, "iOS app ID from `.env` through xcconfig").
- "Add an interstitial" or "ads pop up while the user reads" in Flutter: show at the transition, pace from the show callback, expire old ads (`references/flutter.md`, "Interstitial").
- "The player tapped watch ad but there is no ad", "give the reward anyway without abuse" in Flutter (`references/flutter.md`, "Rewarded: no ad to show, give it anyway?").
- "Watch a video to turn ads off for 2 hours" in Flutter (`references/flutter.md`, "Rewarded: turn interstitials off for a while").

Not for: ad placement and frequency design, low eCPM and mediation setup (use `admob-mediation-bidding`), or App Review rejections about remote config toggling ads (use `app-store-remote-config-review`). In-app purchases that remove ads: `revenuecat-iap-launch`.

## Required inputs

Read the codebase first. Ask only what it cannot answer:

1. Which platforms are live, and which build is on the test device (store, TestFlight, internal track, or a local build).
2. A screenshot of AdMob > Privacy & messaging and > Test devices, if the user has not described them.
3. Whether the iOS app is already linked to its App Store listing in AdMob (App settings).

## Artifacts read

```bash
EX=(-g '!build' -g '!.dart_tool' -g '!Pods' -g '!node_modules' -g '!*.g.dart')
rg -n "${EX[@]}" "requestConsentInfoUpdate|loadAndShowConsentFormIfRequired|canRequestAds|getPrivacyOptionsRequirementStatus|showPrivacyOptionsForm"
rg -n "${EX[@]}" "requestTrackingAuthorization|ATTrackingManager|app_tracking_transparency|NSUserTrackingUsageDescription"
rg -n "${EX[@]}" "MobileAds.*initialize|updateRequestConfiguration|testDeviceIds|testDeviceIdentifiers|ca-app-pub-3940256099942544"
rg -n "${EX[@]}" "GADApplicationIdentifier|APPLICATION_ID|SKAdNetworkItems"
```

Note with file:line:

- The startup order: UMP update, consent form, ATT, `canRequestAds`, request configuration, `MobileAds.initialize`.
- When ATT is skipped. Any condition that ties ATT to UMP success is the usual bug.
- Whether debug or profile builds swap in Google's sample ad unit IDs (`ca-app-pub-3940256099942544/...`). Those always fill, so they prove nothing about real units.
- How test device IDs reach the SDK: hardcoded, `--dart-define`, local config or remote config.
- Whether the app shows a privacy options entry point when `PrivacyOptionsRequirementStatus.required`.

## Workflow

### 1. Fix the startup order (code)

Details and Dart code: `references/flutter.md`.

- **Wait until the app is active (lifecycle `resumed`) before the UMP request and again before ATT.** iOS shows the ATT prompt only while the app is active, and the UMP form cannot present while something covers the app. In 11/2026, TestFlight's first-launch feedback tip covered a fresh install. The result was no ATT prompt and no ads for the whole session, and a relaunch fixed it. The wait-and-retry fix passed unit tests and review. It was not yet confirmed on a device as of 07/11/2026.
- **Retry a failed start when the app is resumed** (throttled, for example once a minute). Banner and native slots that load only once ads are ready never trigger a retry themselves.
- Run UMP first. Put the timeout (about 10 s) only on `requestConsentInfoUpdate`, never on the consent form: `loadAndShowConsentFormIfRequired` and `showPrivacyOptionsForm` complete only when the user dismisses the form (read in google_mobile_ads 9.2.0 source, 2026-11-30). A timeout around the whole flow leaves a slow reader with no ads for the session.
- **Start the flow after onboarding on the first launch**, not over the first onboarding page (seen on an iOS simulator, 2026-11-30: the UMP and IDFA explainer covered the intro). On later launches, start it after the first frame.
- **Ask for ATT after UMP whether UMP succeeded or failed.** Skip ATT only when the consent info update timed out, because the consent form may still appear and two prompts must not stack.
- Then `canRequestAds`. UMP still returns `true` after a "no form(s)" failure, so ads keep loading.
- Set `RequestConfiguration(testDeviceIds: ...)` **before** `MobileAds.initialize()` when the config has IDs.
- Show a privacy options entry point (a settings row) only when the requirement status is `required`.
- After `showPrivacyOptionsForm`, check `canRequestAds()` again: start the SDK if consent was just given, and drop any cached interstitial and stop new requests if it was withdrawn.
- Check existing packages before writing a native ATT channel (`app_tracking_transparency` on pub.dev). Either works, but list the trade-off.

Propose the change and wait for approval before editing.

### 2. AdMob Privacy & messaging (user does it)

Field-by-field tables: `references/admob-console.md`. Summary to give the user:

| Message | Apps | Required? | Key choice |
| --- | --- | --- | --- |
| European regulations | iOS and Android | Yes, by Google policy for EEA, UK and Switzerland traffic. Without it UMP errors on every launch | Targeting **Countries subject to GDPR**, never **Everywhere** for an app whose users are elsewhere |
| IDFA explainer | iOS only | Optional | Raises the ATT allow rate. It shows only while ATT is not determined |
| US state regulations | iOS and Android | Optional | Shown only from the privacy options entry point, not at launch |

Set the **Privacy policy URL** on each app first. The European message cannot be published without it.

When the user's audience is outside Europe, say plainly what skipping the European message costs: ads in their main market are unaffected, EEA/UK traffic gets limited or no ads, and every launch makes one failing UMP request. Recommend creating it anyway (free, about 10 minutes, removes the error, keeps policy compliance), and the IDFA explainer for the ATT allow rate.

### 2b. Link every AdMob app to Firebase (required, easy to forget)

Do it as soon as the app exists in AdMob, once for Android and once for iOS. AdMob creates no link by itself and shows no warning. Without it GA4 has no `ad_impression` and $0 ad revenue, so there is no revenue per screen and no ad revenue goal in Firebase A/B Testing. Found 2027-01-01: 7 of 9 live apps on one account had missed it. Steps: `references/admob-console.md`, section 0b.

Whenever this skill runs, open **Settings > Linked services** and check every row, not only the new app.

### 3. Test devices

- **AdMob console > Test devices, iOS**: takes the IDFA. It only matches when the user has allowed tracking for that app. Survives reinstalls.
- **Hashed ID in code** (`RequestConfiguration.testDeviceIds`): printed by the SDK as `To get test ads on this device, set: ... testDeviceIdentifiers = @[ @"<32 hex>" ]`. Works without IDFA. On iOS it was seen to change after the app was reinstalled, so reread the log after each reinstall.
- Keep hashed IDs in the app config with a remote config override (`ads_config.test_device_ids` style), not in `--dart-define`: a define only reaches builds made on that machine, never TestFlight or store builds.
- Android: the console takes the advertising ID, and the log line names the hashed ID the same way.

### 4. No fill on a new app

`No ad to show` (code 1) on real units, with test ads working on the same device, means the code path is fine. Tell the user:

- Link the iOS app to its App Store listing in AdMob after release (App settings > linked store), and verify app-ads.txt on the developer website.
- Fill grows with traffic over days. Do not change code for it.
- More users allowing ATT raises iOS fill and price (IDFA explainer helps).

### 5. Verify on a real device

Commands and log filters: `references/ios-device-debugging.md`.

- Test real ad units with a **release** build or the TestFlight build, never a debug or profile build that swaps in sample IDs.
- Read logs without sudo through Flutter's bundled `idevicesyslog`. Dart `debugPrint` output shows up as `Runner(Flutter) flutter: ...` even in release.
- `<Google>` SDK lines (including the hashed ID hint) go to the unified log. Collect them with `log collect --device-udid` (needs sudo, so the user runs it in their own Terminal) and filter with `log show`.
- Before concluding which build is installed, compare the app's container path with the one from your own install (`references/ios-device-debugging.md`). Do not tell the user their build is a developer build from `builtByDeveloper` or `containerAccessible`: both were `true` for a TestFlight install.
- Android: after adding the ads SDK or upgrading AGP, install a release build and open it once. Only R8-shrunk builds can crash at launch (`references/android-r8-workmanager.md`).
- Remove temporary diagnostics (`debugPrint`, extra defines) before committing.

### 6. App Store submission: age rating

- **Advertising: Yes** in App Store Connect > App Information > Age Ratings for any app that shows ads. Apple runs an automated analysis of the submission. In 11/2026 an app with an ad SDK answered No and was stopped before review by an automated message: "the app may include advertising but you did not select 'Yes' for the 'Advertising' content descriptor". Fix the answer, then submit again. No new build is needed.
- Never tell the user "answer No to everything". Go through each question against what the app really does:
  - Ads: Advertising is Yes.
  - Web: Unrestricted Web Access is Yes only for free browsing, such as a web view with an address bar or open navigation. Opening fixed links in an in-app browser view is a judgment call (not confirmed by Apple). Say so when you suggest No.
  - User content: user-generated content or chat is Yes only when users see other users' content.
- Google Play's content rating questionnaire asks a separate "contains ads" question. Answer it the same way.

### 7. App Store submission: privacy manifest

- A privacy manifest covers only its own bundle. Xcode merges the app's `PrivacyInfo.xcprivacy` with each SDK's manifest at archive time.
- The app's own manifest can keep `NSPrivacyTracking` false while App Privacy declares tracking for ads. The SDK's own manifest declares its data. Checked 2026-11-10 in `GoogleMobileAds` 13.12.0 (Swift Package Manager, the `PrivacyInfo.xcprivacy` in its framework): no `NSPrivacyTracking` key at all, but Device ID marked as used for tracking (Third-Party Advertising, Developer Advertising, Analytics); Coarse Location, Advertising Data and Product Interaction linked, not tracking; Other Diagnostic, Performance and Crash Data not linked. An earlier note (11/2026, version not recorded) saw `NSPrivacyTracking` true, so read the manifest of the version in use (in `Pods/`, or the package's framework under DerivedData for SPM). Do not copy those entries into the app manifest; App Privacy in App Store Connect must still list them.
- To see the merged result: Xcode > Archive > Generate Privacy Report, then compare it with App Privacy in App Store Connect. Not run during that check.
- Firebase iOS does not read `IS_ANALYTICS_ENABLED` from `GoogleService-Info.plist` (firebase-ios-sdk `docs/FirebaseOptionsPerProduct.md`, "Unread GoogleService-Info.plist fields", checked 11/2026). A `false` value there does not turn Analytics off, so it is not a reason to change the tracking declaration.

## Evidence rules

- Quote the exact error text from the device log (UMP message, load error code and message) next to each conclusion.
- Separate what the log proved from what is inferred. Example: "no `<Google>` line in idevicesyslog" does not mean "no ad request"; those lines are not in that stream.
- Console labels change. Say which ones come from Google's help pages rather than a screen the user confirmed.
- Mark policy statements (EEA requirements, supported languages) "as of the last check" and link the AdMob help page.

## Failure handling

- `sudo` through the agent's shell fails with "a terminal is required": give the user the command to run in their own Terminal, then read the output file.
- `idevicesyslog` fails with a `@loader_path` dylib error: copy the binary into `bin/` with its dylibs one level up (`references/ios-device-debugging.md`).
- zsh: `log` is a shell builtin, call `/usr/bin/log`.
- The ATT prompt still does not show after the fix: tracking is turned off system-wide (Settings > Privacy > Tracking > Allow Apps to Request to Track), or the status is already determined for this install. Reinstall to reset it.
- Android release build closes at launch with `Failed to create an instance of androidx.work.impl.WorkDatabase`, debug works: the ads SDK brings an old WorkManager whose Room rules R8 full mode (AGP 9) breaks. Add a newer `androidx.work:work-runtime` to the app module (`references/android-r8-workmanager.md`, verified 2026-11-11).
- Ads show although a remote config kill switch (`ads.enabled: false`) is published, on a fresh install only: an app that activates what the previous launch fetched (so the start never waits on the network) runs its first launch after an install on the bundled default, and that default had ads on. Seen 2026-11-28 on an Android store install (Firebase Remote Config); the second launch showed none. Before suspecting the console or API keys, read the template (`firebase remoteconfig:get`) and the installed build (`adb shell dumpsys package <app id>`: `installerPackageName`, `firstInstallTime`). Fixes: ads off until one fetch has succeeded, or wait a few seconds for the fetch on a fresh install. Which one works better is not verified
- Test ads still appear after removing the test device ID: another source still matches. Check in this order: the console IDFA (tracking allowed?), a define baked into a local build, sample ad IDs in non-release builds.

## Approval points

Ask before:

- Editing code, config or remote config values.
- Installing builds on the user's device, committing or pushing.
- Anything in the AdMob console (the user does it, the skill gives exact fields).

## Output

1. Root cause per symptom (ATT, no ads, test ads), each with the log line that proves it.
2. The code diff for the startup order and test device IDs, with tests and analyzer results.
3. The AdMob console steps the user must do, as field tables.
4. What to recheck after release (store link, app-ads.txt, fill rate).

## Acceptance checks

- [ ] ATT is requested after UMP even when UMP fails; skipped only on timeout.
- [ ] Test device IDs are applied before `MobileAds.initialize()` and come from config with a remote override, not a build define.
- [ ] A privacy options entry point appears when the requirement status is `required`.
- [ ] European regulations message published for every app, targeted to GDPR countries, privacy policy URL set per app.
- [ ] AdMob > Settings > Linked services says **Linked** for every app, Android and iOS, and GA4 shows `ad_impression` afterwards.
- [ ] IDFA explainer published for the iOS app, or the user chose to skip it.
- [ ] Device log shows no `no form(s) configured` error after the messages are live.
- [ ] Real ad units tested on a release or TestFlight build; no-fill explained, not "fixed" in code.
- [ ] Temporary diagnostics removed before commit.
- [ ] App Privacy declares tracking when the merged privacy report shows the ads SDK tracks.
- [ ] UMP and ATT wait for the app to be active, and a failed start retries on resume.
- [ ] App Store Connect age rating has Advertising set to Yes. Every other answer was checked against the app.
