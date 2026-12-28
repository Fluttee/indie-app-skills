---
name: flutter-permission-rationale-screen
description: An in-app screen that says why before the system's permission prompt (notifications, camera, location) in a Flutter app. Ask the system while the screen is still up and close it after the answer, so the prompt shows over the app's screen and not over the page under it. Covers holding the buttons and Back while the system asks, and not popping the wrong route when the page under it closes the screen meanwhile (ModalRoute.isCurrent). Use when the system prompt shows only after the rationale screen closes, the page under it flashes before the prompt, or a rationale screen can be answered twice. Also covers opening it once per install right after sign-in (offered and asked flags, setting the flag only right before the push), folding it into the last page of a first-run intro or onboarding pages (Skip falls back to the standalone screen, tutorial_begin/tutorial_complete), and the RouteAware didPopNext race that opens a consent form over the next start-up screen. Also: the location plugin asking again on every load or resume, a "please allow location" dialog that returns after Cancel, a prompt that shows on the home tab because hidden tabs are built at startup, and no blue dot on Google Maps after a first grant.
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

## Folding it into a first-run intro's last page

Added 2026-11-28 from a 3-page intro (how the app works) shown once per install, Flutter 3.x stable. Widget tests only; not yet run on a device.

- Give the intro screen the same optional `onAllow`. When the app would ask, the last page shows "Allow <permission>" and "Not now" instead of a "Get started" button, so a new user sees one screen fewer. The `_asking`, `PopScope` and `isCurrent` rules above apply unchanged to that last page
- Pop with a small enum (`done`, `notNow`, `skipped`) and let the page under it answer "no" on `notNow`, as above. Skip (and Back on the first page, which pops with null) answers nothing: run the old standalone rationale screen right after, so skipping the tour does not skip the ask
- Return "answered" from the intro step and skip the standalone screen in that start when true, not by re-reading the asked flag: when saving the answer fails, the flag reads unset and the user would be asked twice in a row
- Keep the intro's own flag separate from the permission flags, and set it only after the screen closed with Home still mounted: closed by a lock or sign-out, it shows again next start
- Reopening the intro from Settings passes no `onAllow`: it ends with "Get started"
- For analytics, Firebase (GA4) recommends the events `tutorial_begin` and `tutorial_complete`. Log begin only when the intro opens by itself (not from Settings), complete only on the last page's button

## Start-up screens and `RouteAware.didPopNext`

When the page under them is `RouteAware` and runs "on shown" work in `didPopNext` (an ad consent form, a review prompt, in-app messages), every start-up screen it pushes in a row (intro, then the rationale screen) fires `didPopNext` as it closes. That work then starts while the next start-up screen is being pushed, and a consent form can open over the rationale screen.

Fix: a `_starting` flag, true until the post-frame start-up chain has pushed and closed its screens. `didPopNext` skips the "on shown" work while it is true; the chain runs it once at its end. Test it with the route observer attached (it is often left out of the default pump helper, which hides the race): skip the intro, expect the consent fake not started while the rationale screen shows, answer it, expect one start.

## Location: ask once, keep the screen usable without it

Checked 2026-12-28 with `location` 10.0.2 (plugin source for both platforms) and `google_maps_flutter_android` 2.19.13, on an Android 17 phone. iOS read in the source only, not run.

- `Location.getLocation()` asks for the permission by itself on Android. Call it only after `hasPermission()` says granted, or every reload asks again
- Do not check the permission on `AppLifecycleState.resumed` or from a `VisibilityDetector`: closing the system prompt or your own dialog also triggers them, so a "please allow" dialog comes back after every Cancel. Re-check on resume only when your own button opened the settings
- A tab bar that builds every tab at startup runs the map's first load while the user is on another tab, so the prompt shows there. Load the content without asking while hidden, and ask in `didChangeDependencies` once `TickerMode.valuesOf(context).enabled` is true. This needs each hidden tab wrapped in `TickerMode(enabled: false)`, `Offstage` or `IndexedStack` alone does not do it. Tried on the same phone
- Ask once when the screen opens, load the content without a location if refused, and ask again only when the user taps the my-location button
- Android `hasPermission()` never returns `deniedForever`, only `requestPermission()` does, also right after the second real refusal. iOS returns it from both once refused. Show the "open settings" dialog only on that status, after a tap
- The plugin keeps one pending permission result: two requests at the same time leave the first future waiting forever. Share one in-flight future
- `GoogleMap(myLocationEnabled: true)` built before the permission shows no blue dot after the grant, because Android ignores an unchanged value. Pass `false` until the permission is granted
- Test with a mock of the `lyokone/location` channel: refuse, reload and switch tabs, expect one `requestPermission` and no `getLocation`

Not verified here: the exact number of denials after which Android stops showing the prompt. Check the current Android docs before you rely on it.
