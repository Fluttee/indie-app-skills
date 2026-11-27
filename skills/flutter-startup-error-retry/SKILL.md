---
name: flutter-startup-error-retry
description: Show a small "Couldn't start" screen with a Try again button when a Flutter app's start-up (config, Supabase or Firebase init, first network call) throws, instead of a blank or frozen splash, and retry the whole start-up safely with Riverpod. Covers running runApp twice, keying the ProviderScope so the retry does not throw, idempotent SDK init, and the saved locale on the error screen. Use when a user reports "the app is stuck on the splash offline", "white screen on first launch", or asks for a start-up error screen.
---

# Start-up error screen with Try again

Checked 2026-11-27 with Flutter 3.38, flutter_riverpod 3 and supabase_flutter 2 (widget tests; the offline launch was not tried on a device).

## Shape

```dart
Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  await _start();
}

Future<void> _start() async {
  final locale = await _savedLocale(); // never throws: null on error
  try {
    final config = await loadAppConfig();
    await initServices(config);
  } on Object catch (_) {
    runApp(ProviderScope(
      key: const ValueKey('startup-error'),
      child: StartupErrorApp(onRetry: _start, locale: locale),
    ));
    return;
  }
  runApp(ProviderScope(
    key: const ValueKey('app'),
    overrides: [/* ... */],
    child: const MyApp(),
  ));
}
```

## The rules that matter

- **Key each `ProviderScope`.** `runApp` again with an unkeyed `ProviderScope` whose `overrides` changed updates the old scope in place, and Riverpod throws because overrides cannot be added or removed. A different `key` makes Flutter build a new scope.
- The error app needs its own `ProviderScope` too when the project uses the riverpod_lint `missing_provider_scope` rule.
- **Make init idempotent.** The retry runs the whole start-up again. `Supabase.initialize` skips when already initialized; guard `Firebase.initializeApp` (`Firebase.apps.isEmpty`) and any global hook (`FlutterError.onError`, a crash reporter) with an "installed" flag.
- The error screen is its own `MaterialApp` with the app theme and the localization delegates (move the delegate list to a shared file so `main.dart` and the error app use the same one), and the saved locale, read in a way that cannot throw.
- Text: a 1 to 3 word title and one short line ("Check your connection and try again."). No error details: they are for logs, not users.
- The button disables while retrying and re-enables only `if (mounted)`: a successful retry replaces the whole tree.

## Test

- Widget test the error app: tap Try again, `onRetry` runs once, the button is disabled until it returns.
- Test `runApp` twice is not possible in one widget test; the keyed scopes are covered by reading the code and one manual offline launch.
