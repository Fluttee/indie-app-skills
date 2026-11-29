---
name: flutter-list-multi-select
description: A Flutter list whose rows a long press selects, to act on several at once (remove, move, share), in the Material way. Covers the selection state, the bar that replaces the screen's main button, back ending the selection, a Tooltip in a row taking the long press on touch, a ListTile long press counting as a tap, rows that cannot be selected, and widget tests that hold the wrong spot. Use when adding multi-select to a list, or when a long press on part of a row does nothing on a phone.
---

# Long press multi-select in a Flutter list

Checked 2026-11-29 to 2026-11-30 with Flutter 3.50.1, in widget tests and on an Android phone.

## The pattern

- Keep the picked ids in a `Set` in the screen's `State`. Selecting means the set is not empty, so there is no separate flag to keep in sync.
- Row, not selecting: tap does the row's normal action, long press adds the row to the set.
- Row, selecting: tap toggles the row, long press does nothing (`onLongPress: null`), the trailing widget becomes a `Checkbox`, and `ListTile.selected` shows the pick.
- Hide row controls that act on one row (an edit pencil, a remove button) while selecting. A tap picks the row then.
- A bar replaces the screen's main button while selecting: Cancel (an X with a tooltip), "N selected", and the action. Turn the action off while another change runs.
- Drop ids whose rows are gone (removed elsewhere, the list reloaded). Otherwise the count is wrong and the action sends stale ids.
- Ask once for the whole action, run the items together (`Future.wait`), reload the list once, then show one message that counts the results. Say how many failed rather than one message per item.
- End the selection once the action ran, whatever the result. Keep it when the user cancels the question.

## Back ends the selection

```dart
PopScope(
  // On a wide window the section may be hidden but still built
  // (an IndexedStack): it must not hold back the pop then.
  canPop: !selecting || !Visibility.of(context),
  onPopInvokedWithResult: (didPop, _) {
    if (!didPop) endSelection();
  },
  child: ...,
)
```

`Visibility.of` reads the scope `IndexedStack` puts around each child. `TickerMode` does not work here. More in `flutter-adaptive-list-detail`, "Back handling inside a hidden section".

## A Tooltip in the row takes the long press (touch)

On touch, `Tooltip` shows on a long press by default (`TooltipTriggerMode.longPress`). Inside a `ListTile` with `onLongPress`, the tooltip's recognizer wins the gesture arena when the press lands on the tooltip's child. A long press on that part of the row shows the tooltip and does not select. On the phone this looked like "long press works on the name but not on the subtitle".

Fix: `triggerMode: TooltipTriggerMode.manual` on tooltips inside selectable rows. Per the `RawTooltip.triggerMode` docs and source, the mode does not affect mouse devices, so hover still shows the tooltip on desktop. Touch users lose the tooltip there, so do not hide anything essential in it.

An `IconButton`'s `tooltip` inside the row is not a problem: the button has its own long press handling, and it is hidden while selecting anyway.

## ListTile details

- A `ListTile` with `onTap` and no `onLongPress` treats a long press as a tap. For a row that cannot be selected (the current device, the signed-in account), a long press runs its tap action. In a test, expect that action's dialog, then close it.
- Give unselectable rows `onTap: null` while selecting, so a tap neither toggles them nor opens their action.

## Widget tests

- Hold every part of a row, not only the title: `tester.longPress(find.textContaining('<subtitle prefix>').first)`. A test that long-presses only the title text passed while the subtitle's Tooltip swallowed the gesture on the phone.
- Test: long press selects and a tap adds one more; Cancel ends it; untoggling the last one ends it; back ends it without leaving the screen; an unselectable row stays unselected; the action asks once and runs all ids; the message for some failed and for all done.
- On a wide window with an `IndexedStack`: select, switch sections, send Escape, and expect the screen gone.
- Run each new test against the old code once to see it fail.
