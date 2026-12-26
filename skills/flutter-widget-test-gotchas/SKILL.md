---
name: flutter-widget-test-gotchas
description: Small Flutter widget-test traps that make a tap do nothing or a test time out. Covers a button that a ValueListenableBuilder enables one frame after enterText, taps below the fold, pumpAndSettle timing out on a spinner behind a dialog, Semantics labels that merge into one node, mocked EventChannel events that never arrive, a pull to refresh that never fires, Hive writes that hang, a pending timer after navigation or from a staggered animation, a target hidden under a floating bar, a drag that loses its first step to onPanStart, modal sheets that Back closes or that overflow a short screen, a finder index that changes when a Stack reorders its children, and an arrow key that resets the text typed with enterText. Use when a widget test taps a button and nothing happens, when pumpAndSettle times out with a dialog open, or when find.bySemanticsLabel finds one big label instead of each item, when a MockStreamHandler event does not reach the listener, or when a fling does not call RefreshIndicator.onRefresh.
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

An attention pulse you add yourself (a ring or glow that guides the user) has the same effect if it repeats forever. Give it an end: `controller.repeat(reverse: true, count: 6)` pulses three times and stops, so `pumpAndSettle` waits out the few seconds and every existing test keeps working. With `reverse: true` and an even count the value ends where it started. Draw it still when `MediaQuery.disableAnimationsOf(context)` is true (verified 2026-12-10, Flutter 3.50.1).

## 4. A `Semantics` label merges up unless it is its own node

`Semantics(label: ..., child: ...)` without `container: true` can be merged into the nearest ancestor node, so a grid of cells (or a group of radio cards under a labelled wrapper) is read as one long label and `find.bySemanticsLabel('<one cell>')` finds nothing. Give each item `Semantics(container: true, label: ..., excludeSemantics: true, child: ...)`; use `excludeSemantics` only when the label already says everything the child texts said. Seen in two screens; the merge itself is documented Flutter behavior, not re-tested in isolation.

## 5. A looping animation never settles: turn on reduced motion in the test

A screen with a repeating `AnimationController` (an onboarding scene, a shimmer) makes `pumpAndSettle` time out. If the widget shows a still frame when `MediaQuery.disableAnimationsOf(context)` is true (it should, for users with reduced motion), the test can turn that on for the whole app:

```dart
tester.platformDispatcher.accessibilityFeaturesTestValue =
    const FakeAccessibilityFeatures(disableAnimations: true);
addTearDown(tester.platformDispatcher.clearAccessibilityFeaturesTestValue);
```

Keep one test without it that pumps fixed durations (`pump(const Duration(seconds: 3))`) and checks `tester.takeException()` is null, so the moving path is still covered.

When the loop sits on the first screen (a rippling play button on home), most test files hang at once, and turning reduced motion on everywhere would also stop the one-shot animations other tests check. Give the looping widget a test-only switch instead, set for every test file in `test/flutter_test_config.dart`, and cover the loop in its own test that sets it back (verified 2026-12-20, Flutter 3.50.1: 39 hanging tests passed again):

```dart
// In the widget
@visibleForTesting
static bool still = false; // checked next to MediaQuery.disableAnimationsOf

// test/flutter_test_config.dart
Future<void> testExecutable(FutureOr<void> Function() testMain) async {
  <LoopingWidget>.still = true;
  await testMain();
}
```

The loop's own test sets the switch to false in `setUp` and back to true in `tearDown`, pumps a few seconds and checks `tester.hasRunningAnimations`.

## 6. A pushed route needs two pumps when you cannot settle

With an endless spinner on the new screen, `pump(const Duration(seconds: 1))` right after the tap that pushes the route finds nothing: the route's first frame only builds it. Pump once with no duration, then once with the transition's length:

```dart
await tester.tap(find.text('Open'));
await tester.pump(); // the route's first frame
await tester.pump(const Duration(seconds: 1)); // its transition
```

Checked 2026-11-28 with Flutter 3.50.1.

## 7. A mocked EventChannel: block bodies, and deliver events on the real clock

`setMockStreamHandler(channel, MockStreamHandler.inline(onListen: ...))` fakes a plugin's event stream. Two traps:

- An arrow body returns its value, and the mock sends that back as the reply to `listen`: `onListen: (_, events) => sink = events` fails with `PlatformException(error, Invalid argument: Instance of 'MockStreamHandlerEventSink')`, reported as a test failure. Use block bodies for `onListen` and `onCancel`.
- In a `testWidgets` body (fake clock), `sink.success(x)` never reaches the Dart listener, however many `pump`s follow. Send it inside `tester.runAsync`, then pump:

