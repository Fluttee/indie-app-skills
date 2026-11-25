---
name: flutter-button-hard-shadow
description: A flat "hard" offset shadow (like CSS `box-shadow: 0 4px 0 #000`) on Material 3 buttons through the theme in Flutter. Covers why a `BoxShadow` in `ButtonStyle.backgroundBuilder` turns the whole button dark, why a square strip along the bottom looks like an underline, and the rounded crescent painted inside the button that works. Use when a design asks for chunky buttons with a solid offset shadow, or when a themed button suddenly paints in the shadow color.
---

# Hard offset shadow on Flutter buttons

Checked 2026-11-25 with Flutter 3.50.1 (Material 3): pixel test (`RepaintBoundary.toImage`) and on an Android phone (Galaxy A22).

## The trap

`ButtonStyle.backgroundBuilder` returning `DecoratedBox(decoration: BoxDecoration(boxShadow: [BoxShadow(color: ink, offset: Offset(0, 4))]), child: child)`:

- A `BoxShadow` paints its whole shape (offset by 4px), not just the edge, so it covers the button body. The button turns the shadow color with a thin strip of its real color on top.
- With a builder set, the button's `Material` clips, so the part of the shadow outside the button is cut off. No shadow is visible.
- Dark label on a dark body: the label is unreadable. Pressed and disabled states (no shadow) look right, so a quick look at a disabled button misses it.

## Second trap: a square strip

A first fix drew a 4px `ColoredBox` strip along the bottom (`Positioned(left: 0, right: 0, bottom: 0, height: 4)`). On a device it looks like an underline, not a shadow: the strip's ends are square and stick out past the rounded bottom corners, with a gap of page color between the corner curve and the strip. A pixel test that only reads the middle of the button passes anyway.

## What works

Draw the shadow inside the button as the button's rounded shape minus the same shape 4px shorter. The Ink then curves up the bottom corners like CSS `box-shadow: 0 4px 0`:

```dart
FilledButton.styleFrom(minimumSize: const Size.fromHeight(52), /* ... */)
    .copyWith(backgroundBuilder: (context, states, child) {
  final flat = states.contains(WidgetState.pressed) ||
      states.contains(WidgetState.disabled);
  return Stack(
    fit: StackFit.passthrough, // the child keeps the button's constraints
    children: [
      if (!flat)
        Positioned.fill(
          child: CustomPaint(painter: HardShadowPainter(ink, radius)),
        ),
      Padding(
        padding: EdgeInsets.only(top: flat ? 2 : 0, bottom: flat ? 2 : 4),
        child: child,
      ),
    ],
  );
});

class HardShadowPainter extends CustomPainter {
  const HardShadowPainter(this.color, this.radius);
  final Color color;
  final double radius; // the same radius as the button shape
  @override
  void paint(Canvas canvas, Size size) {
    final r = Radius.circular(radius);
    final button = Path()..addRRect(RRect.fromRectAndRadius(Offset.zero & size, r));
    final face = Path()..addRRect(RRect.fromRectAndRadius(
        Rect.fromLTWH(0, 0, size.width, size.height - 4), r));
    canvas.drawPath(Path.combine(PathOperation.difference, button, face),
        Paint()..color = color);
  }
  @override
  bool shouldRepaint(HardShadowPainter old) =>
      old.color != color || old.radius != radius;
}
```

- The button's own background color still paints (the crescent is the only extra), so per-button `backgroundColor` overrides keep working.
- The painter's radius must match the button shape. A button with another shape needs its own radius (or no shadow).
- Pressed: the shadow goes away and the label drops 2px, so the button looks pushed in.
- A button that must have no shadow (a destructive one): override with `backgroundBuilder: (c, s, child) => child!`.
- The 4px is inside the button height: set `minimumSize` 4px taller than the visible face you want.
- Make the builder a function of `(color, radius, depth)` so small buttons reuse it. For an outlined button with a 2px border and a 3px shadow, use `depth` 5 (border plus shadow) and a `minimumSize` 3px taller than the face: the bottom then shows 5px of Ink as in CSS. Keep `tapTargetSize: padded`, since the shadow is inside the button and still gets the 48px hit area. Checked with a widget test (height and tap), not yet on a device.

## Check it

A widget test that pumps the button (say 200x56, radius 16) in a `RepaintBoundary`, calls `toImage()` inside `tester.runAsync`, and reads pixels:

- middle: face color at `y = 40`, shadow color at `y = 54`;
- the corner: shadow color at `(4, 48)` (inside the button, outside the face's curve), and transparent at `(1, 54)` (outside the button's curve). The square strip fails both corner checks.

Then look at it on a device: zoom into a bottom corner of a screenshot.
