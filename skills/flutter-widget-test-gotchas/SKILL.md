---
name: flutter-widget-test-gotchas
description: Small Flutter widget-test traps that make a tap do nothing or a test time out. Covers a button that a ValueListenableBuilder enables one frame after enterText, taps below the fold, pumpAndSettle timing out on a spinner behind a dialog, and Semantics labels that merge into one node. Use when a widget test taps a button and nothing happens, when pumpAndSettle times out with a dialog open, or when find.bySemanticsLabel finds one big label instead of each item.
---

# Flutter widget-test gotchas

Checked 2026-11-27 with Flutter 3.50.1 in widget tests (`flutter test`), unless a point says otherwise.

## 1. Pump once after `enterText` before tapping a button it enables

A Save button wrapped in `ValueListenableBuilder` on a `TextEditingController` (enabled when the text is not empty or differs from the saved value) rebuilds in the next frame. `enterText` does not pump, so a tap right after it hits the still disabled button and nothing happens, with no error.

```dart
await tester.enterText(find.byType(TextField), 'value');
await tester.pump(); // the button turns on in this frame
await tester.tap(find.widgetWithText(FilledButton, 'Save'));
await tester.pumpAndSettle();
```

## 2. Scroll the target into view before tapping it

In a `ListView` or long `SingleChildScrollView`, a widget below the 800x600 test screen is found but the tap lands off screen ("the widget would not receive pointer events" warning) and does nothing. Call `await tester.ensureVisible(finder)` first, and again before a second tap if the layout changed in between (a dialog closed, a section grew).

## 3. `pumpAndSettle` times out while a dialog is open over a spinner

If the screen sets a busy flag that shows a `CircularProgressIndicator` before it awaits a confirm dialog, the endless animation keeps scheduling frames and `pumpAndSettle` throws a timeout while the dialog is up. Fixes, best first:

- Use a separate flag while the dialog is open (for example `_asking`) that blocks double taps but shows no spinner; set the busy flag only after the user confirms.
- In the test, `await tester.pump(const Duration(milliseconds: 300))` instead of `pumpAndSettle` while the spinner shows.

See also `flutter-snackbar-actions` (any endless indicator in the tree breaks `pumpAndSettle`).

## 4. A `Semantics` label merges up unless it is its own node

`Semantics(label: ..., child: ...)` without `container: true` can be merged into the nearest ancestor node, so a grid of cells (or a group of radio cards under a labelled wrapper) is read as one long label and `find.bySemanticsLabel('<one cell>')` finds nothing. Give each item `Semantics(container: true, label: ..., excludeSemantics: true, child: ...)`; use `excludeSemantics` only when the label already says everything the child texts said. Seen in two screens; the merge itself is documented Flutter behavior, not re-tested in isolation.
