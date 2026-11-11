---
name: flutter-panel-needs-room
description: Show an optional panel (a checklist, a tip card, an onboarding card) above a scrolling list in a Flutter Scaffold only while the list keeps enough height below it, and hide it when the keyboard is up, the phone is on its side or the font is large. Covers why MediaQuery.viewInsets reads 0 inside a Scaffold body, measuring with a LayoutBuilder around the Expanded list, and keeping the list from rebuilding on every keyboard frame. Use when a card above a list overflows or squeezes the list with the keyboard open, in landscape or at a large text size.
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

## Tests

- Put the widget in `SizedBox(height: h, child: PanelOver(child: ...))` and check above and below the threshold, and with `tester.platformDispatcher.textScaleFactorTestValue = 1.3` (clear it in `addTearDown`).
- The test font (Ahem) is much wider than real fonts, so a panel that fits a 320 dp phone may overflow in a test. Wrap the panel alone in a `SingleChildScrollView` in tests that check content, not height. Render a screenshot with a real font (`FontLoader`) to judge the real height.
