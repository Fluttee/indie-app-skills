---
name: flutter-button-hard-shadow
description: A flat "hard" offset shadow (like CSS `box-shadow: 0 4px 0 #000`) on Material 3 buttons through the theme in Flutter. Covers why a `BoxShadow` in `ButtonStyle.backgroundBuilder` turns the whole button dark, why a square strip along the bottom looks like an underline, why a plain offset crescent shows an Ink wedge at the sides, and the tapered crescent painted inside the button that works. Use when a design asks for chunky buttons with a solid offset shadow, or when a themed button suddenly paints in the shadow color.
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
    // Bottom corners 4px flatter: see "Third trap" below.
    final bottom = Radius.elliptical(radius, radius - 4);
    final face = Path()..addRRect(RRect.fromRectAndCorners(
        Rect.fromLTWH(0, 0, size.width, size.height - 4),
        topLeft: r, topRight: r, bottomLeft: bottom, bottomRight: bottom));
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

## Third trap: an Ink wedge beside the face

With the face as the same rounded rect 4px shorter (`RRect.fromRectAndRadius`, circular corners), the face starts curving in 4px higher than the button's outer corner. In between, the outer edge still runs straight down, so a wedge of Ink shows at both sides. Users read it as the shadow sticking out sideways, then curving in (seen on an Android phone, 2026-11-27; a 16px radius with a 4px depth, Ink on lime makes it very visible). Reference chunky buttons hide it with a big radius, a small depth and a shadow that is only a darker shade of the face.

Fix: give the face elliptical bottom corners, `Radius.elliptical(radius, radius - depth)`. Its sides then run straight down to exactly where the button's own corners start, and the Ink grows from nothing at the sides to the full depth under the middle. The radius must be larger than the depth (`max(radius - depth, 0)`). Verified 2026-11-28 with a pixel test and on the same phone.

## Outline on a face-over-edge widget

A custom raised box drawn as an outer `DecoratedBox` (the edge color) with the face inset above its bottom: `border:` on the outer decoration does not show. The border paints with the outer background, under the child, so the face covers it on the top and sides. Draw the outline in a foreground box around the whole thing instead:

```dart
DecoratedBox(
  position: DecorationPosition.foreground,
  decoration: BoxDecoration(
    borderRadius: shape,
    border: Border.all(color: outline, width: width),
  ),
  child: raised, // edge box + inset face
)
```

A foreground decoration does not change the child's size, so nothing shifts. Seen on an iOS simulator with Flutter 3.50.1 (2026-12-10): thin outlines on a dark theme and white outlines on a light one appeared only after this change.

## A focus ring hidden by backgroundBuilder

An opaque box returned by `backgroundBuilder` covers the button's `side`. A focus ring set as `side` for `WidgetState.focused` then resolves correctly and never shows, so a test that only reads the style passes. Draw the ring in the builder: when `states` contains `focused`, wrap the background in a `DecoratedBox` with `position: DecorationPosition.foreground` and the border. Seen and fixed on macOS desktop with Flutter 3.50.1 (2026-12-16).

## Dark theme

Checked 2026-11-30 on an Android phone (Pixel 7a) in system dark mode.

- Do not pass the theme's text color (Ink) as the shadow color. In a dark theme Ink is a light cream, so under a bright accent face the crescent reads as a glowing light edge, not a shadow. Give the shadow its own theme token: Ink in light, a darker shade of the face in dark (for a lime face `#CFEA5A`, `#7E8F2E` looked right). A black shadow barely shows on a near-black page.
- The same flip hits any foreground drawn on an accent that is the same in both themes (a lime tab pill, a switch thumb on a lime track): use a fixed "on accent" color, not Ink. But an outline around the accent shape sits on the page, not on the accent: keep it Ink (theme-dependent), or a near-black on-accent ring vanishes on a dark page (seen on a switch track, 2026-11-30). A switch's off thumb in the card color on a sunk track vanishes in dark (two near-blacks): use the muted text color there. Likewise a disabled button filled with the "sunk" color: in light it reads as pressed in, in dark sunk is darker than the page and the button disappears. Give disabled fills their own token, a step lighter than the page in dark. The same goes for the "sunk" token itself: in dark, make it a step lighter than the page and clearly lighter than the card color too (page `#141311`, card `#1E1C19`, sunk `#2C2A25`; `#24221E` was too close to the card and chips on cards vanished, checked 2026-11-30), not darker, or every recessed card, tile and track reads as a hole. A chip filled with the dark hero/header color melts into a dark card the same way: draw it as Ink on the page color (an inverted pill) instead. On a danger fill that lightens in dark, use `colorScheme.onError`, not a hard-coded `Colors.white`.
- An outlined button whose border is Ink can keep an Ink shadow: the shadow then reads as part of the border.

## Check it

A widget test that pumps the button (say 200x56, radius 16) in a `RepaintBoundary`, calls `toImage()` inside `tester.runAsync`, and reads pixels:

- middle: face color at `y = 40`, shadow color at `y = 54`;
- the corner: shadow color at `(4, 49)` (under the face's flatter corner), and transparent at `(1, 54)` (outside the button's curve). The square strip fails both corner checks.
- no wedge: face color at `(2, 45)` (beside where the outer corner starts), within about 0.02 per channel for anti-aliasing. The circular-corner face paints Ink there.

Then look at it on a device: zoom into a bottom corner of a screenshot.
