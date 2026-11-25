---
name: flutter-childless-box-in-row
description: A childless DecoratedBox (or ColoredBox) inside a Row shrinks to 0 high and paints nothing, even inside a SizedBox with a height. Use when building a segmented progress bar, a color strip or any row of plain colored boxes in Flutter, or when such a bar is missing on screen while tests pass.
---

# A childless box in a Row is 0 high

Checked on Flutter 3.50 stable (2026-11-24): widget test with `tester.getSize` and on an Android phone.

## What happens

```dart
SizedBox(
  height: 8,
  child: Row(children: [
    Expanded(child: DecoratedBox(decoration: BoxDecoration(color: green))),
    ...
  ]),
)
```

- The `SizedBox` gives the `Row` a tight height of 8.
- The default `crossAxisAlignment: center` passes the children a loose height (0 to 8).
- A `DecoratedBox` or `ColoredBox` with no child takes the smallest size it is allowed: width from `Expanded` (tight), height 0.
- Result: the bar takes its space in the layout but paints nothing. Text-based widget tests still pass.

## Fix

Any of these:

- `Row(crossAxisAlignment: CrossAxisAlignment.stretch, ...)`: children get the full height. Best for a bar of segments.
- `Container(height: 8, decoration: ...)`: the explicit height makes it tight.
- `SizedBox.expand(child: DecoratedBox(...))` inside the `Expanded`.

## Test the size, not only the text

A finder on the label does not catch this. Check the painted size:

```dart
for (final box in tester.widgetList(find.byType(DecoratedBox))) {
  expect(tester.getSize(find.byWidget(box)).height, 8);
}
```

Run the test once without the fix to see it fail.
