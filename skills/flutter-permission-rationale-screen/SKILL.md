---
name: flutter-permission-rationale-screen
description: An in-app screen that says why before the system's permission prompt (notifications, camera, location) in a Flutter app. Ask the system while the screen is still up and close it after the answer, so the prompt shows over the app's screen and not over the page under it. Covers holding the buttons and Back while the system asks, and not popping the wrong route when the page under it closes the screen meanwhile (ModalRoute.isCurrent). Use when the system prompt shows only after the rationale screen closes, the page under it flashes before the prompt, or a rationale screen can be answered twice. Also covers opening it once per install right after sign-in (offered and asked flags, setting the flag only right before the push).
---

# A rationale screen before a system permission prompt

Checked on Flutter 3.x stable (2026-11-12): widget tests, and the old behavior seen on an Android 13 phone (notification permission). The fixed build was not yet run on a device.

## The trap: pop first, then ask

```dart
// The page under it
final allow = await Navigator.of(context).push<bool>(
  MaterialPageRoute(fullscreenDialog: true, builder: (_) => const RationaleScreen()),
);
if (allow == true) await requestPermission(); // after the screen has closed
```

The rationale screen slides away, the page under it shows for about the length of the route's pop animation, then the system prompt comes up over that page. It reads as "the app closed, then asked again".

## Fix: ask from the screen, close after the answer

```dart
class RationaleScreen extends StatefulWidget {
  const RationaleScreen({super.key, required this.onAllow});
  /// Asks the system and saves the answer. The screen waits for it.
  final Future<void> Function() onAllow;
  ...
}

class _RationaleScreenState extends State<RationaleScreen> {
  var _asking = false;

  Future<void> _allow() async {
    setState(() => _asking = true);
    try {
      await widget.onAllow();
    } finally {
      // The page under it may have closed this screen meanwhile (a lock, a
      // sign-out calling popUntil): the route is already leaving, and a pop
      // would close the page under it instead.
      if (mounted && (ModalRoute.of(context)?.isCurrent ?? false)) {
        Navigator.of(context).pop(true);
      }
    }
  }

  @override
  Widget build(BuildContext context) => PopScope(
        canPop: !_asking, // Back while the system asks would answer twice
        child: ... FilledButton(onPressed: _asking ? null : _allow, ...),
                   TextButton(onPressed: _asking ? null : () => Navigator.of(context).pop(false), ...),
      );
}
```

The page under it answers only the "no" paths:

```dart
final allowed = await Navigator.of(context).push<bool>(... RationaleScreen(onAllow: () => vm.answer(allow: true)));
if (!mounted || allowed == true) return; // answered on the screen
await vm.answer(allow: false); // Not Now, or Back (null)
```

## Why each part

- `mounted` alone is not enough: during the pop animation the screen's `State` stays mounted (about 300 ms) while the route is no longer current, so `Navigator.pop` pops the route now on top, the page under it. `ModalRoute.of(context)?.isCurrent` is false then
- `PopScope(canPop: false)` stops the user's Back only; a programmatic `popUntil` from the page under it still closes the screen, which is the case the `isCurrent` check covers
- `try/finally`: if `onAllow` ever throws, the screen still closes instead of staying with its buttons held
- On Android below 13 and on desktop the request returns at once, so the screen closes straight away; on iOS and Android 13+ it waits for the user

## Tests

- Fake the answer with a `Completer`: tap Allow, `pumpAndSettle`, expect the answer called and the screen still shown; complete it, expect the screen gone. Fails on the pop-first code
- Tap Not Now and `tester.binding.handlePopRoute()` while asking: the screen stays, one answer only
- Close the page under it while asking (swap it out so its `dispose` runs `popUntil`), pump twice, complete the answer: the page that took its place is still there. Fails without the `isCurrent` check

## Showing it once after sign-in, from app state (not from a tap)

Added 2026-11-26 from an Android notification permission screen opened right after sign-in. Widget tests only; not yet run on a device.

- Do not call the system request straight after sign-in. Open the rationale screen instead, and let only its main button call the system. "Not now" then keeps the system prompt unused for a later moment that needs it (a reminders screen, a settings row)
- Keep two flags per install: `offered` (the rationale screen was opened) and `asked` (the system prompt was shown). Offer only when the permission is off and both are unset. Keep reading the `asked` flag an older build wrote, so users already asked are not shown the screen again
- When the trigger is async app state (a provider that runs after sign-in), set `offered` only right before `router.push`, after the last `await` and `mounted` check. Set it earlier and a sign-out in between spends the offer while the screen never opens
- After a yes, refresh whatever reads the permission (for example invalidate the provider that registers the push token or pays a reward), instead of copying that logic into the screen
- On a platform with no runtime prompt (the Android plugin resolves to null off Android), answer "no offer" so the screen never shows there

Not verified here: the exact number of denials after which Android stops showing the prompt. Check the current Android docs before you rely on it.
