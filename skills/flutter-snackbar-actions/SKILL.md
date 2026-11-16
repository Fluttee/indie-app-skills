---
name: flutter-snackbar-actions
description: SnackBar actions that navigate in Flutter, and how to widget test them. Covers the stale context when the SnackBar outlives the screen that showed it, how many frames to pump before a SnackBar action can be tapped, and why one `pump(duration)` does not finish a route animation. Use when a SnackBar has an action like "Retry", "Undo" or "Open settings", when a widget test cannot tap a SnackBar action, or when a test does not find a pushed screen.
---

# Flutter SnackBar actions

Checked 2026-11-16 with Flutter 3.50.0 in widget tests. On an Android 13 phone, the action opened its screen once (without popping the screen first).

## 1. Take the navigator before showing the SnackBar

`ScaffoldMessenger` sits above the `Navigator`, so a SnackBar stays on screen after the route that showed it is popped. An action that calls `Navigator.of(context)` with that route's context then uses a deactivated element, and the test fails with "Looking up a deactivated widget's ancestor is unsafe".

```dart
final navigator = Navigator.of(context); // before showSnackBar
ScaffoldMessenger.of(context).showSnackBar(
  SnackBar(
    content: Text(message),
    action: SnackBarAction(
      label: 'Set Key',
      onPressed: () => navigator.push(
        MaterialPageRoute<void>(builder: (_) => const TargetScreen()),
      ),
    ),
  ),
);
```

Test it: show the SnackBar, pop the screen, tap the action, then `expect(tester.takeException(), isNull)` and expect the target screen. That test failed with the old code and passed with the fix.

## 2. Pump before tapping an action

- Right after the frame that shows it, the SnackBar is still sliding in. `tester.tap(find.text('Undo'))` finds the text but the tap does nothing. Pump about a second first: `await tester.pump(); await tester.pump(const Duration(seconds: 1));`.
- After tapping an action that pushes a route, do the same before expecting the new screen. A single `pump(const Duration(seconds: 1))` right after the tap renders only the first frame of the route animation, so the new screen is not found yet. Use `pump()` then `pump(duration)`.
- Avoid `pumpAndSettle` when any screen in the tree shows an endless progress indicator: it times out.

## 3. Lists of SnackBar tests

- Override the services with fakes (`http`'s `MockClient` for HTTP errors) so each error path shows its own SnackBar text.
- Check both sides: the action shows for errors the user can fix, and `findsNothing` for generic errors.
