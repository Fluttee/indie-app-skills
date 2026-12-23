---
name: paint-color-mixing
description: Mix colors like real paint (yellow and blue give green) and score how close two colors look, in Dart or any other language. Covers why averaging RGB is wrong, which libraries are free for commercial use, porting spectral.js and proving the port right, CIEDE2000 scoring, picking a pass mark, and why red and blue often give a dull plum. Use when building a color-mixing game, a paint or palette tool, or any feature that compares colors by eye.
---

# Paint color mixing

Checked 2026-12-23 with spectral.js 3.0.0 and chromatic 0.1.4 on Dart 3.14.

## Libraries

| Library | License | Use |
|---|---|---|
| spectral.js 3.0.0 | MIT | Kubelka-Munk on 38 bands, builds a spectrum from an sRGB color. No Dart package on pub.dev, port it (about 170 lines plus tables) |
| Mixbox | CC BY-NC 4.0 | Commercial use needs a paid license |
| chromatic 0.1.4 (Dart) | BSD-3 | Lab and CIEDE2000. Its own tests cover all 34 Sharma pairs |

## Porting spectral.js

- Copy the tables by script, never by hand. Keep the MIT notice next to the port.
- Write a fixture with the original in Node (colors and random mixes, fixed seed, some outside the sRGB gamut) and compare to 1e-12, plus the exact hex.
- JavaScript `Math.round` rounds half up: use `(x + 0.5).floor()` in Dart.
- A paint weighs `amount² × strength² × luminance`. So keep the amount of each base paint and mix once from the totals. Mixing an already mixed color again gives another result.
- Removing part of a mix keeps the color, since only ratios count. Pass shares instead of raw amounts, or very small amounts round to 0 when squared.

## Scoring

- Score the exact XYZ, not the rounded screen color. Give XYZ to Lab the D65 white point: chromatic defaults to D50.
- Test the color difference against a value worked out separately. A test of "same color gives 100" passes even with a wrong white point.
- Round the score so that the shown number and the pass result always agree.
- Pick the pass mark from numbers: for every recipe, how often does one drop too many or too few still pass? Then confirm it with real players (not verified yet).
- Drop look-alike targets by a minimum distance. Comparing thousands of recipes takes about a second on a computer, so save the list in a file and test that it is up to date.

## Base colors

- A warm red with a blue gives a dull plum (`#DB2233` + `#1D4FB8` = `#513449`). A pinker red gives a real purple (`#D91E5A` + `#1D4FB8` = `#51316E`) and hardly changes orange. Render the ramps of each pair before fixing the palette.
- Changing a base color after release changes the colors players have saved.
