# Flutter (google_mobile_ads): startup order, test devices, tests

## Startup order

```dart
Future<void> initialize() async {
  _lifecycleListener ??= AppLifecycleListener(onResume: _handleAppResumed);
  await _waitUntilAppIsActive();
  final consent = await _requestConsent(); // 10 s timeout on the info update only, none on the form
  if (consent == ConsentResult.timedOut) {
    // The form may still appear later; do not stack ATT on top of it.
    return markUnavailable();
  }
  // Read it here, before canRequestAds: when consent does not allow ads the
  // flow stops below, and without this the user gets no row to change it.
  privacyOptionsRequired =
      await ConsentInformation.instance.getPrivacyOptionsRequirementStatus() ==
          PrivacyOptionsRequirementStatus.required;
  // Something may have covered the app while UMP was running.
  await _waitUntilAppIsActive();
  // Ask for ATT even when UMP failed (for example no privacy message is
  // set up in AdMob): otherwise iOS never shows the prompt.
  await requestTrackingAuthorizationIfNeeded(); // iOS only, no-op when determined
  if (!await ConsentInformation.instance.canRequestAds()) {
    return markUnavailable();
  }
  if (config.testDeviceIds.isNotEmpty) {
    await MobileAds.instance.updateRequestConfiguration(
      RequestConfiguration(testDeviceIds: config.testDeviceIds),
    );
  }
  await MobileAds.instance.initialize();
}
```

Waiting for the app to be active, and retrying on resume:

```dart
Future<void> _waitUntilAppIsActive() {
  final state = WidgetsBinding.instance.lifecycleState;
  if (state == null || state == AppLifecycleState.resumed) {
    return Future.value();
  }
  return (_appActive ??= Completer<void>()).future;
}

void _handleAppResumed() {
  final appActive = _appActive;
  _appActive = null;
  appActive?.complete();
  // Slots load only once ads are ready, so a failed start retries here.
  unawaited(retryInitializationIfUnavailable(throttled: true));
}
```

In `dispose()`, dispose the listener and complete `_appActive` so a waiting start can finish. Test it with `tester.binding.handleAppLifecycleStateChanged(AppLifecycleState.inactive)` before `initialize()`, then expect no UMP call until the state is `resumed`.

Timeout on the info update only (checked 2026-11-30, google_mobile_ads 9.2.0). The plugin's form calls complete when the form is dismissed, so a timeout around them cuts off a user who reads longer:

```dart
Future<ConsentResult> _requestConsent() async {
  final done = Completer<bool>();
  ConsentInformation.instance.requestConsentInfoUpdate(
    ConsentRequestParameters(),
    () => done.complete(true),
    (error) => done.complete(false),
  );
  final updated = await done.future
      .timeout(const Duration(seconds: 10), onTimeout: () => false);
  if (!updated) { /* timed out or failed: see the ATT rule above */ }
  // No timeout here: it returns when the user closes the form.
  await ConsentForm.loadAndShowConsentFormIfRequired((error) {});
  ...
}
```

Placement: on the first launch, call `initialize()` when onboarding ends, not at startup. Later launches: after the first frame.

The bug this replaces:

```dart
if (consent == ConsentResult.completed) {
  await requestTrackingAuthorizationIfNeeded(); // never runs while UMP errors
}
```

ATT options: the `app_tracking_transparency` package, or a small method channel calling `ATTrackingManager.requestTrackingAuthorization` when the status is `.notDetermined`. Both need `NSUserTrackingUsageDescription` in `Info.plist`. The request only shows when the app is active. Calling it after the first frame is not enough, because an overlay (a TestFlight tip, a call) can make the app inactive later, so wait for `resumed` as above.

## Privacy options entry point

Show a settings row (for example "Privacy options") only when `privacyOptionsRequired` is true, and call `ConsentForm.showPrivacyOptionsForm`. Users in the EEA need it to change consent, and the US state message only appears from it.

After `showPrivacyOptionsForm` completes, read `canRequestAds()` again. When it is now true, start the SDK. When it is false, dispose any cached interstitial and stop requesting.

## Test device IDs from config

Keep them in the app config next to the ad unit IDs, with a remote override:

```json
"ads_config": {
  "test_device_ids": []
}
```

