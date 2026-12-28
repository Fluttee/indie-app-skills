---
name: flutter-keyboard-focus-dialogs
description: Make a Flutter flow work with the keyboard alone on desktop (type, Enter, Enter) and keep its confirm dialogs safe. Covers focusing a button that the same tap enables (a disabled button refuses focus), Enter and Space on the focused button, putting first focus on the safe choice, what Esc and the Android back button return from a dialog, closing your own open dialog (and only it, even under another one) when a timer or event ends the flow, a row menu (MenuAnchor) that works by key and by click, a reused window that keeps the last session's dialogs, a form dialog whose fields disappear when the on-screen keyboard opens on a phone in landscape, and a text field drawn as tall as the boxes beside it (a dense TextField stays one line tall, and the app theme draws its own border inside). Use when Enter does nothing after a step enables the next button, a confirm dialog submits on a stray Enter, a timed screen leaves a stale dialog on top, a SubmenuButton closes when clicked, or a field looks shorter than its neighbours.
---

# Keyboard flow, focus and dialogs

Checked on Flutter 3.50 stable (2026-11-16) in widget tests with `TargetPlatform.macOS`, and the field look in rendered test screenshots. Items marked "from source" were read in the framework code, not tested.

## Focus the button the step just enabled

A disabled button's focus node has `canRequestFocus == false`, so `requestFocus()` right after the `setState` that enables it is ignored. Ask after the frame:

```dart
void _focusAfterBuild(FocusNode node) {
  if (!usesHardwareKeyboard) return; // touch: no focus ring, no keyboard pop
  WidgetsBinding.instance.addPostFrameCallback((_) {
    if (mounted) node.requestFocus();
  });
}
```

Typical flow: field with `autofocus`, `onSubmitted` runs the check and focuses the next button, Enter on that button goes on. Enter and Space press the focused button through `ActivateIntent`, no extra shortcut needed.

## Confirm dialogs

- **First focus on the safe choice.** Give "Cancel" (or "Stay") `autofocus: true`, so a stray Enter does not submit. Tab and Shift+Tab move to the other button.
- **Esc** closes a dismissible dialog and `showDialog` returns `null`. With `barrierDismissible: false`, Esc does nothing (from source: the dismiss action checks it), but the Android back button still pops it with `null`. Treat `null` as "cancel" everywhere.
- **Focus comes back.** When the dialog route pops, focus returns to the node that had it, so a screen-level key listener with `autofocus` keeps working without code.

## Close your own dialog when the flow ends

A timer that submits while a confirm dialog is open leaves the dialog on top of the next screen. Close that dialog, not whatever is on top: `Navigator.pop()` pops the topmost route, which can be another dialog, a sheet or a page pushed above yours. Keep the dialog's own route and remove it:

```dart
VoidCallback? _closeAsking;

Future<T?> _ask<T>(WidgetBuilder builder) async {
  Route<Object?>? route; // one per call, so a stale route never leaks
  void close() {
    final open = route;
    if (open != null && open.isActive) open.navigator?.removeRoute(open);
  }
  _closeAsking = close;
  try {
    return await showDialog<T>(
      context: context,
      builder: (context) {
        route ??= ModalRoute.of(context);
        return builder(context);
      },
    );
  } finally {
    if (identical(_closeAsking, close)) _closeAsking = null;
  }
}

void _onTimeUp() {
  _closeAsking?.call();
  // then show the result
}
```

- `removeRoute` completes the `showDialog` future with `null`, so the caller takes its "cancel" path, and a dialog above it stays open (checked in a widget test that failed with `pop()`). It skips the exit animation (from source: an imperative removal goes to `remove`, not `pop`).
- `isActive` is false once the route is popping (from source: `_RouteEntry.isPresent` ends at `remove`), so a dialog the user is already closing is left alone.
- Keep the route in a local of each call, not a field: a dialog still animating out rebuilds and would write its old route back into a shared field after `finally` ran.
- Do not reuse a flag such as "exit dialog visible" that stays true while that dialog's own "Submit" button runs: the time-up path would then close the wrong thing.

## A form dialog in landscape with the on-screen keyboard

Checked 2026-12-28 with `material_ui` 1.14.0, in widget tests and on a Pixel 7a. About 200 dp is left above the keyboard, and about 165 dp for a password field, whose keyboard has a number row. With a pinned title and buttons, an `AlertDialog` then shows no field at all.

