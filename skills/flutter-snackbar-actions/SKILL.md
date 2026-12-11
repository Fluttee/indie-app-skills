---
name: flutter-snackbar-actions
description: SnackBar actions that navigate in Flutter, and how to widget test them. Covers the stale context when the SnackBar outlives the screen that showed it, how many frames to pump before a SnackBar action can be tapped, and why one `pump(duration)` does not finish a route animation. Use when a SnackBar has an action like "Retry", "Undo" or "Open settings", when a widget test cannot tap a SnackBar action, or when a test does not find a pushed screen. Also covers a persistent SnackBar (an offline bar) that must not block or eat other messages, and SnackBars shown from inside a modal bottom sheet or dialog, and two buttons (Undo and Send Now) on one SnackBar at large text.
---

# Flutter SnackBar actions

Checked 2026-11-16 with Flutter 3.50.0 in widget tests. On an Android 13 phone, the action opened its screen once (without popping the screen first).

## 1. Take the navigator before showing the SnackBar

`ScaffoldMessenger` sits above the `Navigator`, so a SnackBar stays on screen after the route that showed it is popped. An action that calls `Navigator.of(context)` with that route's context then uses a deactivated element, and the test fails with "Looking up a deactivated widget's ancestor is unsafe".

```dart
final navigator = Navigator.of(context); // before showSnackBar
ScaffoldMessenger.of(context).showSnackBar(
  SnackBar(
    content: Text(message),
    action: SnackBarAction(
      label: 'Set Key',
      onPressed: () => navigator.push(
        MaterialPageRoute<void>(builder: (_) => const TargetScreen()),
      ),
    ),
  ),
);
```

Test it: show the SnackBar, pop the screen, tap the action, then `expect(tester.takeException(), isNull)` and expect the target screen. That test failed with the old code and passed with the fix.

## 2. Pump before tapping an action

- Right after the frame that shows it, the SnackBar is still sliding in. `tester.tap(find.text('Undo'))` finds the text but the tap does nothing. Pump about a second first: `await tester.pump(); await tester.pump(const Duration(seconds: 1));`.
- After tapping an action that pushes a route, do the same before expecting the new screen. A single `pump(const Duration(seconds: 1))` right after the tap renders only the first frame of the route animation, so the new screen is not found yet. Use `pump()` then `pump(duration)`.
- Avoid `pumpAndSettle` when any screen in the tree shows an endless progress indicator: it times out.

## 3. Lists of SnackBar tests