- Parse: accept a list, trim each string, drop empty and non-string items, dedupe.
- Remote override replaces the whole list. `[]` clears it. A missing key or `null` keeps the local list. A list where every item is invalid (for example `[42]`) is treated as invalid and keeps the local list, so a typo cannot wipe it.
- Applies on the next launch when remote config is read once at startup.
- Do not use `--dart-define` for this: only builds made on that machine get it.

Remote config value (partial JSON, only the keys present override):

```json
{"test_device_ids": ["<32-hex hash from the SDK log>"]}
```

## iOS app ID from `.env` through xcconfig

Checked 2026-11-10, Flutter 3.47.7. The simulator Debug build was verified. The Release fallback is read from the Xcode docs and not built yet.

- `ios/Flutter/Release.xcconfig` can read the app's `.env` as build settings, using `#include? "../../.env"` (`?` means the file may be missing). Then `Info.plist` uses `<key>GADApplicationIdentifier</key><string>$(GAD_APP_ID)</string>`.
- An xcconfig has no `#` comments, and a `#` line in `.env` breaks the iOS build. With Flutter 3.50.4 and the Runner scheme's prepare pre-action, the error misleads: "Missing Flutter build settings. Run flutter build ios --config-only", and `--config-only` does not fix it; removing the `#` lines does (checked 2026-12-24). Keep `.env` to `KEY=value` lines. Put the comments in `.env.example`, and say there that the copy must drop them.
- Values have no quotes, because Xcode keeps the quotes as part of the value.
- To fall back to Google's sample app ID when the key is missing or empty, use `GAD_APP_ID = $(ADMOB_IOS_APP_ID:default=ca-app-pub-3940256099942544~1458002511)`.
- `Debug.xcconfig` sets the sample ID with no include, so a debug build never shows a real ad, whatever `.env` holds.
- When `.env` must keep its `#` comments (shared with other config), put only the app ID in a separate optional file, `ios/Flutter/<name>.xcconfig` with one line `ADMOB_IOS_APP_ID=...`, and `#include? "<name>.xcconfig"` it from `Release.xcconfig` (checked 2026-11-30: a `#` line in an included file fails with "isn't a valid build setting assignment").
- **Profile builds use `Release.xcconfig`** in Flutter's iOS template (the Runner's Profile `baseConfigurationReference`, read in `project.pbxproj` 2026-11-30). With a real app ID there, a profile build runs the real app ID while Dart's `kReleaseMode` is false and picks sample units. Give Profile the sample ID with a conditional line under the default one, no new file or `project.pbxproj` edit: `GAD_APP_ID[config=Profile] = ca-app-pub-3940256099942544~1458002511`. Checked 2026-11-30, Xcode 27.1, with a real-looking ID in the included file: `xcodebuild -project ios/Runner.xcodeproj -target Runner -configuration <Debug|Release|Profile> -showBuildSettings | rg GAD_APP_ID` gave the sample ID for Debug and Profile and the real one for Release.
- **Android, reading `.env` in Gradle with `java.util.Properties`:** it keeps quotes, while `flutter_dotenv` strips them. A quoted `KEY="ca-app-pub-..."` then fails the app ID check in Gradle only, and the manifest and Dart disagree. Strip surrounding quotes in Gradle (`removeSurrounding("\"")`).

## Banner (anchored, under a screen's content)

Checked 2026-11-10 in code and widget tests, the keyboard part changed 2026-11-11. Not seen on a device yet.

- **Keyboard (banner under an input that rises with it):** keep the banner at the bottom, under the keyboard, and move only the input up (`flutter-floating-bottom-dock`).
  - Disposing it while the keyboard is open and loading a new one after it closes leaves the slot empty while the new one loads, then the dock grows and pushes the input up.
  - Do not hide it with `Offstage` or `Visibility`: the ad keeps refreshing and counting views nobody saw.
  - Turn auto-refresh off for that unit in AdMob, so a covered banner does not refresh.
  - Not verified: an AdMob policy line on the keyboard covering a banner. None was found; the placement rules found are about ads covering content or sitting near controls.
