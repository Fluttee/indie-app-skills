---
name: flutter-integration-test-screenshots
description: Take app screenshots for store listings or docs by driving a Flutter app with integration_test and flutter drive, when no tap tool (idb, cliclick) is installed. Covers the test setup with sample data, in-memory storage and no-op ads and notifications, navigating with GoRouter, binding.takeScreenshot, the driver file that saves PNGs, the run command, the Android surface note, that flutter drive uninstalls the app (and its data) when done, and recording a video of the run with cut marks and the app's own sound mixed in. Use when a user asks for store screenshots or a short demo video of a Flutter app, "capture each screen automatically", or when simctl launch shows a blank launch screen.
---

# Flutter screenshots with integration_test

Checked 2026-11-30 on an iOS simulator (iOS 26 era) with Flutter 3.50.1. Android was not run: its step comes from the `integration_test` package docs and is marked not verified.

Use this when the screens need sample data or a path that is hard to reach by hand, and no tap tool is installed. If you want to drive an app that already runs, see `flutter-vm-drive`.

## Setup

1. `pubspec.yaml` dev dependencies:

```yaml
dev_dependencies:
  integration_test:
    sdk: flutter
  flutter_driver:
    sdk: flutter
```

2. `test_driver/integration_test.dart` saves each screenshot as a PNG:

```dart
import 'dart:io';
import 'package:integration_test/integration_test_driver_extended.dart';

Future<void> main() => integrationDriver(
  onScreenshot: (String name, List<int> bytes, [Map<String, Object?>? args]) async {
    final file = File('<screenshots dir>/$name.png');
    await file.create(recursive: true);
    await file.writeAsBytes(bytes);
    return true;
  },
);
```

3. `integration_test/<file>.dart`:

```dart
final binding = IntegrationTestWidgetsFlutterBinding.ensureInitialized();

testWidgets('screenshots', (tester) async {
  // Pump the app with sample data on in-memory storage, and no-op
  // ads and notifications (inject them, so no prompt covers the screen).
  await tester.pumpWidget(<App with overrides>);
  await tester.pumpAndSettle();
  await binding.takeScreenshot('01-home');

  GoRouter.of(tester.element(find.byType(Scaffold).last)).go('/<path>');
  await tester.pumpAndSettle();
  await binding.takeScreenshot('02-<page>');
});
```

`GoRouter.of(tester.element(find.byType(Scaffold).last)).go(path)` jumps to a page without tapping, so every screen gets its own shot. If a page is a lazy list, use `tester.scrollUntilVisible` then `ensureVisible` (see `flutter-widget-test-gotchas`).

A first-run redirect (welcome pages, sign-in) sends every `go(path)` to the same page: the run passes and each PNG shows that page under another name (seen 2026-12-16). Start the sample data past it (its "done" flag already set in the in-memory store), and check the page before each shot:

```dart
final router = GoRouter.of(tester.element(find.byType(Scaffold).last))..go(path);
await tester.pumpAndSettle();
expect(router.state.uri.path, path);
```

For light and dark sets on an iOS simulator, run it twice with `xcrun simctl ui <device id> appearance light|dark` (the app must follow the system theme), then put the old value back. The shots have no status bar: the Flutter view does not hold it.

## Run

```bash
flutter drive --driver=test_driver/integration_test.dart \
  --target=integration_test/<file>.dart -d <device id>
```

Get the id from `flutter devices`. Use a simulator that already exists.

`flutter drive` installs the test build over the app on that device and, when done, stops and **uninstalls** it, so the data of the build that was there is gone too (`DriveService.stop` in flutter_tools, seen 2026-12-21 with Flutter 3.50.1). On a simulator someone also tests on, pass `--keep-app-running` (no uninstall; the test build stays installed) and put the usual build back after: `flutter build ios --simulator --debug`, then `xcrun simctl install <device id> build/ios/iphonesimulator/Runner.app`. Ask before running on a simulator the owner is using.

## Android (not verified)

The `integration_test` docs say Android needs `await binding.convertFlutterSurfaceToImage();` once before the first `takeScreenshot`. Not run in this check.

## Do not use simctl launch for a Flutter debug build

A debug iOS build installed and started with `xcrun simctl launch` (not through `flutter run`) stayed on the native launch screen (checked 2026-11-30). Not reproduced 2026-12-21 (Flutter 3.50.1, iOS 27 simulator): `flutter build ios --simulator --debug`, `simctl install` and `simctl launch` opened the app normally. If it hangs, use `flutter run` or `flutter drive`.

## Record a video of the run

Checked 2026-12-21 on an iOS simulator, Flutter 3.50.1.

- `framePolicy = LiveTestWidgetsFlutterBindingFramePolicy.fullyLive` and wait with `tester.binding.delayed(...)`, so every animation plays in real time. Send pointer events as device events (`binding.shouldPropagateDevicePointerEvents = true`, `handlePointerEventForSource(..., source: TestBindingEventSource.device)`): a test gesture paints a crosshair under the finger.
- Start `xcrun simctl io <device id> recordVideo --codec=h264 <file>.mp4` once the drive log prints "Connected to Flutter application", and stop it with SIGINT. Recording through the Xcode build made the simulator hang.
- The simulator writes frames only when the screen changes, so still gaps can mark where to cut. A screen with an endless animation (a pulsing button) has none, and `pumpAndSettle` never returns on it. Mark the cuts instead: insert a full-screen black `OverlayEntry` for a second in the root navigator's overlay, then find it with ffmpeg `blackdetect=d=0.5:pic_th=0.95`, measured below the status bar, which iOS draws on top. Use the first and the last black span, so a dark theme mid-run does not count.
- The recording has no sound. Have the test note when the app plays each effect (and its pitch) and set `binding.reportData = {...}`: the default `writeResponseData` of `integrationDriver` writes it to `build/integration_response_data.json`. Mix with ffmpeg: each effect `asetrate=<rate * pitch>,aresample=48000,adelay=<ms>|<ms>` (pitch by speed, as SoLoud's `scale` does), the music looped with `-stream_loop -1`, `amix=normalize=0`, then `alimiter`. Check sync by looking at frames around a merge.
- A simulator runs only debug builds, and each code path stalls the first time it runs: a merge plus a dialog opening froze for 0.5 s. Run every effect and screen of the take once before the first cut mark (a warm-up the cut leaves out), then seed the data again. Measured after: no stall over 85 ms.
- The recording runs near 60 fps: cut with `fps=60`. At 30 the motion looked choppy next to the app.
- A 9:16 clip from a taller phone recording: crop the status bar and home bar, scale the rest to 1920 high, and fill the sides with a blurred copy of the same frame, so a bottom tab bar stays in frame.

## Traps in the captures and the repo

Checked 2026-12-26.

- A test gesture still down paints a crosshair in the capture. Shoot after `up()`, or send device events (see the video section)
- An iOS build for the captures can move versions in the two tracked `Package.resolved` files. Check `git status`, and put them back if the change is not wanted
- A `captures/` line in `.gitignore` hides that folder at any depth: run `git check-ignore -v <file>` before trusting that the raw images are committed

## Keep it reproducible

Commit the integration test, the sample data and a README with the exact command, next to the screenshots, so they can be taken again after a UI change.
