---
name: flutter-floating-bottom-dock
description: Flutter phone layouts with a search field or composer floating at the bottom over a scrolling list (Scaffold extendBody), with a fade above it, rising with the keyboard, maybe with a banner ad under it. Covers why a gradient fade vanishes when the keyboard opens or an ad shows, a fixed-height fade painter with pass-through taps, and keeping a banner under the keyboard while only the input rises. Use when a bottom dock's fade looks different with the keyboard or an ad, when the dock jumps after the keyboard closes, when a bottom sheet opens under a floating tab bar, or when a snackbar hides a reply box at the bottom of the body.
---

# Floating bottom dock over a list in Flutter

Checked 2026-11-11 with Flutter 3.47.7 (SDK source read, widget tests run). Not yet checked on a device.

## The setup

- `Scaffold(extendBody: true, bottomNavigationBar: Dock(...))`: the body runs under the dock, and the Scaffold puts the dock's height in the body's `MediaQuery` bottom padding. Give the list `padding: EdgeInsets.only(bottom: MediaQuery.paddingOf(context).bottom + gap)` so the last row can scroll above the dock.
- `resizeToAvoidBottomInset: false`, and the dock reads `MediaQuery.viewInsetsOf(context).bottom` itself to rise with the keyboard. Read it inside the dock widget, so only the dock rebuilds while the keyboard animates.

## Fade: fixed pixels, not a share of the dock

Bug pattern: a `LinearGradient` on the whole dock with `stops: [0, 0.7, 1]`. The stops are a share of the box's height. When the keyboard inset (or a banner) is inside the dock, the dock grows from about 90 px to about 400 px, the fade stretches from about 27 px to about 120 px, and nearly all of it ends up behind the input. The fade seems to vanish.

Fix: paint the fade with a shader whose rect has a fixed height. The default `TileMode.clamp` keeps the end color past it, so the rest of the dock is solid:

```dart
class DockFadePainter extends CustomPainter {
  const DockFadePainter(this.color, {required this.fade, required this.passThrough});

  final Color color;
  final double fade;        // fade length in px, from the top of the dock
  final double passThrough; // empty strip at the top, taps reach the list

  @override
  void paint(Canvas canvas, Size size) {
    final rect = Rect.fromLTWH(0, 0, size.width, fade);
    final paint = Paint()
      ..shader = LinearGradient(
        begin: Alignment.topCenter,
        end: Alignment.bottomCenter,
        colors: [color.withValues(alpha: 0), color],
      ).createShader(rect);
    canvas.drawRect(Offset.zero & size, paint);
  }

  // RenderCustomPaint.hitTestSelf treats a null answer as a hit, so answer.
  @override
  bool hitTest(Offset position) => position.dy >= passThrough;

  @override
  bool shouldRepaint(DockFadePainter old) =>
      old.color != color || old.fade != fade || old.passThrough != passThrough;
}
```

- Put `CustomPaint(painter: ..., child: Column([SizedBox(height: passThrough), ...dock content]))` so the fade starts above the input. The extra height also lands in the list's bottom padding, so the last row is not under the fade.
- Scaffold hit-tests `bottomNavigationBar` before the body. With `hitTest` false in the top strip, taps there reach the list. Taps on the solid part are absorbed, as with a `DecoratedBox`.
- Let the fade run a fixed distance (for example 16 px) down beside the input, past its top padding, so the list shows faintly beside it.

## Banner ad under the input: keep it under the keyboard

Bug pattern: dropping (disposing) the banner while the keyboard is open, then loading a new one when it closes. The dock shows no ad while the new one loads, then grows and pushes the input up.

Pattern: only the input row rises. The banner stays at the bottom and the keyboard covers it:

