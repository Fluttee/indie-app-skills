# Flutter recipes

Names (`AppTheme`, `FloatingTabBar`, sizes) are placeholders. Use the project's own.

## App-wide style

The style function, next to the theme:

```dart
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

/// The Android navigation bar in the page color, with icons that read on it.
/// From Android 15 the color is ignored and the 3-button bar gets a scrim,
/// so the scrim is off and the bar shows the page under it.
static SystemUiOverlayStyle navigationBarStyle(ThemeData theme) =>
    SystemUiOverlayStyle(
      systemNavigationBarColor: theme.scaffoldBackgroundColor,
      systemNavigationBarDividerColor: theme.scaffoldBackgroundColor,
      systemNavigationBarContrastEnforced: false,
      systemNavigationBarIconBrightness:
          theme.brightness == Brightness.light
              ? Brightness.dark
              : Brightness.light,
    );
```

The root region, in the `MaterialApp` builder:

```dart
MaterialApp.router(
  theme: AppTheme.light,
  darkTheme: AppTheme.dark,
  builder: (context, child) {
    // Pages that set their own navigation bar style override this.
    return AnnotatedRegion<SystemUiOverlayStyle>(
      value: AppTheme.navigationBarStyle(Theme.of(context)),
      child: child ?? const SizedBox.shrink(),
    );
  },
);
```

A splash or bootstrap app shown before the main one needs the same region:

```dart
return MaterialApp(
  theme: AppTheme.light,
  darkTheme: AppTheme.dark,
  themeMode: themeMode,
  // Its own app, so it needs the navigation bar style of the main one.
  builder: (context, child) => AnnotatedRegion<SystemUiOverlayStyle>(
    value: AppTheme.navigationBarStyle(Theme.of(context)),
    child: child ?? const SizedBox.shrink(),
  ),
  home: const SplashBody(),
);
```

A dark page that keeps a dark bar in both themes:

```dart
return AnnotatedRegion<SystemUiOverlayStyle>(
  // Sets every navigation field, so nothing leaks from the root style.
  value: SystemUiOverlayStyle.light.copyWith(
    systemNavigationBarContrastEnforced: false,
  ),
  child: Scaffold(backgroundColor: darkPageColor, body: ...),
);
```

## Native window themes

`android/app/src/main/res/values/styles.xml` (light). Repeat in `values-night` with `windowLightNavigationBar` `false`, and in `values-v31` and `values-night-v31` (both themes: on Android 12+ their `NormalTheme` wins). `@color/launch_background` stands for the color the launch screen already uses.

```xml
<resources xmlns:tools="http://schemas.android.com/tools">
    <style name="LaunchTheme" parent="...">
        <!-- existing items -->
        <!-- The navigation bar in the page color until Flutter styles it. -->
        <item name="android:navigationBarColor">@color/launch_background</item>
        <item name="android:windowLightNavigationBar" tools:targetApi="27">true</item>
        <item name="android:enforceNavigationBarContrast" tools:targetApi="29">false</item>
    </style>
    <style name="NormalTheme" parent="...">
        <!-- same three items -->
    </style>
</resources>
```

## Floating bar on 3-button navigation

```dart
class FloatingTabBar extends StatelessWidget {
  /// Space between the bar and the bottom edge or the system bar.
  static const bottomGap = 12.0;

  /// The 3-button bar is about 48dp. The gesture handle and the iOS home
  /// indicator are under this.
  static const _buttonBarMinHeight = 40.0;

  // viewPadding keeps the system bar height while the keyboard is open.
  static bool _sitsOnButtonBar(BuildContext context) =>
      Theme.of(context).platform == TargetPlatform.android &&
      MediaQuery.viewPaddingOf(context).bottom >= _buttonBarMinHeight;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final bar = _bar(context, theme);
    if (!_sitsOnButtonBar(context)) {
      // Unchanged: floats over the gesture handle or home indicator.
      return SafeArea(
        top: false,
        minimum: const EdgeInsets.only(bottom: bottomGap),
        child: bar,
      );
    }
    // The page color under the 3 buttons, so the pages scrolling under the
    // floating bar do not show between the buttons.
    return Column(
      mainAxisSize: MainAxisSize.min,
      children: [
        SafeArea(
          top: false,
          bottom: false,
          child: Padding(
            padding: const EdgeInsets.only(bottom: bottomGap),
            child: bar,
          ),
        ),
        ColoredBox(
          key: const Key('floating-bar-system-bar-fill'),
          color: theme.scaffoldBackgroundColor,
          child: SizedBox(
            width: double.infinity,
            // paddingOf collapses while the keyboard is open.
            height: MediaQuery.paddingOf(context).bottom,
          ),
        ),
      ],
    );
  }
}
```

## Tests

```dart
Future<void> pumpBar(WidgetTester tester, {required double bottomInset,
    ThemeData? theme}) async {
  tester.view.physicalSize = const Size(400, 800);
  tester.view.devicePixelRatio = 1;
  // Both: the detection reads viewPadding, the layout reads padding.
  tester.view.padding = FakeViewPadding(bottom: bottomInset);
  tester.view.viewPadding = FakeViewPadding(bottom: bottomInset);
  addTearDown(tester.view.reset);
  await tester.pumpWidget(MaterialApp(
    theme: theme ?? AppTheme.light,
    home: Scaffold(
      extendBody: true,
      body: const SizedBox.expand(),
      bottomNavigationBar: FloatingTabBar(...),
    ),
  ));
}

testWidgets('keeps its shape when the keyboard hides the 3-button bar',
    (tester) async {
  await pumpBar(tester, bottomInset: 48);
  // An open keyboard takes the bottom padding but not the view padding.
  tester.view.padding = FakeViewPadding.zero;
  await tester.pump();
  expect(tester.getSize(find.byKey(fillKey)).height, 0);
});

testWidgets('a dark page keeps a dark navigation bar', (tester) async {
  // Pump the page under the same root region as the app, then:
  expect(SystemChrome.latestStyle?.systemNavigationBarIconBrightness,
      Brightness.light);
});
```

Cases to cover: inset 48 (3-button, gap and fill), 24 or 34 (gesture, unchanged, no fill), 0, keyboard open, iOS with inset 48 (unchanged), and the dark theme fill color.

## Device checks

```sh
# Navigation mode: 0 = 3-button, 1 = 2-button, 2 = gesture
adb shell settings get secure navigation_mode

# Switch modes for testing
adb shell cmd overlay enable com.android.internal.systemui.navbar.threebutton
adb shell cmd overlay enable com.android.internal.systemui.navbar.gestural

# Light/dark bar flags the app sent (look for LIGHT_NAVIGATION_BARS)
adb shell dumpsys window | grep -i appearance

# Screenshot
adb exec-out screencap -p > nav.png

# Cold start: record the launch, then tile the frames into one image
adb shell am force-stop <applicationId>
adb shell screenrecord --time-limit 7 /sdcard/cold.mp4 &
adb shell monkey -p <applicationId> -c android.intent.category.LAUNCHER 1
# after the recording ends:
adb pull /sdcard/cold.mp4 && ffmpeg -i cold.mp4 -vf "fps=4,scale=180:-1,tile=8x4" -frames:v 1 cold.png

# Store build or debug build? installerPackageName=com.android.vending is the store
adb shell dumpsys package <applicationId> | grep -E "versionName|installerPackageName"
```

Screenshot each mode in light and dark: the home screen with the floating bar, a pushed page, a dialog, a bottom sheet, and any dark page.
