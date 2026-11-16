---
name: flutter-virtual-landscape
description: Show one Flutter screen sideways (landscape) on a phone held upright while the app stays locked to portrait, with RotatedBox instead of changing the system orientation. Covers which devices should turn (phones only, not tablets, split screen or an opened foldable), turning the MediaQuery and safe area with the child, why the "is it turned" check must run outside the rotated subtree, dialogs that must turn too, hiding the system bars, and keeping the keyboard from opening sideways. Use when a screen must look like a landscape computer or TV (an exam, a game board, a video-like player) but the app is portrait-only, or when a turned screen shows the keyboard, notch padding or dialogs the wrong way round.
---

# A sideways screen in a portrait app

Some screens copy a landscape layout (a test centre computer, a scoreboard). Unlocking the orientation for one route is slow and needs native work on iOS. A `RotatedBox(quarterTurns: 1)` turns just that screen inside Flutter instead.

Checked on Flutter 3.50 stable (2026-11-16) in widget tests on Android and iOS sizes. Not yet checked on a real phone: confirm the gesture bar, the notch side and the keyboard there.

## Decide who turns

Turn only when all hold:

- Android or iOS (desktop and web windows are already wide).
- The window is portrait (`width < height`).
- Both the window and the display have a shortest side under 600 dp.

Use both because each one lies somewhere:

- In split screen the window is small but the device is a tablet: the display decides.
- On some foldables Flutter reports the cover display while the app is on the inner screen (see `iphone-duo-support`): the window decides.

```dart
bool turnsSideways(BuildContext context) {
  if (defaultTargetPlatform != TargetPlatform.android &&
      defaultTargetPlatform != TargetPlatform.iOS) {
    return false;
  }
  final size = MediaQuery.sizeOf(context);
  if (size.width >= size.height) return false;
  final display = View.of(context).display;
  final displaySide = display.size.shortestSide / display.devicePixelRatio;
  return math.max(displaySide, size.shortestSide) < 600;
}
```

## Turn the media query with the child

`RotatedBox` turns the paint and the layout, not the `MediaQuery`. Give the child a flipped size and the insets turned the same way, or the safe area pads the wrong edges:

```dart
EdgeInsets turn(EdgeInsets i) => EdgeInsets.fromLTRB(i.top, i.right, i.bottom, i.left);

RotatedBox(
  quarterTurns: 1,
  child: MediaQuery(
    data: data.copyWith(
      size: data.size.flipped,
      padding: turn(data.padding),
      viewPadding: turn(data.viewPadding),
      viewInsets: turn(data.viewInsets),
      systemGestureInsets: turn(data.systemGestureInsets),
    ),
    child: child,
  ),
)
```

One quarter turn clockwise puts the top of the phone on the left. Following the phone both ways needs the sensor or the system orientation, which this trick avoids.

## Gotchas (verified in tests)

- **Ask "is it turned" outside the turn.** Inside the rotated subtree the flipped `MediaQuery` says landscape, so the check returns false there. Run it once above the `RotatedBox` and pass the result down as a parameter.
- **Dialogs are not inside the turn.** `showDialog` builds on the root navigator, outside the screen. Wrap each dialog's builder in the same turning widget, and in the screen's theme if the dialog needs it.
- **No sideways keyboard.** The system keyboard always opens upright. Make text fields `readOnly: true` while turned and give another way to fill them (a "generate" button, on-screen keys). On Android and iOS a read-only field opens no input connection, so no keyboard shows.
- **System bars.** The status and navigation bars stay upright on the side of the turned screen. Use `SystemUiMode.immersiveSticky` while turned and restore `SystemUiMode.manual` with all overlays in `dispose`. Switch from `didChangeDependencies`, only when the turned state changes.
- **Banner ads** stay upright. Leave them off a turned screen.

## Testing

- Set `tester.view.physicalSize`, `devicePixelRatio` and `tester.view.display.size` (both, see "Decide who turns") with `debugDefaultTargetPlatformOverride` or a `TargetPlatformVariant`.
- Assert the read-only field, the hidden bars (`SystemChannels.platform` calls) and no `RenderFlex` overflow at a large text scale in the turned size.
