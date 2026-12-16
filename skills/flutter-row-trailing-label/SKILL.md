---
name: flutter-row-trailing-label
description: Keep a short trailing label (a state, a count, a time) at the right edge of a Flutter list row while letting it wrap at large text sizes instead of overflowing. Covers why Expanded plus Flexible in one Row leaves a gap in the middle, and capping the trailing widget with a ConstrainedBox. Use when a row's right side overflows with a large font, or a fix with Flexible pulls the label away from the edge.
---

# A trailing label that stays at the edge

A list row is often `Row(avatar, Expanded(title), trailing)`. With a large font or a long translation, `trailing` (a state such as "Can't install", a duration) gets wider than the space left and the row overflows (`RenderFlex overflowed by N pixels`).

Checked on Flutter 3.50 stable (2026-11-14) in widget tests at `textScaleFactor` 2 and on an Android phone.

## Why Flexible is the wrong fix

Wrapping the trailing widget in `Flexible` stops the overflow, but:

- A `Row` splits its free space by flex before it lays out flexible children. `Expanded` (flex 1) and `Flexible` (flex 1) each get half, even when the trailing text needs far less.
- `Flexible` lets its child be smaller than its half (loose fit), but the `Expanded` title still only gets its half. The leftover space sits between them: the label lands mid-row, not at the right edge.
- Changing flex values only moves the gap.

## Cap the trailing widget instead

Leave the trailing widget inflexible and give it a maximum width. Inflexible children are laid out first, then `Expanded` takes everything left:

```dart
Row(
  children: [
    const Avatar(),
    const SizedBox(width: 12),
    Expanded(child: Text(title, maxLines: 1, overflow: TextOverflow.ellipsis)),
    const SizedBox(width: 12),
    // Large text wraps here instead of pushing past the edge.
    ConstrainedBox(
      constraints: BoxConstraints(
        maxWidth: MediaQuery.sizeOf(context).width * 0.4,
      ),
      child: Text(state, textAlign: TextAlign.end),
    ),
  ],
)
```

- Short labels keep their own width and sit at the right edge.
- Long labels wrap inside 40% of the screen; `textAlign: TextAlign.end` keeps the wrapped lines on the right. For a `Column` of lines, use `crossAxisAlignment: CrossAxisAlignment.end`.
- Pick the fraction so the title keeps room for a few characters at the largest text size.

- In a shared row that may sit in a narrow card, take the fraction of the row with a `LayoutBuilder` (`constraints.maxWidth * 2 / 3`), not of the screen. Not inside `IntrinsicHeight`: a `LayoutBuilder` has no intrinsic size.

## When the start of the row grows too

With another inflexible child at the start that also grows with the text (a big figure, then `Expanded(label)`, then a chip), a cap can still overflow. Keep `Flexible` there and align inside it: the label keeps only its half, but nothing overflows and the chip reaches the edge.

```dart
Flexible(
  child: Align(
    alignment: AlignmentDirectional.centerEnd,
    heightFactor: 1,
    child: chip,
  ),
)
```

## Test

The gap is easy to miss by eye when the label nearly fills its half. Compare right edges (checked 2026-12-16, Flutter 3.50):

```dart
expect(
  tester.getTopRight(find.byType(Chip)).dx,
  moreOrLessEquals(tester.getTopRight(find.byType(Row).first).dx),
);
```

The test font is wide, so a long label can fill its half and this passes on the broken code too. Use a short label or a wider view, and run it once on the old code to see it fail.

A widget test at a narrow width and large text catches the overflow:

```dart
tester.view.physicalSize = const Size(360, 800);
tester.view.devicePixelRatio = 1;
tester.platformDispatcher.textScaleFactorTestValue = 2;
addTearDown(tester.view.reset);
addTearDown(tester.platformDispatcher.clearTextScaleFactorTestValue);
```

## A shared button used in rows and alone

The same cap works for a small outlined button at the end of a row ("Install", "Read"). Checked on Flutter 3.50 stable (2026-11-24) in widget tests at text scale 2 and on an Android phone.

- Cap it only when it sits next to text. If the shared button always caps itself at 40%, a full-width use (a sheet action, an empty state) wraps for no reason. Give the widget a flag such as `inRow` and apply the `ConstrainedBox` only then.
- Let the label wrap: no `maxLines` and no ellipsis. A cut label ("Instal…") at large text is worse than a taller button.
- Keep `minimumSize` (for example 48x40) so the tap target stays the same at small text.

## An action button beside the row, under it at large text

Checked 2026-11-27 with Flutter 3.50.1 in widget tests and on macOS. A check list row with a fix button ("Check Now", "Allow"):

- Under the subtitle by default, the button makes each row tall and reads like a separate item. On a wide screen put it in `trailing`.
- At large text or on a narrow phone a trailing button squeezes the title. Move it under the subtitle there:

```dart
final beside =
    MediaQuery.textScalerOf(context).scale(14) < 14 * 1.3 &&
    MediaQuery.sizeOf(context).width >= 360;
ListTile(
  title: Text(title),
  subtitle: button == null || beside
      ? Text(result)
      : Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(result),
            Padding(padding: const EdgeInsets.only(top: 8), child: button),
          ],
        ),
  trailing: beside ? button : null,
)
```

- Use `textScalerOf(context).scale(size)`, not the deprecated `textScaleFactor`: a nonlinear scaler grows small text more than large text.
- Test both: one test at the default scale expects the button in `trailing`, one at `textScaleFactorTestValue = 1.5` expects it under the subtitle.