```dart
await tester.runAsync(() async {
  sink!.success(null);
  await Future<void>.delayed(const Duration(milliseconds: 20));
});
await tester.pump();
```

Clear the mock in `tearDown` with `setMockStreamHandler(channel, null)`. Checked 2026-11-29 with Flutter 3.50.1.

## 8. A pull to refresh that does not fire: the fling is too short for the view

`RefreshIndicator` refreshes only when the pull covers about a quarter of the scrollable's height. A test view made tall (for example 3000 px, so a long page builds) needs a pull over 700 px: `tester.fling(finder, const Offset(0, 400), 1000)` shows the indicator but never calls `onRefresh`.

- Pump that test at a phone size (for example `Size(400, 900)`), or fling about half the view's height.
- On a short page, give the list `AlwaysScrollableScrollPhysics`, or there is nothing to pull.

Checked 2026-11-29 with Flutter 3.50.1.

## 9. Hive boxes: do storage writes inside `runAsync`

Checked 2026-11-30 with Flutter 3.50.1 and `hive_ce`. A box opened in memory works in widget tests, but a write awaited in the fake-async `testWidgets` body can hang.

- Run seeding and checks that write inside `await tester.runAsync(() async { ... })`.
- For a tap that triggers a write, tap inside `runAsync` too and wait a few ms there (`await Future<void>.delayed(const Duration(milliseconds: 20))`) before `await tester.pumpAndSettle()`.

## 10. A `Future.delayed` after navigation leaves a pending timer

Checked 2026-11-30 with Flutter 3.50.1. App code that schedules a delay after a route change (for example a review prompt 1 s later) makes the test fail with "A Timer is still pending even after the widget tree was disposed", unless the test pumps past it. Schedule such a delay only when there is something to do after it (a condition checked first), so most flows start no timer.

A staggered entry animation (each item waits a little before it moves) hits the same failure if it waits with `Future.delayed` before `controller.forward()`. Make the wait part of the animation instead: one controller of `delay + duration`, read through `Interval(delay / total, 1)`. No timer, and `pumpAndSettle` waits for it like any animation (used 2026-12-10, Flutter 3.50.1).

## 11. `scrollUntilVisible` can leave the target under a floating bar

Checked 2026-11-30 with Flutter 3.50.1. After `tester.scrollUntilVisible`, the target can sit under a floating bottom bar, and the tap hits the bar. Follow it with `await tester.ensureVisible(finder)` and `await tester.pumpAndSettle()` before tapping.

## 12. Going to the background and back: one lifecycle step at a time

Checked 2026-11-30 with Flutter 3.50.1. With an `AppLifecycleListener` in the app, `handleAppLifecycleStateChanged(AppLifecycleState.paused)` then `(AppLifecycleState.resumed)` fails its assert "Invalid state transition from paused to resumed". Send every step, as the platform does: `inactive`, `hidden`, `paused`, then `hidden`, `inactive`, `resumed`, and pump after the last one.

## 13. A drag loses its first step: the move past the slop goes to `onPanStart`

Checked 2026-12-10 with Flutter 3.50.1. With `GestureDetector(onPanDown: ..., onPanUpdate: ...)`, the first `gesture.moveTo` that passes the drag slop is reported to `onPanStart` (its `localPosition` is where the finger is), not to `onPanUpdate`. Code that tracks the finger only in `onPanUpdate` misses that position: a chain or path drawn across cells loses the first cell it enters, in the app as in the test. Handle the position in both:

```dart
onPanStart: (d) => move(d.localPosition),
onPanUpdate: (d) => move(d.localPosition),
```

## 14. A modal sheet that must not close: Back still closes it

Checked 2026-12-10 with Flutter 3.50.1. `showModalBottomSheet(isDismissible: false, enableDrag: false)` blocks the barrier and the drag, but Android Back (`tester.binding.handlePopRoute()` in a test) still pops it with a null result. Wrap the sheet's content in `PopScope(canPop: false)`; `Navigator.pop(context, choice)` from its buttons still works.

## 15. A modal sheet overflows on a short screen

Checked 2026-12-10 with Flutter 3.50.1. A modal bottom sheet is at most 9/16 of the screen height by default. On the 800x600 test screen, a sheet with a title, a row of cards and two buttons overflowed ("A RenderFlex overflowed by 14 pixels"). Pass `isScrollControlled: true` (the sheet can grow to the full height) and put the content in a `SingleChildScrollView` (it scrolls when even that is not enough).

## 16. `find.byType(X).at(i)` follows the paint order, which can change mid-gesture