```dart
Column(mainAxisSize: MainAxisSize.min, children: [
  inputRow, // with a gap below it, at least 16 px off the ad
  Stack(alignment: Alignment.bottomCenter, children: [
    SizedBox(width: double.infinity, height: keyboard), // viewInsets.bottom
    if (banner != null)
      Padding(
        // viewPadding, not padding: padding.bottom drops to 0 as the
        // keyboard opens, and the banner would slide down under it.
        padding: EdgeInsets.only(bottom: MediaQuery.viewPaddingOf(context).bottom),
        child: SafeArea(top: false, bottom: false, child: banner),
      ),
  ]),
])
```

- The stack is as tall as the keyboard or the banner, whichever is taller. The input does not move until the keyboard is taller than the banner, then rides on top of it. When the keyboard closes, the banner is already there, and nothing loads or jumps.
- Turn auto-refresh off for that banner unit in AdMob, so a covered banner does not refresh.
- Not verified: whether AdMob policy has anything on the keyboard covering a banner. Its placement rules found so far are about ads covering content or sitting near controls (see `admob-ads-launch`).
- Alternative not tried on a device: keep the loaded ad but take its `AdWidget` out of the tree while typing, then mount a new `AdWidget` for the same ad. `google_mobile_ads` 9.2.0 allows this in Dart (the widget unmounts its ad id on dispose), and Android wraps the same `AdView` again. iOS behavior is unverified.

## Bottom sheets under a floating tab bar

Checked 2026-11-13 with Flutter 3.50.0 and go_router 18.1.3 (widget test hit-test; not yet on a device).

Bug pattern: the app shell is a `StatefulShellRoute` whose builder stacks a floating tab bar (`Stack` + `Positioned`) over the branch navigators. `showModalBottomSheet` defaults to `useRootNavigator: false`, so a sheet opened from a tab screen goes on that tab's navigator, which is below the tab bar. The tab bar covers the bottom of the sheet, usually its main button. (`showDialog` defaults to the root navigator, so dialogs do not have this problem.)

Fix: open sheets from tab screens with `useRootNavigator: true`. The root `ScaffoldMessenger` still shows snackbars after the sheet closes.

Catch it in a widget test: tap the sheet's button and check that the tap reaches it. `tester.tap` warns "would not hit test on the specified widget", and `tester.hitTestOnBinding(center)` lists the tab bar's widgets first.

When a sheet sends something, keep the work going if it closes mid-request:
- `PopScope(canPop: !sending)` stops Back and the barrier, but a drag can still close the sheet.
- So pass a callback from the caller (for example, invalidating a provider through a container captured before the sheet opened), and call it after the request even when the sheet is unmounted. Capture the `ScaffoldMessenger` before the await.

## A snackbar covers a composer in the body

Checked on Flutter 3.50 (2026-11-13), in a widget test. A `SnackBar` from the `Scaffold` floats over the bottom of the body; the body does not move up. A reply box at the bottom of the body (a `Column` with the list in `Expanded` and the composer under it) is hidden for the snack's duration, about 4 s.

- In the app, keep result snacks short, or show the result inline near the composer.
- In widget tests, a tap on the send button then misses ("would not hit test", the hit lands on the snack). Remove the snack first: `tester.state<ScaffoldMessengerState>(find.byType(ScaffoldMessenger).first).removeCurrentSnackBar()`, then `pump()`.
- Related, also in widget tests: a `TextField`'s hint stays in the tree after the user types, so `find.text(value)` finds two widgets when the typed text equals the hint. Type text that differs from the hint.

## Tests

- Phone size: `tester.view.physicalSize = Size(360, 740)`, `devicePixelRatio = 1`.
- Keyboard: `tester.view.viewInsets = FakeViewPadding(bottom: 300)`. System bar: set both `tester.view.padding` and `viewPadding`, because the test view does not take the keyboard off `padding` by itself.
- Assert exact positions: the banner's top stays the same with the keyboard open, the input sits a fixed gap above the keyboard, nothing is disposed or loaded again, and everything returns to the same place once the keyboard closes.
