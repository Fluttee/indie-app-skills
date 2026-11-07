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
  privacyOptionsRequired =
      await ConsentInformation.instance.getPrivacyOptionsRequirementStatus() ==
          PrivacyOptionsRequirementStatus.required;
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