- Override the services with fakes (`http`'s `MockClient` for HTTP errors) so each error path shows its own SnackBar text.
- Check both sides: the action shows for errors the user can fix, and `findsNothing` for generic errors.

## 4. A persistent SnackBar (offline bar)

Checked 2026-11-25 with Flutter 3.50.1 in widget tests (not yet on a device).

A SnackBar with a long `duration` used as a status bar (for example "Offline") sits at the front of the `ScaffoldMessenger` queue. The upside: the current `Scaffold` lifts it above its bottom bar or a pinned `bottomNavigationBar` button. The traps:

- A `showSnackBar` that does not hide first queues behind it, so the message never shows while the bar is up. Make every message call `hideCurrentSnackBar()` first (one helper for all).
- `hideCurrentSnackBar()` from another message closes the bar. Listen to `controller.closed` and show the bar again while the state still holds. It queues behind the new message.
- `controller.close()` hides the *current* SnackBar, not necessarily this one. Track `SnackBar.onVisible` and only close when the bar is visible. If it is still queued when the state clears, hide it from `onVisible`.
- Closing animates: a quick off, on, off sequence can find the old controller still set and show nothing. Clear the field in `closed` only when it still holds the same controller, then re-check the state.
- Show it after the first frame (post-frame callback), because `ref.listenManual(..., fireImmediately: true)` in `initState` fires before the widget is built.
- Give it an explicit `backgroundColor`. A theme SnackBar background of "ink" flips to a light color in dark mode, while fixed light text stays light.

## 5. A message from inside a modal sheet or dialog

Checked 2026-11-26 with Flutter 3.50.1 in widget tests and on an Android phone.

The app's `ScaffoldMessenger` shows its SnackBar on the page's `Scaffold`, under the modal barrier: a message from a bottom sheet or dialog ("Saved", "Couldn't share") is hidden behind it. Give the sheet its own messenger:

```dart
// Inside the sheet: shows the messages of [messengerKey] over [child].
ScaffoldMessenger(
  key: messengerKey,
  child: Stack(
    children: [
      child,
      Positioned.fill(
        // A Scaffold takes every tap, even where it shows nothing.
        child: IgnorePointer(
          child: MediaQuery.removePadding(
            context: context,
            removeTop: true, removeBottom: true, removeLeft: true, removeRight: true,
            child: const Scaffold(
              backgroundColor: Colors.transparent,
              primary: false,
              resizeToAvoidBottomInset: false,
            ),
          ),
        ),
      ),
    ],
  ),
)
```

Then pick the messenger when the message is ready, not when the action starts:

- Sheet closing (an action that pops it, a drag, Back): `ModalRoute.of(context)?.animation?.status.isForwardOrCompleted` is false. Use the page's messenger (taken before the await), or the message leaves with the sheet.
- Sheet too short (a phone in landscape): a floating SnackBar taller than its `Scaffold` asserts "Floating SnackBar presented off screen". Check `messengerKey.currentContext?.size?.height` and fall back to the page's messenger below a minimum (120 logical px worked for a few lines).
- `IgnorePointer` also blocks a `SnackBarAction` in the sheet's messages (follows from `IgnorePointer`, not tested). Keep messages with actions on the page's messenger.

A simpler option, checked 2026-12-11 with Flutter 3.50.1 in widget tests and an Android release build: when the message is one short line with no action, such as "No ad right now" after a rewarded ad, show it as a line inside the sheet (`Semantics(liveRegion: true, container: true, label: text, excludeSemantics: true)` around it) instead of a SnackBar. This also covers a sheet that closes for the action and opens again after it, such as a non-dismissible "no moves left" sheet that closes to play an ad. Pass the message into the sheet that opens again, because a SnackBar shown between the two would sit under the new sheet. Test it with `find.descendant(of: find.byType(BottomSheet), matching: find.text(message))`. A plain `find.text` also finds a SnackBar hidden under the sheet, so that test passes even when the bug is there.

## 6. Buttons pinned at the bottom of a full-screen page

Checked 2026-11-28 with Flutter 3.50.1 on an Android phone.

A floating SnackBar sits at the bottom of the `Scaffold`, so it covers buttons that end the body's `Column` (a guide's Next / Finish) for its whole duration. Put those buttons in `Scaffold.bottomNavigationBar` instead: the Scaffold lays a SnackBar out above that slot.

```dart
Scaffold(
  body: SafeArea(child: <content>),
  bottomNavigationBar: SafeArea(
    top: false,
    child: Center(
      heightFactor: 1, // only as tall as the buttons
      child: ConstrainedBox(
        constraints: const BoxConstraints(maxWidth: <max width>),
        child: Padding(
          padding: const EdgeInsets.fromLTRB(24, 12, 24, 20),
          child: Column(mainAxisSize: MainAxisSize.min, children: <buttons>),
        ),
      ),
    ),
  ),
)
```

- The body loses the same height it lost when the buttons ended its `Column`, so a short screen or large text behaves as before. Give the body its own scroll for those.
- The keyboard covers the slot instead of squeezing the body further (the Scaffold takes the larger of the keyboard and the slot, not both; from the layout, not measured).

## 7. Two buttons on one SnackBar (Undo and Send Now)

Checked 2026-12-09 with Flutter 3.50.1 in widget tests, in 13 languages at large text (not yet on a device).

`SnackBar` takes one `action`. A second button put in `content` beside the text, with the first left as the action, worked at the usual size but not on a phone at large text: the text shrank to about 70 px and the `Row` overflowed by 17 px. What worked:

- Put both buttons in `content` and set no `action`, so they wrap together. Style them as the action is: `TextButton.styleFrom(foregroundColor: theme.snackBarTheme.actionTextColor ?? theme.colorScheme.inversePrimary)`.
- Each `onPressed` hides the bar first (`messenger.hideCurrentSnackBar(reason: SnackBarClosedReason.action)`), then runs its work; a follow-up message ("Not sent") comes after.
- Lay them out with a `LayoutBuilder`: beside the text (`Row(children: [Expanded(child: text), ...buttons])`) when `maxWidth >= <beside width> * textScale`, where `textScale = MediaQuery.textScalerOf(context).scale(14) / 14`; otherwise `Column(crossAxisAlignment: stretch, children: [text, Wrap(alignment: WrapAlignment.end, children: buttons)])`. 360 logical px worked for a two-line message with two short buttons.
- Test it per language at large text: no overflow, and the message `Text` keeps a minimum width (`tester.getSize(message).width > 100`).