- **Size: full-width anchored adaptive instead of fixed 320x50** (checked 2026-12-25 in google_mobile_ads 9.1.0 source, widget tests and an iOS simulator; the revenue effect is not measured yet).
  - `getCurrentOrientationAnchoredAdaptiveBannerAdSize(width)` stays low (about 68 px on a 440 px wide phone). It is deprecated in favor of `getLargeAnchoredAdaptiveBannerAdSize`, which can be 150 px tall, a lot under content the user works on.
  - In 9.1.0 the "large" flag is not sent with the ad: both native codecs rebuild the size with `isLarge = false`, so the Flutter box and the ad can differ in height. Recheck in newer versions.
  - The height grows with the width (about width x 50 / 320 on phones), so full width can look big on a wide phone. Asking for `min(width, 360)` and centering it keeps the banner about 56 px tall everywhere (seen 2026-12-26 on an iOS simulator and an Android phone).
  - Fall back to `AdSize.banner` when the size is null. Check again that ads are still allowed after the `await`.
  - Put the `SafeArea` outside the `LayoutBuilder` that measures the width. Inside, a side cutout squeezes the ad below the width it was loaded for.
  - Reserve the last banner's height while the next one loads, so the content does not jump.
- **Automatic refresh** is set per banner ad unit in AdMob (Advanced settings): Google optimized (the one Google recommends), 30 to 150 s, or off. The plugin follows it (AdMob help, read 2026-12-25).
- **"Many impressions, low eCPM":** split revenue by ad format before changing anything. In GA4, Explore with `Ad format` and `Total ad revenue` does it. Banners and native ads usually bring most impressions at a low price and pull the average down, so judge a change by ad revenue per daily user, not by eCPM.
- **Dispose order (also when replacing a banner):** set the field to null in `setState`, then call `banner.dispose()` in `addPostFrameCallback`. The platform view leaves first, then the ad behind it.
- **No fill:** a banner that did not fill is asked for again when the app resumes, at most once a minute.
- **In `Scaffold.bottomNavigationBar` (checked 2026-11-11 in a widget test):** the bar gets the screen's full height as its max, so a `Center` around the `AdWidget` stretches the bar over the whole screen. Wrap it in `Column(mainAxisSize: MainAxisSize.min)`, with a `SafeArea(top: false)` so it sits above the system bar. Show nothing (`SizedBox.shrink`) until one fills.
- **One kind of ad per screen from remote config:** a per-screen value such as `"banner"`, `"native"` or `"off"` (unknown values fall back to the build's) keeps a screen from showing both. Picking among placements already in the reviewed build is tuning; a global `enabled` stays off-only (`app-store-remote-config-review`).
- **In a lazy `ListView`:** add `AutomaticKeepAliveClientMixin`, so scrolling away and back does not dispose the banner and request a new one.
- **`bottomNavigationBar` with no ad (checked 2026-11-30):** keep the bottom safe-area height. The Scaffold removes the body's bottom padding when a bottom bar exists, so a bar of height 0 puts the content under the system bar. Use a `SizedBox` of that height instead of `SizedBox.shrink` above.

## Interstitial (paced)

Checked 2026-11-30, `google_mobile_ads` 9.2.0, in code and tests. Policy lines are our reading, check Google's current policy.

- **Show at the transition**, together with the navigation to the result page, not on a delay after that page appears. An ad that pops up while the user reads or taps risks accidental clicks. Skip the very first natural break (for example the first finished test).
- **Pace from the show callback:** start the cooldown in `onAdShowedFullScreenContent`, not before `show()`, so a failed show does not spend it.
- **Expiry:** Google says a loaded interstitial expires after one hour. Record the load time and drop one older than about 55 minutes (the margin is our choice), then load a new one.
- Load the next one in `onAdDismissedFullScreenContent`.
- **On leaving a screen** (checked 2026-11-30 in widget tests): trigger from `PopScope.onPopInvokedWithResult` when `didPop`, after a minimum visit (for example 20 s) and at least one touch (`Listener.onPointerDown`). Capture the controller and the root navigator before the screen is gone, and show any follow-up dialog on the root navigator.
  - A back button that falls back to `go(<route>)` when nothing can pop (a deep link opened the screen) fires no pop. Have it dispatch a `Notification` subclass before the `go`, and listen for it in the exit scope with `NotificationListener`. Then start the ad in a post-frame callback: the `go` removes the page in the next frame, and a dialog pushed above that page (the offer after the ad) is removed with it.
  - Not from `dispose()`: a redirect (sign-out, expired session) also disposes the screen, and the ad would cover the sign-in page. A pop refused as too short is also checked again there a transition later, past the minimum.
  - Checked 2026-11-30 in widget tests, Flutter 3.50.1, go_router: the fallback Back shows the ad and the offer; a programmatic `go` away shows none.
- **Back on the home screen after a game with several routes** (checked 2027-01-01 in widget tests, go_router 18.2.1): one listener on `router.routerDelegate` instead of a scope around each screen. It fires on push, pop, `go` and `pushReplacement`, and `currentConfiguration.matches` is the stack. Treat a game route anywhere in the stack as playing, and the ad moment as home on top again after that. Moving to the next level, the map or a result list then never counts, with no code on those screens. Dialogs are not in `matches`.
- **No sample id in a release:** let an empty interstitial unit id mean no interstitial. A sample banner is small, a sample full-screen ad covers a real user's screen.
- **Before the first one ships, search the store listings (every language), the website and the in-app Remove ads text** for promises such as "no pop-up ads" or "no ads between games", and change them before the release that shows it.
- **No first-day ads:** record the first time ads ran, and skip interstitials for the first 24 hours.
- **Preload only when one may show now** (first day, cooldown and ad-free time all past): a loaded ad expires within the hour, and an ad-free time is longer. So with these rules, do not reload on dismiss (a cooldown follows). Preload when ads start and when a screen with an exit ad opens, which leaves the minimum visit for the load. If the show finds none loaded, preload then for the next exit. Checked 2026-11-30 in widget tests by counting preloads on a fake adapter.
- **Server settings read offline:** a `FutureProvider` that catches the error and returns the defaults caches them for the whole process, so a server switch-off never arrives in that session. Return null instead, run on the defaults, and read again (`ref.invalidate`, then `.future`) when the app resumes or the SDK becomes ready. Checked 2026-11-30, Riverpod 3, widget test.
- **Save the pacing one write at a time:** a store that writes several keys (SharedPreferences) can interleave two quick saves, such as the interstitial's show time and then the offer time. Chain them: `_saving = _saving.then((_) => store.save(pacing))`, with a store whose `save` never throws.
- **One full-screen ad at a time:** keep a `fullScreenShowing` flag in the adapter, checked before `show()` and again after every `await` (a rewarded load can take 30 s, and an interstitial may open meanwhile).

## Rewarded: continue after a loss

Checked in widget tests 2026-12-22, not on a device with real ads yet.

- **Block the screen while the ad loads.** A sheet that closes before `showRewarded()` leaves the page usable for as long as the load takes (up to its timeout). A tap there can change the state and open a second sheet over the first. Push a `DialogRoute` with a spinner (`barrierDismissible: false`, `PopScope(canPop: false)`), then in `finally` call `removeRoute` if it is still active. The load needs a timeout, or the user is stuck.
- **An earned reward survives every way out:** a canceled pick, another board or level, the page closed during the ad. Keep a pending flag until it is used, and turn it into a stock item on exit. A flag in memory only is lost when the app is killed.
- **Closed early and unavailable are different.** Only unavailable (offline, no fill) should open a way on without an ad.
- **Test with a fake whose answer is a `Completer`.** One that answers at once never shows the bugs of the loading time.

## Rewarded: the player tapped and got nothing

Checked 2026-12-31, `google_mobile_ads` 9.3.0, plugin source and unit tests on a fake ad. A low match rate (no fill) is the network's side; these are the app's. Compare `ad_impression` or AdMob impressions, the SDK's automatic `ad_reward` and the app's own reward event: `ad_reward` above the app's own means rewards were lost in the app.

- **A reward can follow the dismiss.** Do not settle on `onAdDismissedFullScreenContent` alone: wait about 1 s for `onUserEarnedReward` first. Do not `dispose()` before that: the Dart side forgets the ad and drops later events. That this order happens on real devices is inferred from the count gap, not seen.
- **A tap while the SDK starts must wait for the start**, not answer "no ad". That includes a start that ended early on slow consent: wait for the status to change.
- **Reload after no fill** a few times with growing delays (30 s, 1 min, 2 min), then again on a tap or when the app resumes. A preload that fails once and never retries leaves every later tap waiting for a cold load.
- **A tap that joins a load begun earlier** (maybe offline) gets one more request if that load fails.
- **Expired or failed to show:** drop a loaded ad after about 55 min, and replace one that fails to show with one fresh ad.
- **Cap the player's wait** (15 s here, start included), but let the load go on: a late ad serves the next tap.
- Put this in a plain Dart class that takes a `load` function, so tests need no SDK.

## Rewarded: no ad to show, give it anyway?

Checked 2027-01-01, `google_mobile_ads` 9.3.0. The design below was reviewed and covered by unit and widget tests; its effect on ad revenue is not measured yet.

- **Give the reward on unavailable, with a daily limit.** The app cannot tell no fill from a player who turns the network off or blocks the ad server, so the limit is the guard, not the reason. A small number (3 a day, shared by all placements) set by remote config, 0 to switch it off. Never on closed early.
- **Count it so it cannot be reset:** in a store that "Reset settings" does not clear, date and count in one key (one write), a new count only when today is later than the saved date (a clock set back gives nothing), and no reward when the write fails. Treat a saved date that does not parse as none, or it can block rewards for good. Not stopped offline: each day the clock is set ahead gives a new count (then none until that day passes), and so does a reinstall.
- **Do not say or log that an ad was watched.** Use a separate event for the free reward. AdMob's policy pages read that day neither forbid nor allow this case.
- **Log why there was no ad.** `LoadAdError.code` differs per SDK, so map it with the platform: Android 0 internal, 1 invalid request, 2 network, 3 no fill, 9 mediation no fill; iOS 0 invalid request, 1 no fill, 2 network, 3 server error, 5 timeout, 11 internal. Code 1 is no fill on iOS only. Add your own reasons for SDK not started, still loading at the timeout, and failed to show.
- **Watch after release:** rewarded divided by tapped. If it drops clearly against the version before, lower the limit.

## Rewarded: turn interstitials off for a while

Checked 2026-11-30 in widget tests and on an Android release build with sample units.

- The reward only turns interstitials off (banners and native ads stay), for a server-set time (for example 2 hours). Save the end time on the device.
- Ignore a saved end more than the longest grant (for example 24 hours) ahead: the clock was moved back.
- Offer it in two places: a settings row (`Turn off full-screen ads`, then an "off until <time>" row while it runs), and a dialog after an interstitial closes, at most once per local calendar day. Preload the rewarded ad in the interstitial's show callback when the offer will follow, so it is ready when the user taps.
- Show a non-dismissable progress dialog while it loads, built as a `DialogRoute` and removed with `navigator.removeRoute`, so it goes even if the result comes before its first frame and even if another route is on top.
- Result text: earned (with the end time), closed early ("watch to the end"), unavailable (offline or no fill). Grant only in `onUserEarnedReward`.
- The first-day rule, the cooldown and the ad-free time make the interstitial and the offer hard to see on a test phone. Add a dev tools action that clears them (see `flutter-dev-tools-page`). The pacing model's `copyWith` usually cannot set a field to null, so build a new pacing value. Verified 2026-11-30 on Android with a profile build: the action, then a 20 s visit with a touch, then Back showed the test interstitial and then the offer.

## Ads behind an interface, ids and app ids

Checked 2026-11-30.

- Put ads behind a small interface (`<AdService>`: initialize, banner, show interstitial) with a no-op implementation, and inject it. Widget tests use the no-op and never touch the plugin channels.
- **Unit ids** come from `--dart-define=<NAME>=...`. Fall back to Google's test unit ids only when `!kReleaseMode`; a release build with no define gets no ads rather than test ads.
- **Android app id:** a Gradle manifest placeholder (`manifestPlaceholders["<name>"]`) read from a project property. Set it with `-P<name>=...` or the env `ORG_GRADLE_PROJECT_<name>`. Default to Google's test app id.
- **iOS app id:** an untracked xcconfig pulled in with `#include? "<file>.xcconfig"`, read in `Info.plist` as `$(<NAME>)`, defaulting to Google's test app id (see the `.env` section above).
- Not verified: a guard that fails a release build still using the test app id (suggested in review, not implemented).

## Native ads in a scrolling list (`NativeTemplateStyle`)

Checked 2026-11-10, `google_mobile_ads` 9.2.0. The sizes are read from the plugin's template layouts. Not measured on a device yet.

**Small template sizes:**
- Android draws a 4:1 row, and Google asks for at least 90 tall: `max(90, width / 4)`.
- iOS stacks labels and the button at fixed sizes, about 103 tall at any width.
  - Its square image takes up to a quarter of the width, and a wider ad crops it, which the native ads policy forbids.
  - Cap the iOS width at about 410.

**Small template on iOS, dark outline and pointed button** (seen and fixed on iPhone and iPad simulators with test ads, 2026-12-25, `google_mobile_ads` 9.3.0; not checked on a real device):
- `GADTTemplateView.m` draws a hard-coded dark 1pt border around the ad, and `NativeTemplateStyle` has no option for it. Cut it off: put the `AdWidget` in an `OverflowBox` 1.5 larger on each side, inside a card with `clipBehavior: Clip.antiAlias`. With exactly 1, a faint line stayed at the bottom from rounding to whole pixels.
- The template's real height is about 102.7. A 103 tall slot shows a line under the ad: use 102.5, less the part cut off.
- `cornerRadius` also rounds the button, about 31 tall. A larger radius (24) turns its ends into points: pass 15 on iOS and let the card round the outside.
- Android needs none of this: keep its size and radius as they are.

**Layout:**
- Keep the slot's height while it loads, so rows below do not jump under a finger.
- Collapse the slot when nothing fills.

**Lifecycle:**
- Keep each slot alive as the list scrolls (`AutomaticKeepAliveClientMixin`). Otherwise every scroll back requests a new ad.
- Give the slot a key (`ValueKey('<screen>-native-ad')`) when list children above it appear later (cards shown once their data loads). `ListView(children: ...)` matches unkeyed children by index, so the slot's state is thrown away and a second ad is loaded. Keep-alive does not help here. Checked 2026-12-13 in a widget test: 2 loads without the key, 1 with it.
- Native ads do not refresh themselves, and a view of an ad loaded about an hour earlier may not count. On resume, replace an ad older than that, and keep the old one on screen until the new one fills.
- Give each ad its own `GlobalKey` and `AdWidget`, or you get "This AdWidget is already in the Widget tree".
- Guard loads with a generation counter, and dispose a stale or late ad.

**Theme:**
- The template's colors are fixed at load, so a theme change needs a new ad.
- Take the colors from the target theme (the light or dark palette), not from `Theme.of(context)`. During `AnimatedTheme`'s fade, `Theme.of` returns lerped colors every frame, and each frame would load a new ad.

## Sample ad IDs in non-release builds

Many apps swap in Google's sample units when `!kReleaseMode`. Those always fill, so a profile build showing ads proves nothing about the real units. Test real units with `flutter build ios --release` or TestFlight.

## Tests

Fake the plugin channels. Their codecs are not exported, so import them from `src/` (the test may need fixing when the plugin is upgraded):

```dart
// The plugin channel codecs are not exported; the test needs them to fake
// the Mobile Ads SDK and UMP.
import 'package:google_mobile_ads/src/ad_instance_manager.dart';
import 'package:google_mobile_ads/src/ump/user_messaging_codec.dart';

final umpChannel = MethodChannel(
  'plugins.flutter.io/google_mobile_ads/ump',
  StandardMethodCodec(UserMessagingCodec()),
);
final mobileAdsChannel = MethodChannel(
  'plugins.flutter.io/google_mobile_ads',
  StandardMethodCodec(AdMessageCodec()),
);
```

Cases worth covering:

- UMP completes: calls are `[ump, ATT]`.
- UMP fails with `PlatformException(code: '4')`: still `[ump, ATT]`.
- UMP never answers: only `[ump]` after the timeout. Use `testWidgets` and `tester.pump(Duration(seconds: 11))` instead of adding `fake_async`. Reset `debugDefaultTargetPlatformOverride` inside the test body, because `testWidgets` checks debug variables before `tearDown` runs.
- With test device IDs: `MobileAds#updateRequestConfiguration` comes before `MobileAds#initialize` and carries the IDs. Throw from `MobileAds#initialize` in the fake to end the flow there.
- Without IDs: no `updateRequestConfiguration` call.
- The plugin sends its own `_init` call on the Mobile Ads channel: record only `MobileAds#` methods.
- `addTearDown(service.dispose)` in each test.
- `flutter test` runs with `defaultTargetPlatform == android`, so a provider that picks the real ads adapter on Android and iOS creates it in every widget test. Override it in the shared test harness with the no-op, and give ads tests a fake that starts at once and fills with plain boxes.
- A test that needs a touch before leaving a screen: `startGesture` then `cancel()`. A tap can land on a link and navigate away (seen 2026-11-30).
- Time-based rules (an ad an hour old, a retry at most once a minute): read the time through `clock.now()` from `package:clock`, not `DateTime.now()`. Inside `testWidgets`, `clock` follows the fake time, so `tester.pump(const Duration(hours: 1))` moves it with no `withClock` (verified 2026-11-10).
