# Flutter recipes

Names (`OrientationTools`, `SectionBuilder`, `_heightCache`) are placeholders. Use the project's own.

## Orientation

### Option A: by window shape, in Dart

Lock portrait on phones only. The iPhone Duo screens and tablets rotate, so they are never locked first (iOS does not rotate on unlock).

```dart
import 'dart:async';
import 'dart:io';
import 'dart:ui';

import 'package:flutter/foundation.dart';
import 'package:flutter/services.dart';

/// Locks portrait on phones and lets tablets and squarer displays rotate.
///
/// Phones are 16:9 or longer, while both iPhone Duo screens (outer 1.46,
/// inner 1.42) are squarer, so the iPhone Duo is never locked, folded or not.
/// Unlocking a display that is already locked does not rotate it on iOS until
/// the device moves again, so it must not be locked first.
///
/// The iPhone Duo inner screen runs in the `alwaysAll` orientation mode, where
/// the app cannot request a rotation: setting the orientations there logs
/// "UISceneErrorDomain Code=101". The error is harmless, the orientations are
/// still saved. On unfold iOS may bring the app up portrait even when the phone
/// is held landscape. That is system behavior, not an app bug.
class OrientationTools {
  /// Displays at least this long (longest side / shortest side) are phones.
  static const phoneAspectRatio = 1.7;

  /// Displays with a shortest side (logical pixels) at least this wide are
  /// tablets, so 16:9 tablets keep rotating.
  static const tabletShortestSide = 600.0;

  static bool? _canRotate;

  static bool canRotate(Size size) =>
      size.shortestSide >= tabletShortestSide ||
      size.longestSide / size.shortestSide < phoneAspectRatio;

  /// Runs at startup and on every metrics change, and only calls the platform
  /// when the result changes.
  static void update() {
    if (kIsWeb || !(Platform.isIOS || Platform.isAndroid)) return;
    final view = PlatformDispatcher.instance.views.firstOrNull;
    if (view == null || view.physicalSize.isEmpty) return;
    final canRotateNow = canRotate(view.physicalSize / view.devicePixelRatio);
    if (_canRotate == canRotateNow) return;
    _canRotate = canRotateNow;
    unawaited(
      SystemChrome.setPreferredOrientations(
        canRotateNow ? DeviceOrientation.values : [DeviceOrientation.portraitUp],
      ),
    );
  }
}
```

Reuse the project's own mobile check if it has one.

Call it in three places:

```dart
// main(), after WidgetsFlutterBinding.ensureInitialized(), instead of a fixed
// portrait lock
OrientationTools.update();

// The root State with WidgetsBindingObserver
@override
void initState() {
  super.initState();
  WidgetsBinding.instance.addObserver(this);
  OrientationTools.update();
}

@override
void didChangeMetrics() {
  super.didChangeMetrics();
  OrientationTools.update();
}
```

