---
name: flutter-back-to-top-button
description: Add a button that scrolls a long Flutter list back to its top without breaking the iOS status bar tap, the arrow keys between rows, or a list that gets shorter after a search. Covers following scroll notifications instead of a controller, placing it above a floating bottom bar, and the tests. Use when a history, feed or search list needs "back to top", or such a button stays on screen over a short list.
---

# A back to top button over a list

Checked 2026-12-16 with Flutter 3.50 in widget tests and on an iOS 27 simulator: the button, the status bar tap and a search that shortens the list.

## Follow notifications, not a new controller

On iOS and Android a vertical `ListView` without a controller uses the page's `PrimaryScrollController`, which the `Scaffold` scrolls on a status bar tap. Giving the list its own `ScrollController` detaches it and that tap stops working.

Wrap the list instead and listen to two notifications, with `depth == 0` and a vertical axis:

- `ScrollUpdateNotification`: the user scrolls.
- `ScrollMetricsNotification`: the content changed. Without it the button stays over a list that a search or a filter made short. It is not a `ScrollNotification`, so it needs its own listener.

Show the button when `metrics.pixels > metrics.viewportDimension` (more than one screen down). Keep the `ScrollableState` from `notification.context?.findAncestorStateOfType<ScrollableState>()` and check `mounted` before `position.animateTo(0, ...)`. With `MediaQuery.disableAnimationsOf(context)`, use `jumpTo(0)`.

## Placement and focus

- A `Stack(fit: StackFit.passthrough)` keeps the list's constraints. Use `PositionedDirectional(end: ...)` for right to left.
- With `Scaffold(extendBody: true)` and a bar the list scrolls under, put it at `MediaQuery.paddingOf(context).bottom`: that includes the bar.
- Give the list enough bottom padding that the last row can scroll clear of the button.
- If arrow keys move between rows, wrap the button in `ExcludeFocus`. Directional focus picks the nearest node below, so the button can take the focus from the last row on screen. The cost: Tab does not reach it.
- An `AnimatedSwitcher` that removes the hidden button needs no `IgnorePointer` or `ExcludeSemantics`.
- Wrap the list from outside (`BackToTop(child: list)`), so the list's own code does not move.

## Tests

- Not shown at the top nor after half a screen, shown after two screens, above the bottom bar.
- A tap brings the first row back and hides it.
- Scrolled down, then the list replaced by one row: it hides.
- `Focus.of(...)` inside the button has `canRequestFocus == false`.
