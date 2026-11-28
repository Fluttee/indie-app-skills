---
name: flutter-keyframe-scene-animation
description: Hand-drawn looping scenes in Flutter (onboarding pictures, empty-state animations) built from CSS-like keyframes on one AnimationController. Covers why an object moving through several keyframes stutters, how to move it smoothly along a curved dashed route with PathMetric, how to keep one deliberate stop on the way, and a layout trap that collapses a drawn device to a thin bar. Use when a scene animation looks jerky, when a moving item does not follow its drawn line, or when a drawn laptop or phone renders as a stick.
---

# Keyframe scenes in Flutter

Checked 2026-11-28 with Flutter 3.50.1, on a Samsung Galaxy A22 (profile build). The layout fix and the path placement were confirmed with screenshots. That the motion now looks smooth follows from the math below; confirm it on the device once.

The pattern: one `AnimationController` repeats, a builder draws the scene at `t` from 0 to 1, and helpers such as `keyedDouble(t, [(0.2, 0), (0.4, 1)])` read values between keyframes.

## 1. Several keyframes on a move make it stutter

A CSS-style helper eases each keyframe step on its own (`curve.transform((t - from) / span)` per segment). With `easeInOut`, the speed drops to zero at **every** keyframe. A move written as 5 points therefore stops 4 times on the way.

- One move = two keyframes: `keyedDouble(t, [(start, 0), (end, 1)])`, a single curve over the whole travel.
- Keep extra keyframes only where the item really should stop.

## 2. Follow the drawn line: move along the Path

Straight lerps between points never match a curved dashed line. Draw the route as a `Path`, and place the item by the share of its length:

```dart
import 'dart:ui' show PathMetric; // not re-exported by package:flutter

class SceneRoute {
  SceneRoute(this.path) : _metric = path.computeMetrics().first;
  final Path path;
  final PathMetric _metric;
  double get length => _metric.length;
  Offset at(double share) =>
      _metric.getTangentForOffset(_metric.length * share.clamp(0, 1))!.position;
}

static final _route = SceneRoute(
  Path()..moveTo(x0, y0)..quadraticBezierTo(cx, cy, x1, y1),
);
// in the builder:
final at = _route.at(keyedDouble(t, [(0.24, 0), (0.50, 1)]));
```

- Use one `quadraticBezierTo` for a parabola-like arc. Two joined cubics leave a visible kink unless their control points line up.
- Caching the `PathMetric` in a `static final` is safe: it is indexed by contour and the path never changes.
- Paint the dashed route **under** the target device in the `Stack`, so the line ends at its edge instead of crossing the screen drawn on it.

## 3. One deliberate stop on the arc

To stop at a point on the curve (a cloud, a server), split one quadratic at its middle (de Casteljau) so both halves share a tangent:

- Curve P0, C, P2. First half: P0 → M with control (P0 + C) / 2. Second half: M → P2 with control (C + P2) / 2. M = (P0 + 2C + P2) / 4.
- To pass through a chosen M: C = 2M − (P0 + P2) / 2.
- Build the route as `Path()..addPath(firstHalf, Offset.zero)..quadraticBezierTo(...)`. That stays one contour, so `computeMetrics().first` covers it all.
- The stop's share is `SceneRoute(firstHalf).length / route.length`. Keyframes: `[(a, 0), (b, stop), (c, stop), (d, 1)]`.

## 4. A drawn device collapses to a thin bar

```dart
Positioned(width: 92, child: Column(children: [
  Container(height: 62, padding: EdgeInsets.all(4), decoration: ...,
    child: DecoratedBox(decoration: ...)), // no child, no size
  ...
]))
```

A `Column` gives its children loose width (default `crossAxisAlignment: center`). A `Container` with a child sizes to that child, and a childless `DecoratedBox` is 0 wide, so the screen ends up as just the padding: an 8 px stick. A `Container` with **no** child expands instead, which is why the base under it still looked right.

Fix: `crossAxisAlignment: CrossAxisAlignment.stretch` on the Column (or a fixed `width`). Also check sibling scenes: a screen whose content is a `Stack` sizes to the content's width, not to the laptop's.

## 5. Draw what the real UI shows

A scene of a system menu should match the system. For example, Android's text-selection overflow lists other apps' `PROCESS_TEXT` actions as text only, so do not draw an app icon next to that row. Seen on a Samsung phone with One UI on 2026-11-28; other skins not checked.
