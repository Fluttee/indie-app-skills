---
name: flutter-spotlight-tutorial
description: A first-run "how to play" or feature tour in Flutter that dims the screen, lights up one widget (dashed ring), shows a card with Skip/Next and can animate a hand. Covers when the packages (tutorial_coach_mark, showcaseview) do not fit, a small custom overlay that measures its targets with GlobalKeys and follows them when the layout changes (an ad banner loading), not opening over another page or sheet, and widget tests that do not hang. Use when adding a coach mark, spotlight tour or tutorial overlay to a Flutter app.
---

# Spotlight tutorial overlay in Flutter

Checked 2026-12-10 with Flutter 3.50.1, on an iOS simulator and in widget tests.

## Packages first

Read their source before choosing (checked versions):

- `tutorial_coach_mark` 1.3.4: the card can sit anywhere. But there is no dashed ring, a tap on the lit target moves to the next step, and its pulse animation repeats forever, which hangs `pumpAndSettle`.
- `showcaseview` 5.1.0: the tooltip always follows the target. It cannot be pinned at the top of the screen, and it has no dashed ring.

If the design needs a pinned card or a dashed ring, a custom overlay is about 300 lines with the hand animation.

## The overlay

- Show it as a route: `showGeneralDialog(barrierColor: Colors.transparent, ...)`. The barrier blocks taps on the page below, back closes it, and screen readers move to it.
- Measure each target with a `GlobalKey` on the page below:
  - `box.localToGlobal(Offset.zero) & box.size`.
  - Wrap a widget whose own `key` is taken in a `KeyedSubtree(key: globalKey)`. It adds no render object, so the key resolves to the child's box.
- Dim with one path: `Path()..fillType = PathFillType.evenOdd..addRect(screen)..addRRect(hole)`.
- Dashed ring: `for (metric in (Path()..addRRect(hole)).computeMetrics())` add `metric.extractPath(d, d + dash)` every `dash + gap`.
- Animate the hole between steps with `TweenAnimationBuilder<Rect?>(tween: RectTween(end: hole))`. A step that points at nothing (a list of items, a closing note) has a null hole, and the builder then throws "Tween provided to TweenAnimationBuilder must have non-null Tween.end value": draw the plain dim layer without the builder for that step (checked 2026-12-24).
- Clamp the card's text scale (1.3 worked on 360x640) or let its body scroll, or the Next button leaves a short screen. Walk every step in a widget test, in every language.
- Put the card at the top unless the target is in the top part of the screen, then at the bottom.

## Follow the page below

The page can lay out again after the overlay opened. An ad banner filling the `bottomNavigationBar` moved the board by about 60 pt, so the ring lit the wrong tiles. Measure again after every frame, with a post-frame callback that registers itself again:

```dart
void _follow(Duration _) {
  if (!mounted) return;
  final now = measure();
  if (now != _last) setState(() {});
  _last = now;
  WidgetsBinding.instance.addPostFrameCallback(_follow);
}
```

A post-frame callback does not schedule a frame, so this costs nothing while the screen is idle and does not break `pumpAndSettle`. A `Ticker` would never settle.

## Do not open over something else

Wait for the page's own animations, then check that it is still on top before showing:

```dart
if (!context.mounted || !(ModalRoute.isCurrentOf(context) ?? false)) return;
```

Without this, a page or bottom sheet pushed during the wait gets the overlay on top of it, lit at the hidden page's positions. Save the "seen" flag only after it was shown, so it tries again next time.

## Tests

- A repeating hand animation hangs `pumpAndSettle`. Turn on reduced motion in the test and keep the hand still when `MediaQuery.disableAnimationsOf(context)`:
  ```dart
  tester.platformDispatcher.accessibilityFeaturesTestValue =
      const FakeAccessibilityFeatures(disableAnimations: true);
  addTearDown(tester.platformDispatcher.clearAccessibilityFeaturesTestValue);
  ```
- `pumpAndSettle` does not wait for a `Future.delayed`, because a timer schedules no frame. When the page loads asynchronously, its first frame starts the wait. Pump twice with zero, then twice with the wait, then settle.
- Screens other tests open must start with the flag already set. Otherwise the overlay blocks their taps.
