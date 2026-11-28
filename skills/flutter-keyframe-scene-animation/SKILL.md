---
name: flutter-keyframe-scene-animation
description: Hand-drawn looping scenes in Flutter (onboarding pictures, empty-state animations) built from CSS-like keyframes on one AnimationController. Covers why an object moving through several keyframes stutters, how to move it smoothly along a curved dashed route with PathMetric, how to keep one deliberate stop on the way, a layout trap that collapses a drawn device to a thin bar, and how to export a scene as a looping MP4 from a widget test (for docs or a website). Use when a scene animation looks jerky, when a moving item does not follow its drawn line, when a drawn laptop or phone renders as a stick, or when the same scene is needed as a video.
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

## 6. Export a scene as a video (docs, website)

Checked 2026-11-28 with Flutter 3.50.1 and ffmpeg on macOS. The scene is drawn by the engine in a widget test, so no device and no screen recording: the frames are exact and the loop closes without a jump.

```dart
testWidgets('<scene>', (tester) async {
  await tester.runAsync(loadFonts);           // see below
  tester.view..physicalSize = size * 2..devicePixelRatio = 2;
  addTearDown(tester.view.reset);
  final key = GlobalKey();
  await tester.pumpWidget(MaterialApp(
    localizationsDelegates: ..., supportedLocales: ...,
    home: RepaintBoundary(key: key,
      child: Material(color: <cardColor>, child: const <Scene>())),
  ));
  const step = Duration(microseconds: 1000000 ~/ 30);
  for (var i = 0; i < loop.inMilliseconds * 30 ~/ 1000; i++) {
    final box = key.currentContext!.findRenderObject()! as RenderRepaintBoundary;
    await tester.runAsync(() async {
      final image = await box.toImage(pixelRatio: 2);
      final png = await image.toByteData(format: ui.ImageByteFormat.png);
      image.dispose();
      await File('<frames>/${i.toString().padLeft(4, '0')}.png').writeAsBytes(png!.buffer.asUint8List());
    });
    await tester.pump(step);
  }
});
```

- **Text shows as black boxes** without real fonts: tests use a placeholder font. Load Roboto with `FontLoader('Roboto')` from `$FLUTTER_ROOT/bin/cache/artifacts/material_fonts/Roboto-*.ttf` (the `FLUTTER_ROOT` variable is set inside `flutter test`), and each icon font under its package family, e.g. `FontLoader('packages/<icon_package>/<Family>')..addFont(rootBundle.load('packages/<icon_package>/<font>.ttf'))`.
- **Symbols as empty boxes** even with Roboto loaded: Roboto has no `⌘` or `⌥` (checked 2026-11-28), and a test has no system fallback font, so a keycap of a Mac shortcut renders as tofu while the app on a Mac looks fine. Draw those keys as icons (Lucide has `command` and `option`) instead of text, so the scene is the same in the app and in the export. Look at a contact sheet of frames before encoding: tofu is easy to miss in a list of file sizes.
- **Text in the debug style** (monospace, yellow underline) with no `Material` or `Scaffold` above the scene: wrap it in `Material`, as the app's screens do.
- `toImage` and file writes need `tester.runAsync`; `pump(step)` advances the fake clock, so the controller moves exactly one frame.
- Frame count = the scene's loop duration times the fps, so the last frame leads into the first.
- Keep the test outside `test/` (e.g. next to the site), so the normal suite skips it; run it with `flutter test <path>`.
- Encode: `ffmpeg -framerate 30 -i %04d.png -an -c:v libx264 -pix_fmt yuv420p -crf 30 -preset slow -movflags +faststart out.mp4`. Flat drawn scenes at 684x784 came out at 30 to 55 KB for 5 to 8 s.
- On the page: `<video muted loop playsinline poster=...>` with `width` and `height` (no layout jump). Start it from a script only when `prefers-reduced-motion: no-preference` and while on screen (IntersectionObserver), and let a click, Enter or Space pause it (`tabindex="0"`): a loop over 5 s with no way to stop it fails WCAG 2.2.2.
- Before publishing a clip, check the scene against what the app really does on that platform. A scene made for onboarding can show a flow the app does not do the same way everywhere (for example a paste that happens only from a shortcut, not from a tray click). Make the scene take an option for each real variant (opened by an icon or by a shortcut, pasted or only copied) rather than one picture for all platforms.
- A paste puts the whole text in at once: show it with a step at the paste moment, not a typing animation, or the clip reads as typing.
- One scene for several kinds of content (a text, then an image): split the loop into beats, `beat = (t * beats).floor().clamp(0, beats - 1)` and `local = t * beats - beat`, and draw each beat with its own `local` from 0 to 1. The old keyframes keep working as they are, flags can pick one beat for a docs clip, and `still` can point at the last beat (`(beats - 1 + 0.8) / beats`). Checked 2026-11-29.
- Long scenes with several steps: write the keyframes in seconds (`final s = t * seconds`) instead of shares of the loop, so a step keeps its timing when the loop length changes per variant.
