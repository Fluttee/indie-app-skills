---
name: flutter-content-first-layout
description: Lay out a fixed-height block (a hero, an onboarding panel) where the text must always fit and an illustration shows only when room is left, with no RenderFlex overflow in long languages or large text. Use when a screen picks "show art or not" by a height threshold, or overflows on some phones or locales.
---

# Content first, decoration in what is left

Checked 2026-12-04 on Flutter 3.x (a Welcome panel: art on top, title, tagline and steps at the bottom, a button below the panel).

## The problem with a threshold

`if (box.maxHeight < 560) dropArt` guesses the text height. It breaks both ways:
- Long translations or large text overflow above the threshold (seen: 150px overflow in English at 360x820).
- A tall phone loses the art when the threshold is set high to be safe.

Do not tune the number in widget tests: the test font draws each glyph as a square, so text wraps much more than with real fonts and the measured heights are pessimistic.

## The pattern

Let the layout measure: the text takes its natural height first, scrolling only when it is taller than the whole block, and the art gets what is left or nothing.

```dart
LayoutBuilder(
  builder: (context, box) => Column(
    crossAxisAlignment: CrossAxisAlignment.start,
    children: [
      Expanded(
        child: LayoutBuilder(
          builder: (context, rest) =>
              rest.maxHeight < Art.heightFor(rest.maxWidth) + 24
              ? const SizedBox.shrink()
              : const Align(alignment: AlignmentDirectional.topStart, child: Art()),
        ),
      ),
      ConstrainedBox(
        constraints: BoxConstraints(maxHeight: box.maxHeight),
        child: SingleChildScrollView(child: words),
      ),
    ],
  ),
)
```

- A non-flex child in a Column gets unbounded height; the `ConstrainedBox` caps it at the block, so the scroll view sizes to its content up to that.
- `Art.heightFor(width)` is computed from the art's own sizing rule (for tiles: rows x tile + gaps), so the art is never clipped.
- Avoid `IntrinsicHeight` here: a `LayoutBuilder` inside the art throws on intrinsic sizing.

## Test it with a sweep

One widget test per language x height (for example 4 long languages, 600 to 900 in steps of 40, width 360, `FakeViewPadding` for the system bars), asserting `tester.takeException()` is null. A one-off wider sweep (all languages, steps of 20) is worth running once after a layout change.
