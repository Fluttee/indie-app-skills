---
name: flutter-slider-in-scroll-view
description: Stop a Flutter Material Slider inside a vertical scroll view (a settings list) from changing its value when the user rests a finger on the track and then scrolls the page. Covers the cause (the tap recognizer's 100 ms press timeout), the one-line fix with `allowedInteraction`, the trade-off of each SliderInteraction mode, and a widget test that fails without the fix. Also covers a text size slider in a bottom sheet that moves away from the finger as the sheet grows. Use when users report a slider value jumping while they scroll, or when placing a Slider in a ListView, CustomScrollView, settings page or bottom sheet.
---

# Slider in a scroll view: a held press then a scroll changes the value

Verified 2026-12-10 with Flutter 3.50.1 and `material_ui` 1.11.0 (the Material library split from the SDK; its `Slider` matches the SDK one), on an iOS 27 simulator and in widget tests.

## Symptom

On a page that scrolls vertically, the user presses on a slider track, waits a moment, then drags up or down to scroll. The page scrolls, but the slider value jumps to where the finger first landed. A quick swipe (moving right after touching) does not trigger it, so the bug looks random.

## Cause

`Slider` puts a `HorizontalDragGestureRecognizer` and a `TapGestureRecognizer` in one arena team. With the default `SliderInteraction.tapAndSlide`:

- `TapGestureRecognizer` calls `onTapDown` once the pointer has stayed down for `kPressTimeout` (100 ms), even while the arena is still open.
- The slider's tap-down handler starts an interaction and calls `onChanged` with the value under the finger.
- The scroll view's vertical drag then wins the arena, but nothing restores the old value.

When the slider drives a layout-wide setting (a text scale), the whole page also resizes in the middle of the scroll.

## Fix

Set `allowedInteraction` on the slider (or on `SliderThemeData` for every slider in the app):

```dart
Slider(
  value: value,
  onChanged: onChanged,
  // A press held past the tap timeout before scrolling the page would
  // otherwise jump the value to the finger.
  allowedInteraction: SliderInteraction.slideOnly,
)
```

| Mode | Held press then scroll | What the user loses |
| --- | --- | --- |
| `tapAndSlide` (default) | value jumps | nothing |
| `slideOnly` | value kept | tapping a point on the track no longer jumps there; a sideways drag anywhere moves the value relative to its current position |
| `slideThumb` | value kept | only the thumb can be dragged (like an iOS `UISlider`), so the touch target is smaller |
| `tapOnly` | value jumps | dragging |

`slideOnly` keeps the whole track as a drag target. A sideways drag still sets the value (checked on the simulator: dragging left 60 px moved a text scale slider from 1.25 to 1.15, and dragging back restored 1.25).

## Widget test that fails without the fix

```dart
final slider = find.descendant(
  of: find.byKey(const Key('<slider key>')),
  matching: find.byType(Slider),
);
await tester.ensureVisible(slider);
await tester.pumpAndSettle();

final gesture = await tester.startGesture(
  tester.getRect(slider).centerLeft + const Offset(40, 0),
);
await tester.pump(const Duration(milliseconds: 300)); // past kPressTimeout
for (var i = 0; i < 10; i++) {
  await gesture.moveBy(const Offset(0, -10));
  await tester.pump(const Duration(milliseconds: 16));
}
// Still before lifting, or the page flings and the slider leaves the built list.
await tester.pump(const Duration(milliseconds: 300));
await gesture.up();
await tester.pumpAndSettle();
expect(<saved value>, <value before>);
```

- Without the fix the value changed (1.0 to 0.5 in the checked test). With `slideOnly` it stays.
- Lifting the pointer while it still moves flings the scroll view, so a later `ensureVisible(slider)` can fail with `Bad state: No element`. Hold still before `up()`, and scroll back with `scrollUntilVisible(slider, -100)` before the next step.
- A hold shorter than 100 ms does not reproduce the bug: keep the pump past `kPressTimeout`.

## A text size slider in a bottom sheet

Verified 2026-12-17 in a widget test and on an iOS 27 simulator.

A bottom sheet is anchored to the bottom edge. When its slider changes the app's text scale, the sheet's own text grows too, the sheet gets taller, and the slider moves up, away from the finger dragging it. Keep the sheet at the text size it opened with, and let only the page behind it change:

```dart
final textScaler = MediaQuery.textScalerOf(context); // read once, on opening
showModalBottomSheet<void>(
  context: context,
  builder: (context) => MediaQuery(
    data: MediaQuery.of(context).copyWith(textScaler: textScaler),
    child: const <OptionsSheet>(),
  ),
);
```

- Theme changes still reach the open sheet, since the app's theme sits above the navigator.
- Test it: drag to the end, then expect the slider's `getTopLeft(...).dy` to be unchanged and the page's `MediaQuery.textScalerOf` to have the new scale.
- An app-wide setting placed in a sheet of session-only options needs its own group heading, so the user knows which ones stay.
