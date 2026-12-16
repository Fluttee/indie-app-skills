---
name: flutter-integration-test-screenshots
description: Take app screenshots for store listings or docs by driving a Flutter app with integration_test and flutter drive, when no tap tool (idb, cliclick) is installed. Covers the test setup with sample data, in-memory storage and no-op ads and notifications, navigating with GoRouter, binding.takeScreenshot, the driver file that saves PNGs, the run command, the Android surface note, and why a debug build launched with simctl shows only the native launch screen. Use when a user asks for store screenshots of a Flutter app, "capture each screen automatically", or when simctl launch shows a blank launch screen.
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

## Android (not verified)

The `integration_test` docs say Android needs `await binding.convertFlutterSurfaceToImage();` once before the first `takeScreenshot`. Not run in this check.

## Do not use simctl launch for a Flutter debug build

A debug iOS build installed and started with `xcrun simctl launch` (not through `flutter run`) stays on the native launch screen (checked 2026-11-30). Use `flutter run` or `flutter drive` to see the Flutter UI.

## Keep it reproducible

Commit the integration test, the sample data and a README with the exact command, next to the screenshots, so they can be taken again after a UI change.
