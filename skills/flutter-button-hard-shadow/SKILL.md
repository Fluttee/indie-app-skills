---
name: flutter-button-hard-shadow
description: A flat "hard" offset shadow (like CSS `box-shadow: 0 4px 0 #000`) on Material 3 buttons through the theme in Flutter. Covers why a `BoxShadow` in `ButtonStyle.backgroundBuilder` turns the whole button dark, and a strip drawn inside the button instead. Use when a design asks for chunky buttons with a solid offset shadow, or when a themed button suddenly paints in the shadow color.
---

# Hard offset shadow on Flutter buttons

Checked 2026-11-25 with Flutter 3.50.1 (Material 3), with a pixel test (`RepaintBoundary.toImage`). Not yet checked on a device.

## The trap

`ButtonStyle.backgroundBuilder` returning `DecoratedBox(decoration: BoxDecoration(boxShadow: [BoxShadow(color: ink, offset: Offset(0, 4))]), child: child)`:

- A `BoxShadow` paints its whole shape (offset by 4px), not just the edge, so it covers the button body. The button turns the shadow color with a thin strip of its real color on top.
- With a builder set, the button's `Material` clips, so the part of the shadow outside the button is cut off. No shadow is visible.
- Dark label on a dark body: the label is unreadable. Pressed and disabled states (no shadow) look right, so a quick look at a disabled button misses it.

## What works

Draw the shadow inside the button as a strip along the bottom, and move the label up by the same amount:

```dart
FilledButton.styleFrom(minimumSize: const Size.fromHeight(52), /* ... */)
    .copyWith(backgroundBuilder: (context, states, child) {
  final flat = states.contains(WidgetState.pressed) ||
      states.contains(WidgetState.disabled);
  return Stack(
    fit: StackFit.passthrough, // the child keeps the button's constraints
    children: [
      if (!flat)
        const Positioned(left: 0, right: 0, bottom: 0, height: 4,
            child: ColoredBox(color: Color(0xFF1B1A17))),
      Padding(
        padding: EdgeInsets.only(top: flat ? 2 : 0, bottom: flat ? 2 : 4),
        child: child,
      ),
    ],
  );
});
```

- The button's own background color still paints (the strip is the only extra), so per-button `backgroundColor` overrides keep working.
- Pressed: the strip goes away and the label drops 2px, so the button looks pushed in.
- A button that must have no shadow (a destructive one): override with `backgroundBuilder: (c, s, child) => child!`.
- The 4px is inside the button height: set `minimumSize` 4px taller than the visible face you want.

## Check it

A widget test that pumps the button in a `RepaintBoundary`, calls `toImage()` inside `tester.runAsync`, and reads pixels at a few rows: body color down to `height - 4`, shadow color for the last 4 rows.
