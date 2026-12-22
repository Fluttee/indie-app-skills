---
name: flutter-virtual-landscape
description: Show one Flutter screen sideways (landscape) on a phone held upright while the app stays locked to portrait, with RotatedBox instead of changing the system orientation. Covers which devices should turn (phones only, not tablets, split screen or an opened foldable), turning the MediaQuery and safe area with the child, why the "is it turned" check must run outside the rotated subtree, dialogs and drop-down lists that must turn too, hiding the system bars, keeping the keyboard from opening sideways, and growing the sizes with the height of a short turned screen. Use when a screen must look like a landscape computer or TV (an exam, a game board, a video-like player) but the app is portrait-only, or when a turned screen shows the keyboard, notch padding or dialogs the wrong way round, or looks small on a phone.
---

# A sideways screen in a portrait app

Some screens copy a landscape layout (a test centre computer, a scoreboard). Unlocking the orientation for one route is slow and needs native work on iOS. A `RotatedBox(quarterTurns: 1)` turns just that screen inside Flutter instead.

Checked on Flutter 3.50 stable (2026-11-16) in widget tests on Android and iOS sizes, on two Android 13 phones (the turn, hidden bars, the notch side staying black, bars back after leaving) and on an iOS simulator. Not yet checked: a real iPhone, and the keyboard staying closed on a device.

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
- **Drop-down lists open upright.** `DropdownButton` and `PopupMenuButton` push a route on the navigator, outside the turn. Use `MenuAnchor` (it draws in the nearest `Overlay`) and give the turned screen its own: `Overlay.wrap(child: screen)` inside the `RotatedBox`. Set `visualDensity: VisualDensity.standard` in its `MenuStyle` when the list must be as wide as its box: the compact density of computers made it 8 dp narrower. Checked 2026-12-22 on Flutter 3.50.1 in widget tests and rendered shots, not yet on a device.
- **No sideways keyboard.** The system keyboard always opens upright. Make text fields `readOnly: true` while turned and give another way to fill them (a "generate" button, on-screen keys). On Android and iOS a read-only field opens no input connection, so no keyboard shows.
- **System bars.** The status and navigation bars stay upright on the side of the turned screen. Use `SystemUiMode.immersiveSticky` while turned and restore `SystemUiMode.manual` with all overlays in `dispose`. Switch from `didChangeDependencies`, only when the turned state changes.
- **Banner ads** stay upright. Leave them off a turned screen.

## Sizes on a short screen

A turned phone is only about 360 to 480 dp high. With one "short" size set (say below 500 dp) every phone gets the smallest sizes, and a 460 dp high phone shows the screen small with empty space around it. Grow the sizes with the height inside the short tier instead:

```dart
import 'dart:ui' show lerpDouble;

// 0 at the smallest phone height, 1 where the tall sizes start.
double rise(double height) => ((height - 360) / 120).clamp(0.0, 1.0);

double keySize(double height) => lerpDouble(38, 52, rise(height))!;
```

- End each ramp at the tall value, so it does not jump at the tier edge.
- Keep parts that share a tight height budget fixed, or start their ramp later. A column of fixed rows (a grid that needs a minimum tap height per row) loses height to every bigger header or button above or below it. Work out the row height for the largest row count at each phone height before growing anything next to it.
- Widget tests lay text out with the test font, not the real one, so a height-budget test near its limit can pass while a real phone falls under it. Check the tightest case on a device, or read the real `RenderBox` sizes from the running app.
- A dialog with a fixed max width (say 980 dp) and a small inset fills a turned phone from edge to edge and looks flat, since it is only about 250 dp high there. Cap its width as a share of the screen in the short tier, for example `(width * 0.7).clamp(600.0, 980.0)`, and keep its layout as it is.

Checked 2026-11-16 on Flutter 3.50, an Android 13 phone (462 dp high) and an iOS simulator (440 dp high).

## Testing

- Set `tester.view.physicalSize`, `devicePixelRatio` and `tester.view.display.size` (both, see "Decide who turns") with `debugDefaultTargetPlatformOverride` or a `TargetPlatformVariant`.
- Assert the read-only field, the hidden bars (`SystemChannels.platform` calls) and no `RenderFlex` overflow at a large text scale in the turned size.