Notes:
- `physicalSize` can be empty in `main()` before the first frame. The `initState` and `didChangeMetrics` calls cover that. A one-time check in `main()` that returns on an empty size locks nothing: a store build with that check turned sideways on an Android 13 phone, while an app that checks again in `didChangeMetrics` stayed portrait on the same phone (seen 2026-12-29; the empty size was read from the code and Flutter's docs, not logged).
- Remove any older "unlock when the screen is large" logic, so there is one place that sets orientations.
- `Info.plist` must list every orientation for iPhone and iPad (`UISupportedInterfaceOrientations` and `~ipad`), or the platform call cannot widen the mask.
- Behavior change to confirm with the user: the Duo outer screen rotates with the phone layout.

Unit test:

```dart
test('phones lock, Duo screens and tablets rotate', () {
  expect(OrientationTools.canRotate(const Size(393, 852)), isFalse); // phone
  expect(OrientationTools.canRotate(const Size(466, 678)), isTrue); // Duo closed
  expect(OrientationTools.canRotate(const Size(669, 951)), isTrue); // Duo open
  expect(OrientationTools.canRotate(const Size(1024, 1366)), isTrue); // iPad
  expect(OrientationTools.canRotate(const Size(720, 1280)), isTrue); // 16:9 tablet
  expect(OrientationTools.canRotate(const Size(852, 393)), isFalse); // landscape phone
});
```

Do not read `view.display.size` instead of `view.physicalSize`: on the Duo inner screen the display still reports the cover screen. A rule on the display was chosen once so that an Android tablet in split screen keeps rotating. With the window, keep that case through the 600 shortest side or an explicit tablet check.

### Option B: native scene delegate on iOS, Dart on Android

Keeps phones portrait from the first frame (no landscape flash at launch) and the cover screen portrait, while the open screen rotates. Verified on the iOS 27.1 Duo simulator with Xcode 27.1 and Flutter 3.47 (2026-11-06): open upright 669 x 951, book 951 x 669, shut while turned 466 x 678 portrait.

Needs the UIScene lifecycle (a `SceneDelegate` subclass of `FlutterSceneDelegate` set in `Info.plist`). Do not use `application(_:supportedInterfaceOrientationsFor:)` in the AppDelegate: it is deprecated in the iOS 27 SDK, and Swift then asks for `override` on it.

`ios/Runner/SceneDelegate.swift`:

```swift
class SceneDelegate: FlutterSceneDelegate {
  /// Matches the tablet rule of the Android lock.
  private static let tabletShortestSide: CGFloat = 600

  /// Phones stay portrait. The iPhone Duo open screen (shortest side 669 pt)
  /// and iPads rotate. Measures the scene, because UIScreen reports the cover
  /// screen while the app is on the Duo inner screen. Replaces the Info.plist
  /// orientations for this scene.
  @available(iOS 27.0, *)
  override func supportedInterfaceOrientations(for windowScene: UIWindowScene)
    -> UIInterfaceOrientationMask
  {
    if windowScene.traitCollection.userInterfaceIdiom == .pad { return .all }
    let size = windowScene.effectiveGeometry.coordinateSpace.bounds.size
    return min(size.width, size.height) >= Self.tabletShortestSide
      ? .allButUpsideDown : .portrait
  }

  /// Asks for the orientations again when the scene moves to the other screen.
  @available(iOS 26.0, *)
  override func windowScene(
    _ windowScene: UIWindowScene,
    didUpdateEffectiveGeometry previousEffectiveGeometry: UIWindowScene.Geometry
  ) {
    windowScene.keyWindow?.rootViewController?
      .setNeedsUpdateOfSupportedInterfaceOrientations()
  }
}
```

- Swift asks for `override` on both methods: `FlutterSceneDelegate` is an Objective-C class that declares `UIWindowSceneDelegate`, so Swift mirrors the protocol's optional methods. Flutter does not implement them (checked with `otool` on Flutter 3.47), so do not call `super`.
- The geometry type is `UIWindowScene.Geometry`. The name `UIWindowSceneGeometry` did not compile.
- Whether the geometry callback is needed was not tested: the poses above passed with it in place.
- iPad returns `.all` first, so split-screen windows keep rotating.
- Keep the iPhone `Info.plist` portrait only and `~ipad` with every orientation.
- In Dart, run the phone portrait lock on Android only (`defaultTargetPlatform == TargetPlatform.android`), and remove other iOS orientation calls so the two do not fight.
- Test a sideways phone without a device: a widget test with the view at 873 x 393 and a 24 top inset, on the app's main screens and dialogs. No overflow error does not mean usable: look at the picture, since the main button is often just below the fold.

## Measured sizes cached by width

A section that measures its height once and caches it by config reuses the old height after a fold or rotation. Layouts whose height follows the width (staggered grids, aspect-ratio cards) then overflow.

```dart
LayoutBuilder(
  builder: (context, constraints) {
    // The height follows the width, which changes on fold, unfold and rotate
    final cacheKey = '$_configKey@${constraints.maxWidth.round()}';
    final height = _heightCache[cacheKey];
    ...
  },
);
```

Use the same key everywhere the cache is read or written. Widget test: pump at width 466, then 669, and expect no overflow (`tester.takeException()` is null) and a new measurement.

## Side safe area in page padding

Pages often wrap some widgets in `SafeArea` and pad others with a helper that only adds a fixed margin or a centering margin for wide screens. On the cover the first group moves in by 84 pt and the second does not, so a button looks narrower than the cards above it and a tab bar sits off to one side.

```dart
EdgeInsets pagePadding(BuildContext context, double width) {
  // paddingOf is 0 inside a SafeArea, so the inset is never counted twice.
  // viewPaddingOf would count it twice there.
  final safe = MediaQuery.paddingOf(context);
  final centering = centeringMargin(width); // the helper's own wide-screen margin
  return EdgeInsets.fromLTRB(
    math.max(16 + safe.left, centering),
    16,
    math.max(16 + safe.right, centering),
    32,
  );
}
```

Tests: width 466 with a right inset of 84 gives `EdgeInsets.fromLTRB(16, 16, 100, 32)` (numbers from the helper above). A tablet with small side insets keeps its wider centering margin.

### Floating bars with a max width

A floating tab bar or bottom button that is `SafeArea` plus `Center` plus a max width is off center on the open book. `SafeArea` removes the 84 pt column on one side first, so the bar centers in the 867 pt beside it, about 42 pt left of the page content, which centers on the whole 951 pt window. Seen on the iOS 27.1 simulator (2026-11-06).

Keep `SafeArea` for the bottom only (`left: false, right: false`) and pad the sides with the same rule as the pages, using the bar's max width:

```dart
SafeArea(
  top: false,
  left: false,
  right: false,
  child: Padding(
    padding: pagePadding(context, barMaxWidth), // max(margin + inset, (width - maxWidth) / 2)
    child: bar,
  ),
)
```

The open book then centers the bar with the content, and the cover keeps it clear of the column. Widget test: width 951 with a right inset of 84 expects the bar centered at 475.5. Width 466 expects 16 on the left and `466 - 84 - 16` on the right.

In widget tests, set the size with `tester.view.physicalSize` (and `devicePixelRatio = 1`), not `binding.setSurfaceSize`. `setSurfaceSize` changes the render surface but `MediaQuery` keeps reporting the view's size (800 x 600 by default), so a helper reading `MediaQuery.sizeOf` pads for the wrong width. A 320 pt surface then gave a 480 max-width bar 160 pt of padding per side and zero width.

## Content width inside safe area or a side menu

```dart
// Before: includes the 84 pt rail and any side menu
final itemWidth = MediaQuery.sizeOf(context).width * viewportFraction;

// After: the width this widget actually gets
LayoutBuilder(
  builder: (context, constraints) {
    final itemWidth = constraints.maxWidth * viewportFraction;
    ...
  },
);
```

There are often many `MediaQuery` width reads. Fix the widgets that show on the main pages first, then the rest as they come up.

## State reset on every metrics change

`didChangeDependencies` runs on every `MediaQuery` change: fold, rotate, keyboard. A flag reset there gets out of sync with widgets that send their event only once.

```dart
bool? _wasLargeLayout;

@override
void didChangeDependencies() {
  super.didChangeDependencies();
  final isLargeLayout = isLargeLayoutOf(context);
  // Reset only when the layout mode switches, not on every size change
  if (_wasLargeLayout != isLargeLayout) {
    _wasLargeLayout = isLargeLayout;
    _showSideMenu = false;
  }
}
```

## Images flash to loading on fold

A decode width tied to the layout width (`cacheWidth: (width * dpr).toInt()`) is a new cache key on every width change. Without `gaplessPlayback` the widget clears the image and shows its loading state (skeleton, spinner) until the new decode is done, so every image on screen flashes at once. Users read that as "the app reloads".

```dart
ExtendedImage.network(
  url,
  width: width,
  cacheWidth: cacheWidth,
  // cacheWidth follows the layout width, so keep the old image while a
  // rotation or fold decodes it again instead of flashing the skeleton
  gaplessPlayback: true,
  loadStateChanged: ...,
);

Image.network(url, cacheWidth: cacheWidth, gaplessPlayback: true);
```

- Apply it to every image widget that sets `cacheWidth` or `cacheHeight`, including package-level image wrappers.
- The first load still shows the loading state.
- Trade-off: when the same widget gets a new URL in place (switching a product variant), the old picture stays until the new one loads instead of the skeleton.
- `Image.network` with a `loadingBuilder` can still show the loading widget while a new download runs.

Widget test (fails without the fix):

```dart
testWidgets('keeps the decoded image while a new width decodes it again', (
  tester,
) async {
  Widget build(double width) => MaterialApp(
    home: AppImage(url: 'assets/images/sample.png', width: width, height: 100),
  );

  await tester.runAsync(() async {
    await tester.pumpWidget(build(100));
    await Future.delayed(const Duration(milliseconds: 300));
  });
  await tester.pump();
  expect(tester.widget<ExtendedRawImage>(find.byType(ExtendedRawImage)).image,
      isNotNull);

  // A fold or rotation changes the width, hence the cache width
  await tester.pumpWidget(build(200));

  expect(tester.widget<ExtendedRawImage>(find.byType(ExtendedRawImage)).image,
      isNotNull);
});
```

With the plain `Image` widget, check `tester.widget<RawImage>(find.byType(RawImage)).image` instead.

## Side rail detection (optional)

There is no rail API in Flutter yet. A large horizontal safe area on one side is a good sign:

```dart
final padding = MediaQuery.viewPaddingOf(context);
final railWidth = math.max(padding.left, padding.right);
final hasSideRail = railWidth >= 60; // the Duo rail is 84 pt
```

Use it to place a vertical navigation rail in that column, if the user wants the space used. That is a design change. Ask first.

## Reading metrics from a running app

Without adding print code: find the Dart development service port (`lsof -p <dds pid>`), `curl` the VM service URL to get its `ws://127.0.0.1:<port>/<token>/ws` address, and send an `evaluate` call from a small WebSocket script on `WidgetsBinding.instance.platformDispatcher.implicitView` for `physicalSize`, `display.size`, `padding`, `viewPadding` and `displayFeatures`. The port and token change on every `flutter run`. When polling for a fold, match the view size only: the display size is always the cover screen.
