---
name: flutter-panel-needs-room
description: Show an optional panel (a checklist, a tip card, an onboarding card) above a scrolling list in a Flutter Scaffold only while the list keeps enough height below it, and hide it when the keyboard is up, the phone is on its side or the font is large. Covers why MediaQuery.viewInsets reads 0 inside a Scaffold body, measuring with a LayoutBuilder around the Expanded list, and keeping the list from rebuilding on every keyboard frame. Also covers finishing a checklist panel: a short hold on the last tick, then "All set", a timer that cancels on undo or under another screen, a cross-fade that keeps state, and reduced motion. Use when a card above a list overflows or squeezes the list with the keyboard open, in landscape or at a large text size, or when a checklist should end visibly.
---

# A panel above a list, only with room

A card in a `Column` above `Expanded(list)` has a fixed height. With the keyboard up, in landscape or at a large text size, the body gets short: the card overflows or leaves the list a sliver.

Checked on Flutter 3.x stable (2026-11-11) in widget tests. Not yet checked on a device with a real keyboard.

## Why reading the keyboard height in the card fails

- A `Scaffold` with `resizeToAvoidBottomInset: true` (the default) shrinks its body for the keyboard and removes the keyboard from the body's `MediaQuery`. Inside the body, `MediaQuery.viewInsetsOf(context).bottom` is 0, even with the keyboard up (verified: a test with `tester.view.viewInsets` set still showed the card).
- Reading it from the screen's own context, above the `Scaffold`, works but makes the whole screen rebuild on every frame of the keyboard animation.

## Measure the space the list really has

Wrap the list, not the screen:

```dart
class PanelOver extends StatelessWidget {
  const PanelOver({required this.child, super.key});

  final Widget child;

  /// The height the panel needs for itself and a few rows of [child].
  static const minHeight = 400.0;

  @override
  Widget build(BuildContext context) => LayoutBuilder(
    builder: (context, constraints) => Column(
      children: [
        Panel(
          room: constraints.maxHeight >=
              MediaQuery.textScalerOf(context).scale(minHeight),
        ),
        Expanded(child: child),
      ],
    ),
  );
}

// In the screen: Expanded(child: PanelOver(child: listWidget))
```

- `constraints.maxHeight` is what the body leaves after the app bar, banners, an ad and the keyboard: one number for all the cases.
- The list is built once by the screen and passed in as `child`. On each layout pass the builder returns the same instance, so Flutter does not rebuild the list; only the panel rebuilds.
- Scale the threshold with `textScalerOf`: at 1.3 a 400 dp threshold becomes 520.
- When there is no room, show nothing in the panel's place. Swapping in a smaller line makes it come and go as the keyboard opens and closes.

## Finishing a checklist panel

Checked on Flutter 3.50.0 and flutter_riverpod 3.5.0 (2026-11-20) in widget tests. The motion is not yet checked on a device.

- Let the last tick be seen before the panel goes: when every step is done, start a `Timer` (about 1.2 s) in the checklist's `State`, then close the panel for good and show a one-line "All set" for that run. Do not schedule it from `build` (`addPostFrameCallback` plus `Future.delayed`): that queues one per rebuild and nothing cancels it.
- Cancel the timer when a step goes back to "to do" (a setting turned off again), in `dispose`, and while `ModalRoute.of(context)?.isCurrent` is false. The last step is usually done on a screen pushed over the list, so the wait should start back on it. In a widget test, let a frame pass between a state change and the timer's time: one `pump(duration)` fires timers before it rebuilds.
- A Riverpod consumer under a full-screen route does not rebuild until it shows again (see `flutter-riverpod-3-gotchas`), so the route check mainly covers a dialog over the list (not verified with a dialog).
- Cross-fade panel, "All set" and later lines with one `AnimatedSwitcher` keyed by kind. Its `layoutBuilder` receives the outgoing children: wrap them in `IgnorePointer` and `ExcludeSemantics` so a fading button takes no tap, and give the wrapper the child's key, or the outgoing child is built anew and its `State` (and timer) restarts.
- Reduced motion (`MediaQuery.disableAnimationsOf`): no wait and no animation. Skip `AnimatedSize` entirely rather than giving it `Duration.zero`: in a widget test that asserted "RenderAnimatedSize was mutated in its own performLayout" (seen on Flutter 3.50.0, not checked on other versions).
- Count and progress: a "1 of 3" text in `Semantics(liveRegion: true)` and the bar in `ExcludeSemantics`, so a screen reader hears the count once. Each done row reads "<step>, done".
- A desktop step that needs a global shortcut: ask the user to set one rather than shipping a default, which can take a key another app already uses.

## Tests

- Put the widget in `SizedBox(height: h, child: PanelOver(child: ...))` and check above and below the threshold, and with `tester.platformDispatcher.textScaleFactorTestValue = 1.3` (clear it in `addTearDown`).
- The test font (Ahem) is much wider than real fonts, so a panel that fits a 320 dp phone may overflow in a test. Wrap the panel alone in a `SingleChildScrollView` in tests that check content, not height. Render a screenshot with a real font (`FontLoader`) to judge the real height.