Checked 2026-12-10 with Flutter 3.50.1. A board that moves its picked tiles to the end of a `Stack` (so a picked tile's glow is not covered by the tiles painted after it; keyed children keep their state) also reorders `find.byType(TileFace)`. After the first touch, `at(1)` is another cell, and a drag aimed there silently misses. Read every target's position (`tester.getCenter`) before the gesture starts.

## 17. An arrow key after `enterText` puts the old text back

Checked 2026-12-17 with Flutter 3.50.1, with a bare `TextField` too. `tester.sendKeyEvent(LogicalKeyboardKey.arrowDown)` after `tester.enterText(field, 'new')` resets the field to the text it had before. It is the test, not the app. Leave the key out of a test that checks the typed text, or check arrow keys in a test of their own.

## 18. Look at a widget without a device: render it to a PNG

Checked 2026-12-17 with Flutter 3.50.1. Wrap the app in a `RepaintBoundary` with a key, then `boundary.toImage(pixelRatio: 2)` and `toByteData(format: png)` inside `tester.runAsync`. Set `tester.view.physicalSize` to the real window.

- Text shows as boxes until a real font is loaded (`FontLoader`, inside `runAsync`) **and** the theme names it: `textTheme.apply(fontFamily: ...)`, plus the text styles of the button and menu themes. Loading a file under the name `Roboto` alone changed nothing when the theme had no family.
- Load the icon font as `packages/<package>/<family>`.
- A monospace style that names system fonts (`Menlo`, `Consolas`, `monospace`) stays boxes too: no system font exists in a test. Load a mono font file under that family, or leave code out of the sample data (2026-12-18).
- A whole app screen renders the same way, for a store or landing picture with made-up data: reuse the screen test's fake view models and provider overrides (import them by relative path from a script outside `test/`, so the suite skips it), and pass the app's own theme with the font applied. Checked 2026-12-18 with Flutter 3.50.1 on a phone Home screen at 402x874, 3x.
- App theme with no font family (it relies on the system font)? Leave the app alone and fix the text just before the capture: walk the render tree from `tester.binding.renderViews.single`, and for each `RenderParagraph` whose `text.style?.fontFamily` is null, wrap its `text` in a `TextSpan` with the loaded family, then `pump()` once. Do the same for `RenderEditable` (typed text and `SelectableText`). Button labels need the font earlier, in the theme the capture passes in: the wide test font overflows a button's `Row` at the first layout, which fails the test before the capture. Do the same for emoji runs with a loaded emoji font (`/System/Library/Fonts/Apple Color Emoji.ttc` on macOS). Overriding the `FlutterTest` family did not work. A Cupertino time wheel asks for `CupertinoSystemText` and `CupertinoSystemDisplay`: load a font under those names too (2026-12-24, Flutter 3.50.4).
- `debugDisableShadows = false` during the capture draws real shadows. Set it back to `true` in a `finally`, or the test fails.
- Set `tester.view.display.size` and `devicePixelRatio` too, not only `tester.view`: code that reads `View.of(context).display` to tell a phone from a tablet takes the default test display for a tablet. Reset with `tester.view.display.reset`.
- Fail the capture when a `RawImage` still has a null `image`: a picture that did not load is a blank area that is easy to miss among many images.
- With a router, `push` a child screen over Home instead of `go`, or its back button is missing from the picture.
- Good for spotting a hint that drops out in a longer language. It does not replace a look at the real window: shadows are drawn as solid borders by default, and the font is not the system's.

## More

- A static future chain that hangs the next test, and the `Expando` fix: [references/serialise-async-across-tests.md](references/serialise-async-across-tests.md)

## 19. Do not run several `flutter test` commands at once in one project

To speed up a big suite, three `flutter test` processes were started together. One ran, two stopped before any test: `Failed to change install names in LocalFile` and `Failed to code sign binary ... build/native_assets/macos/<name>.dylib: No such file or directory`. They all write `build/native_assets`. Run one command with more workers instead: `flutter test -j <cores>`. Checked 2026-12-22 on macOS, in a project with a plugin that has native assets.

If the suite must be split in two processes, start the second about 25 seconds after the first, once the first has written its native assets. Both halves then passed (2026-12-26, macOS, one project).

## 20. `AnimatedSwitcher` with keyed children crashes on fast taps: test it

Checked 2026-12-22 with Flutter 3.50.1. The default `transitionBuilder` keys the fade by the child's key, and only the outgoing entry that matches the current child is dropped. Switching A, B, A, B faster than the fade leaves two outgoing "A" entries: "Duplicate keys found". `pumpAndSettle` between taps hides it.

- Test: tap back and forth 4 times with `pump()` then `pump(const Duration(milliseconds: 40))`, and check `tester.takeException()` is null each time.
- Fix: a builder with no key, so each entry gets its own: `transitionBuilder: (child, a) => FadeTransition(opacity: a, child: child)`. Make it a top-level function, or every rebuild updates all entries.

## 21. No overflow error does not mean large text fits

Checked 2026-12-22 with Flutter 3.50.1. At `tester.platformDispatcher.textScaleFactorTestValue = 3`, a screen of fixed boxes (tiles, day cells) passed `takeException()` while its numbers were cut ("16" shown as "1"): text clips inside a fixed box without an error. Render it to a PNG (point 18) and look. Where the boxes cannot grow, limit the scale with `MediaQuery.withClampedTextScaling(maxScaleFactor: 1.3)`.

## 22. An `AnimatedSwitcher` hides the last change of the child it replaces

Checked 2026-12-23. One state change that both updates screen A (the last move's merge, the final score) and switches to screen B under another key never shows A's update: the outgoing child is the old widget, faded out as it was. In the app it looks like the result cuts in the moment the finger lifts.

- Fix: save the result at once, but keep A on screen with the new state for the length of its effect (a `Timer` held in the state, cancelled in `dispose`), then switch. A state opened already finished goes straight to B.
- A stays mounted longer, so delayed work it queued before (a hint dialog after 900 ms) can now open over B. Check "still playing" again after the delay, not only `mounted`.
- Test: pump the hold in 100 ms steps, not one big `pump`. A tween started by the change is still at its first value after a single long pump, because its first frame only starts it.

## 23. Confetti never settles

Checked 2026-12-24 with Flutter 3.50.1 and the `confetti` package. `pumpAndSettle` times out once a `ConfettiWidget` plays, even after its duration. Turn on reduced motion (point 5) and skip the confetti then, or pump fixed steps.

## 24. A page under another route may not be laid out

Checked 2026-12-24 with Flutter 3.50.1. A route below an opaque one is built but offstage: what its `LayoutBuilder` builds (an ad slot that loads at a known width) does not exist until the page shows. Expect that load only after the page above closes.

## 25. A device screenshot can hold the frame before

Checked 2026-12-24 on an iPad simulator (iOS 27.0). `binding.takeScreenshot` right after `pumpAndSettle` still showed a strip of the outgoing page. A `pump(const Duration(milliseconds: 500))` before the shot fixed it (iPhone simulator, same day).

## 21. A dialog opened from `MaterialApp.builder` throws, and a test with `home:` hides it

Checked 2026-12-24 with Flutter 3.50.4. A lifecycle widget placed in the `builder` of `MaterialApp.router` sits above the Navigator, so `showDialog(context: context)` from it throws "Navigator operation requested with a context that does not include a Navigator". A widget test that puts the same widget in `home:` passes, because there it sits below the Navigator. Pump such a widget through the app's real `builder` in its test. In the app, use the context of the root navigator key.

## 26. Play every level of a game by touch in a widget test

Checked 2026-12-26 with 130 levels, about 1 minute in all. Finds what a rules-only bot cannot: a drag that does not register, a hint or win dialog that does not open, a layout error on one level.

- Pump the real screen for each level with the earlier levels marked won. Let a bot pick the move from the state, then play it with `startGesture`, `moveTo` over each cell and `up`. Expect the move count to go up by one after every drag.
- Close a dialog over the board (`ModalRoute.isCurrentOf` is false) and record its texts, to see that each new mechanic explains itself on its first level only.
- Split the levels over a few test files that import the same `main` with a shard number, in ONE `flutter test -j 4` (point 19).
- For difficulty use a weaker bot that sees a random quarter of the moves, 30 or more runs a level. A bot that sees every move won 92 to 100% on levels where the weaker one won 30 to 57%. Print the win rate by move limit: a flat curve means a bad starting board (change it), a rising one means too few moves.

## 27. A small button inside a tappable card: test the disabled state and the semantics

Checked 2026-12-26 with Flutter 3.50.4, on a text button inside a card wrapped in an `InkWell`.

- While the button is disabled (`onPressed: null`, for example during loading), it takes no tap, so the tap goes to the card and opens it. Keep a no-op handler while loading. Test: tap the button in its loading state and check the card's `onTap` did not run.
- `MergeSemantics` around the card swallows the inner button: a screen reader gets one node and cannot reach the button. Keep the button outside the merged part. Test: find the button's own semantics node.
