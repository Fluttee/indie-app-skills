# Flutter (google_mobile_ads): startup order, test devices, tests

## Startup order

```dart
Future<void> initialize() async {
  _lifecycleListener ??= AppLifecycleListener(onResume: _handleAppResumed);
  await _waitUntilAppIsActive();
  final consent = await _requestConsent(); // UMP update + loadAndShowConsentFormIfRequired, 10 s timeout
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

The bug this replaces:

```dart
if (consent == ConsentResult.completed) {
  await requestTrackingAuthorizationIfNeeded(); // never runs while UMP errors
}
```

ATT options: the `app_tracking_transparency` package, or a small method channel calling `ATTrackingManager.requestTrackingAuthorization` when the status is `.notDetermined`. Both need `NSUserTrackingUsageDescription` in `Info.plist`. The request only shows when the app is active. Calling it after the first frame is not enough, because an overlay (a TestFlight tip, a call) can make the app inactive later, so wait for `resumed` as above.

## Privacy options entry point

Show a settings row (for example "Privacy options") only when `privacyOptionsRequired` is true, and call `ConsentForm.showPrivacyOptionsForm`. Users in the EEA need it to change consent, and the US state message only appears from it.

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
- An xcconfig has no `#` comments, and a `#` line in `.env` breaks the iOS build. Keep `.env` to `KEY=value` lines. Put the comments in `.env.example`, and say there that the copy must drop them.
- Values have no quotes, because Xcode keeps the quotes as part of the value.
- To fall back to Google's sample app ID when the key is missing or empty, use `GAD_APP_ID = $(ADMOB_IOS_APP_ID:default=ca-app-pub-3940256099942544~1458002511)`.
- `Debug.xcconfig` sets the sample ID with no include, so a debug build never shows a real ad, whatever `.env` holds.
- When `.env` must keep its `#` comments (shared with other config), put only the app ID in a separate optional file, `ios/Flutter/<name>.xcconfig` with one line `ADMOB_IOS_APP_ID=...`, and `#include? "<name>.xcconfig"` it from `Release.xcconfig` (checked 2026-11-30: a `#` line in an included file fails with "isn't a valid build setting assignment").
- **Profile builds use `Release.xcconfig`** in Flutter's iOS template (the Runner's Profile `baseConfigurationReference`, read in `project.pbxproj` 2026-11-30). With a real app ID there, a profile build runs the real app ID while Dart's `kReleaseMode` is false and picks sample units. Google's sample units serve test ads under any app ID, so this is harmless; add a `Profile.xcconfig` with the sample ID only if the two must match.
- **Android, reading `.env` in Gradle with `java.util.Properties`:** it keeps quotes, while `flutter_dotenv` strips them. A quoted `KEY="ca-app-pub-..."` then fails the app ID check in Gradle only, and the manifest and Dart disagree. Strip surrounding quotes in Gradle (`removeSurrounding("\"")`).

## Banner (anchored, under a screen's content)

Checked 2026-11-10 in code and widget tests, the keyboard part changed 2026-11-11. Not seen on a device yet.

- **Keyboard (banner under an input that rises with it):** keep the banner at the bottom, under the keyboard, and move only the input up (`flutter-floating-bottom-dock`).
  - Disposing it while the keyboard is open and loading a new one after it closes leaves the slot empty while the new one loads, then the dock grows and pushes the input up.
  - Do not hide it with `Offstage` or `Visibility`: the ad keeps refreshing and counting views nobody saw.
  - Turn auto-refresh off for that unit in AdMob, so a covered banner does not refresh.
  - Not verified: an AdMob policy line on the keyboard covering a banner. None was found; the placement rules found are about ads covering content or sitting near controls.
- **Dispose order:** set the field to null in `setState`, then call `banner.dispose()` in `addPostFrameCallback`. The platform view leaves first, then the ad behind it.
- **No fill:** a banner that did not fill is asked for again when the app resumes, at most once a minute.
- **In `Scaffold.bottomNavigationBar` (checked 2026-11-11 in a widget test):** the bar gets the screen's full height as its max, so a `Center` around the `AdWidget` stretches the bar over the whole screen. Wrap it in `Column(mainAxisSize: MainAxisSize.min)`, with a `SafeArea(top: false)` so it sits above the system bar. Show nothing (`SizedBox.shrink`) until one fills.
- **One kind of ad per screen from remote config:** a per-screen value such as `"banner"`, `"native"` or `"off"` (unknown values fall back to the build's) keeps a screen from showing both. Picking among placements already in the reviewed build is tuning; a global `enabled` stays off-only (`app-store-remote-config-review`).

## Rewarded: turn interstitials off for a while

Checked 2026-11-30 in widget tests and on an Android release build with sample units.

- The reward only turns interstitials off (banners and native ads stay), for a server-set time (for example 2 hours). Save the end time on the device.
- Ignore a saved end more than the longest grant (for example 24 hours) ahead: the clock was moved back.
- Offer it in two places: a settings row (`Turn off full-screen ads`, then an "off until <time>" row while it runs), and a dialog after an interstitial closes, at most once per local calendar day. Preload the rewarded ad in the interstitial's show callback when the offer will follow, so it is ready when the user taps.
- Show a non-dismissable progress dialog while it loads, built as a `DialogRoute` and removed with `navigator.removeRoute`, so it goes even if the result comes before its first frame and even if another route is on top.
- Result text: earned (with the end time), closed early ("watch to the end"), unavailable (offline or no fill). Grant only in `onUserEarnedReward`.
- The first-day rule, the cooldown and the ad-free time make the interstitial and the offer hard to see on a test phone. Add a dev tools action that clears them (see `flutter-dev-tools-page`). The pacing model's `copyWith` usually cannot set a field to null, so build a new pacing value. Verified 2026-11-30 on Android with a profile build: the action, then a 20 s visit with a touch, then Back showed the test interstitial and then the offer.

## Native ads in a scrolling list (`NativeTemplateStyle`)

Checked 2026-11-10, `google_mobile_ads` 9.2.0. The sizes are read from the plugin's template layouts. Not measured on a device yet.

**Small template sizes:**
- Android draws a 4:1 row, and Google asks for at least 90 tall: `max(90, width / 4)`.
- iOS stacks labels and the button at fixed sizes, about 103 tall at any width.
  - Its square image takes up to a quarter of the width, and a wider ad crops it, which the native ads policy forbids.
  - Cap the iOS width at about 410.

**Layout:**
- Keep the slot's height while it loads, so rows below do not jump under a finger.
- Collapse the slot when nothing fills.

**Lifecycle:**
- Keep each slot alive as the list scrolls (`AutomaticKeepAliveClientMixin`). Otherwise every scroll back requests a new ad.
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
