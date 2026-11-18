---
name: tinted-silhouette-svg
description: Make a set of single-color silhouette icons (vehicles, devices, pictograms) as SVGs that a Flutter app tints with BlendMode.srcIn, smooth at any size and consistent across the set. Use when icons look jagged, when a set mixes styles from several sources, when variants must be cut or stretched from one base drawing (shorter, longer, with a trailer), or when an icon must follow an official symbol.
---

# Tinted silhouette SVGs

Verified 2026-11-18 with flutter_svg 2.x, Python 3.12, shapely 2.1, svgelements 1.9.

## Rules that decide the result

- **Tint needs real holes.** `ColorFilter.mode(color, BlendMode.srcIn)` paints every opaque pixel. A window or wheel gap drawn in white turns into a solid blob. Cut it out: one `<path fill-rule="evenodd">` whose inner rings are the holes.
- **Never trace a small raster.** Tracing a PNG about 500 px wide gives stair-step edges and wheels that are not round. Smoothing, blur and fitting circles afterwards only hide part of it. Start from a vector source.
- **Look for vector sources you already ship.** Official symbols often also appear inside vector sign or icon SVGs in the project or on Wikimedia Commons. Check the license of each file. Extract only the shapes you need (by fill color or element index) and skip the frame, ring or background.
- **When nothing fits, redraw from measurements.** Measure the reference (key points, wheel centers and radius) and rebuild it from straight lines, `Point.buffer` circles and small rounded corners. Do not freehand a "similar" design: it stops matching the standard.
- **One source per family.** Variants (a shorter or longer bus, a truck with a trailer) should come from the same base drawing, so the set reads as one style.
- **Do not invent details.** Count the axles, doors and windows of the reference. A variant only changes what the class difference needs (length, an extra axle, a trailer).

## Pipeline (Python, outside the app)

`pip install svgelements shapely numpy` in a throwaway venv.

1. Parse with `SVG.parse(path, reify=True)` and walk `svg.elements()`. For each `Shape`, turn `Path(element)` into rings: sample every segment with `seg.point(t)` at a fine step (about 1/2500 of the drawing width). Combine the rings of one element with `symmetric_difference` (this is evenodd).
2. Keep separate parts separate. Body and wheels are usually different elements. Cut or stretch the body only, then add the wheels back whole. Wheels never get a seam and stay perfect circles or ellipses.
3. Cut and stretch with strips. Take `g.intersection(box(x0, ..., x1, ...))` and `translate`. Let neighbouring pieces overlap by a small epsilon before `unary_union`, or a hairline seam shows. Place the cuts where the outline is straight (mid pillar, plain box side), never through a wheel or a curve.
4. Normalize: left edge at x=0, ground at y=0, scale to a fixed height (for example 100), then `simplify(0.03)` to drop redundant points. Write the path with 2 decimals. Each icon ends up at 2 to 9 KB.
5. Keep the generator in the repo next to the assets so the set can be rebuilt and tweaked later.

## Check before showing anyone

- Render every file large (about 1000 px wide) and look at the edges, wheels and joins. Render it again at the real UI size (for example 64x44) on the real background.
- Test in Flutter: `vg.loadPicture(SvgAssetLoader(path), null)` parses each file. Assert that the text contains `fill-rule="evenodd"`.
- Look at it in the running app with the tint applied: holes must show the card color behind them.

## Not verified

- Very complex sources (text, gradients, clip paths). Only flat filled paths, circles, ellipses and rects were tested.