- `scrollable: true` scrolls the title with the content, but the `actions` stay pinned (72 dp with their padding). That was enough for the plain keyboard, not for the password one.
- When `MediaQuery.sizeOf(context).height - MediaQuery.viewInsetsOf(context).bottom` is small (280 was used), pass `actions: null` and put the same buttons last in the content, in an `OverflowBar`. Keep them pinned otherwise: always scrolling them hid Save in landscape with the keyboard closed.
- The field's own scroll runs before the dialog has finished shrinking (it animates its insets for 100 ms), so the field ends up out of view. Wrap the dialog in a `NotificationListener<ScrollMetricsNotification>` and call `Scrollable.ensureVisible(FocusManager.instance.primaryFocus!.context!, alignment: 0.5)` when `depth == 0` and `metrics.viewportDimension` changed.
- Compare `viewportDimension`, do not react to every notification: it also comes after a scroll by hand followed by a layout, and the form then jumps back.
- Test with the real sizes: set `tester.view.viewInsets` for each field, and check the field's rect against the scroll view's rect, not only `hitTestable()`.

## A row menu by key and by click

Checked 2026-12-17 with Flutter 3.50.1 in widget tests (macOS and Windows key sets), and in a real macOS window.

- `SubmenuButton` opens on hover or focus, and a click on it then closes it again, so a click (or a test's tap) seems to do nothing. For a short list, swap the items of the same menu instead: a `MenuItemButton(closeOnActivate: false)` that sets a flag, and `menuChildren` built from it.
- While the menu is open, let the screen's own `onKeyEvent` return `ignored`, or a letter or Return reaches both the menu and the list. Give focus back to the search field in the menu's `onClose`.
- Keep the item the menu was opened on, not its index: a list that refreshes under an open menu moves the selection.
- Return picks in the menu on key down, and the key still held then repeats into the list. Act on Return only when the event is not a `KeyRepeatEvent`.
- An overlay toggled by a key (a preview over the list) must not turn on with no row to show, or the first Escape closes something nobody sees.

## A row of filter chips

Checked 2026-12-17 with Flutter 3.50.1 in widget tests.

- To scroll the picked chip into view (`Scrollable.ensureVisible`), give each chip its own `GlobalKey`, kept in a map by filter. One key handed to whichever chip is picked rebuilds both chips as new elements, and the one just pressed loses keyboard focus.
- A row that scrolls sideways cuts a chip at its edge, which reads as part of a fixed button beside it. Fade the edge that hides more (a `ShaderMask` that follows the scroll position).

## A window that is hidden and shown again

A picker or palette that reuses one window and one `MaterialApp` keeps its `Navigator`, so a dialog left open shows again the next time. Give each opening its own `GlobalKey<NavigatorState>` as `navigatorKey`: the old navigator goes with its dialogs. Checked 2026-12-17 in widget tests.

## A field as tall as its neighbours

- A dense `TextField` in a `SizedBox`/`ConstrainedBox` of fixed height still draws its border one line tall: the decorator sizes its container from the content (only `expands: true` fills the height, and that needs `maxLines: null`).
- Draw the box yourself and put a borderless field inside:

```dart
Container(
  height: boxHeight,
  padding: const EdgeInsets.symmetric(horizontal: 8),
  alignment: Alignment.centerLeft,
  decoration: BoxDecoration(color: Colors.white, border: Border.all(color: borderColor)),
  child: TextField(
    decoration: const InputDecoration(
      isCollapsed: true,
      filled: false,
      contentPadding: EdgeInsets.zero,
      border: InputBorder.none,
      enabledBorder: InputBorder.none,
      focusedBorder: InputBorder.none,
      disabledBorder: InputBorder.none,
      hintText: 'Hint',
    ),
  ),
)
```

- Set every border. `InputDecoration.collapsed` only sets `border`; null `enabledBorder`/`focusedBorder` are filled from the app's `InputDecorationTheme`, which then draws its rounded border inside your box (seen in screenshots).
- Show focus with a `ListenableBuilder` on the field's `FocusNode` (thicker or coloured border), and wrap the box in a `GestureDetector(onTap: focusNode.requestFocus)` so a tap above or below the text line still focuses it. That tap only moves focus: if the field already has focus and the keyboard was dismissed, it does not reopen it (tapping the text does).
