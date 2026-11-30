---
name: flutter-android-navigation-bar
description: Diagnose and fix the Android system navigation bar in a Flutter app on Android 15+ edge-to-edge, especially with 3-button navigation. Covers a dark bar (scrim) in the light theme, a bar color that only matches the theme on some pages, a dark bar during the launch and splash that turns right on the first page, a floating or custom bottom bar that sits flush on the system buttons, content showing between the buttons, bottom sheet buttons under the system buttons, and dark pages that need a dark bar in both themes. Uses SystemUiOverlayStyle through AnnotatedRegion, systemNavigationBarContrastEnforced, and viewPadding to tell 3-button from gesture navigation. Use when a user reports "the navigation bar is dark in light mode", "the nav bar only matches the theme on the home screen", "the bar is dark on the splash", "the tab bar touches the Android buttons", "content shows under the back/home buttons", "the keys of our own keyboard sit under the navigation buttons", "the sheet's buttons are under the nav bar", or asks how to style the Android navigation bar on Android 15 or 16.
---

# Flutter Android navigation bar

From Android 15, apps that target API 35+ are drawn edge-to-edge and the system **ignores the navigation bar color** (`systemNavigationBarColor`). What the user sees under the 3 buttons is the app's own content, plus a **translucent scrim** that the system adds while navigation bar contrast is enforced (the default).

Two things follow, and most reports are one of them:

1. **Wrong bar color.** The scrim makes the 3-button bar look dark in the light theme. Pages that set their own overlay style may look right while every other page looks wrong. A light icon brightness (`LIGHT_NAVIGATION_BARS`) does not make the scrim light. On a Pixel with Android 16 the scrim stayed dark with light-bar appearance set, so do not count on the icon brightness to fix it.
2. **Wrong layout.** The 3-button bar is about 48dp tall, while the gesture handle (about 24dp on Android) and the iOS home indicator (34dp) are thin. A floating bottom bar tuned for the gesture handle sits flush on the 3 buttons, and scrolling content shows between the buttons.

Gesture navigation usually looks fine either way, so these bugs show up only on 3-button phones.

A third case hides behind a fix that looks done: the bar is right once the app is open but **dark during launch** (native launch screen, then a Flutter splash), turning right only when the first real page shows. Nothing styled the bar yet. The native window theme and any `MaterialApp` built before the main one (splash, bootstrap, error app) need the style too.

This skill is project-agnostic. Thresholds, gaps and widget names below are example defaults. Take the real ones from the project.

## Activation triggers

- "The navigation bar is dark / black in light mode", "the bar only matches the theme on Home / Settings".
- "The tab bar touches the Android buttons", "no space between the bottom bar and the back/home buttons".
- "Text / list items show under the 3 buttons when scrolling".
- "This dark page needs a dark navigation bar in the light theme too".
- "The bar is dark on the splash and turns right on the home screen".
- Questions about `systemNavigationBarColor` having no effect on Android 15+, or about `systemNavigationBarContrastEnforced`.
- "The bottom sheet's buttons are under the navigation bar". See [Bottom sheets](#bottom-sheets-usesafearea-skips-the-bottom).
- The app's own keyboard (an `InputMethodService`) has its bottom keys under the 3 buttons. See [The app's own keyboard](#the-apps-own-keyboard-inputmethodservice).

Not for: the status bar only, iOS-only issues, or non-Flutter apps.

## Required inputs

Ask only for what the code and device cannot answer:

1. Android version and navigation mode of the reporting device (3-button or gesture), if a device is not connected.
2. Is the scrim wanted? Without it, text that scrolls under the 3 buttons is not dimmed. Most apps accept that. Apps with long, busy lists under the buttons may prefer to keep it.
3. Any page that must keep a fixed bar (a dark page, a full-screen media page)?

## Artifacts read

- `android/app/build.gradle*`: `targetSdk` (35+ means edge-to-edge is enforced on Android 15+).
- Every `AnnotatedRegion<SystemUiOverlayStyle>`, `SystemChrome.setSystemUIOverlayStyle`, `AppBar.systemOverlayStyle` and `SystemUiOverlayStyle(` in `lib/`.
- Every `MaterialApp`, `MaterialApp.router`, `CupertinoApp` and `WidgetsApp` in `lib/` and its `builder`. A splash or bootstrap screen is often its own app, shown before the main one.
- The theme file and the bottom bar widget (custom floating tab bar, `NavigationBar`, `BottomAppBar`).
- `android/app/src/main/res/values*/styles.xml`: the `LaunchTheme` and `NormalTheme` items `android:navigationBarColor`, `android:windowLightNavigationBar`, `android:enforceNavigationBarContrast`. `NormalTheme` is the window theme until Flutter draws its first frame, longer when the app defers that frame (for example while precaching a splash logo).
- `minSdk`, to know which theme items need `tools:targetApi`.
- `MainActivity`: any `enableEdgeToEdge()` or `window.isNavigationBarContrastEnforced` call.

## How Flutter applies the style

Know this before changing anything:

- With no `AnnotatedRegion` in the tree, Flutter sends nothing and the bar keeps the native window theme. A bare `Theme.Light.NoTitleBar` (or similar) gives a black bar on Android 14 and lower, and the dark scrim on 15+.
- On Android, the render view samples **two points**: the top of the screen for status bar fields and the bottom for navigation bar fields. At each point the deepest `AnnotatedRegion` wins. So a page or app bar region at the top does not change the navigation bar unless it also covers the bottom.
- The Android plugin applies **only non-null fields**. A region that leaves a navigation field null keeps whatever an earlier region set. Always set every navigation field in each region that should own the bar.
- `systemNavigationBarContrastEnforced` maps to `window.setNavigationBarContrastEnforced` (API 29+). `false` removes the scrim.
- `systemNavigationBarColor` and `systemNavigationBarDividerColor` still matter below Android 15, so keep setting them.
- `MediaQuery.paddingOf(context).bottom` drops to 0 while the keyboard is open. `MediaQuery.viewPaddingOf(context).bottom` keeps the system bar height. Detect the bar type with `viewPadding`.

## Workflow

### 1. Reproduce and confirm

On a device with 3-button navigation (commands in [references/flutter.md](references/flutter.md#device-checks)):

- Check the navigation mode, then screenshot several pages in light and dark: a page with its own overlay style, a plain pushed page, a dialog and a bottom sheet.
- Record a **cold start** (force-stop, record, launch) and look at the frames: native launch screen, Flutter splash, first page. Screenshots of an open app miss a dark bar during launch.
- Read the window appearance with `dumpsys window` to see the light/dark bar flags the app sent.
- Symptom match: dark bar in light theme on most pages = scrim with contrast enforced. Bar flush on buttons = layout tuned for a thin inset.

Cite the file:line of every region that sets navigation fields, and note which pages have none.

### 2. Choose the approach for the color

| Option | What it does | Trade-off |
|---|---|---|
| **A. Scrim off app-wide** (default) | Root region with contrast `false` and theme-based icons. The bar shows the page under it. | Text scrolling under the buttons is not dimmed. |
| B. Keep the scrim, style per page | Regions on every page or route | Scrim stays dark on Android 15+, so it does not solve the light theme. Easy to miss pages. |
| C. Native theme items | Bar color, light bar flag and contrast in `LaunchTheme` and `NormalTheme` | Covers the time before Flutter styles the bar. Not enough alone: Flutter regions take over after. |

Recommend A together with C, unless the user wants the dimming. Present the trade-off before applying it.

### 3. Apply option A

1. Add one style function next to the theme, built from the current `ThemeData`: navigation color and divider = scaffold background, icon brightness opposite to the theme brightness, contrast `false`.
2. Wrap the child of the `MaterialApp` `builder` in an `AnnotatedRegion<SystemUiOverlayStyle>` with that style, using `Theme.of(context)` inside the builder so it follows the theme mode.
3. Dark pages that need a dark bar in both themes: wrap that page's `Scaffold` in its own region with all navigation fields set (for example `SystemUiOverlayStyle.light.copyWith(systemNavigationBarContrastEnforced: false)`).
4. Every other app widget shown on its own (splash, bootstrap, startup error app): give its `builder` the same region with the same style function. Otherwise the bar stays on the native theme until the main app mounts.
5. Native themes: in `values/styles.xml` and `values-night/styles.xml`, and in `values-v31` and `values-night-v31` when they exist (on Android 12+ their `NormalTheme` wins over the plain one), set on `LaunchTheme` and `NormalTheme`: `android:navigationBarColor` = the launch background color, `android:windowLightNavigationBar` = `true` (light) / `false` (night), `android:enforceNavigationBarContrast` = `false`. Add `tools:targetApi="27"` and `"29"` on the last two when `minSdk` is lower. Older devices ignore them.
6. Remove page-level regions that only existed to fix the bar color, so there is one source of truth.

Code: [references/flutter.md](references/flutter.md#app-wide-style).

### 4. Fix the bottom bar layout on 3-button navigation

1. Detect the 3-button bar: `Theme.of(context).platform == TargetPlatform.android && MediaQuery.viewPaddingOf(context).bottom >= 40`. Gesture handle and iOS home indicator stay under the threshold.
2. Keep the current layout for gesture navigation and iOS. Change only the 3-button case.
3. For a floating bar: put a gap (for example 12dp) between the bar and the system bar, then fill the system bar area with the page color, so content scrolling under the floating bar does not show between the buttons. Use `paddingOf` for the fill height, so the fill collapses while the keyboard is open.
4. With `Scaffold(extendBody: true)`, the body's bottom padding already includes the bar height and the gap. Check that list end spacing reads it from `MediaQuery` instead of a constant.

Code: [references/flutter.md](references/flutter.md#floating-bar-on-3-button-navigation).

### 5. Tests

- Widget tests for the bar: fake **both** `tester.view.padding` and `tester.view.viewPadding`, otherwise the detection and the layout read different values. Cover 3-button (48), gesture (24 or 34), no inset, keyboard open (padding 0, viewPadding 48), and iOS with a tall inset.
- A unit test of the style function for light and dark (icon brightness, contrast `false`, color).
- A test that reads `SystemChrome.latestStyle` after pumping a dark page under the root region, to prove the page region wins.
- A test that pumps the splash or bootstrap app alone and reads `SystemChrome.latestStyle` in light and dark. Run it once without the fix to see it fail.
- Build the Android app once (`flutter build apk --debug`) to check the theme resources compile. No install needed.

## Pitfalls

- Setting only `systemNavigationBarColor` and expecting a change on Android 15+. It is ignored.
- Setting `systemNavigationBarIconBrightness` and expecting a light scrim. The scrim can stay dark.
- Leaving navigation fields null in a page region. The bar keeps the previous page's values.
- Styling only the main `MaterialApp`. A splash app built before it shows the native default bar for the whole splash.
- Checking only an open app. Always check a cold start.
- Detecting the bar with `paddingOf`. The layout jumps when the keyboard opens.
- Trusting `useSafeArea: true` on a bottom sheet to clear the 3 buttons. It does not pad the bottom.
- Giving a `ListView` its own `padding`, or using `CustomScrollView` / `SingleChildScrollView`, and expecting the last item to clear the bar. See [Scroll views](#scroll-views-which-ones-clear-the-bar-by-themselves).
- Changing the gesture-navigation layout while fixing 3-button. Gesture navigation was usually fine.
- Assuming emulator results match phones. Check on a real 3-button device when possible.
- A `LaunchTheme` generated by `flutter_native_splash` sets `android:windowDrawsSystemBarBackgrounds` to `false`. Android then ignores `navigationBarColor` on that theme (Android docs; not tried on a device). Put the bar items on `NormalTheme`, and leave the generated `LaunchTheme` alone, because the next `dart run flutter_native_splash:create` rewrites it. On Android 13 with a Samsung phone (checked 2026-11-23), the Android 12+ system splash showed the bar in the splash color, and the bar turned to the page color on the first page. With the items on `NormalTheme` in all four `values*` files plus the regions (Samsung, Android 13, 3-button, checked 2026-11-30), cold starts in light and dark showed the bar in the page color from the Flutter splash on.
- Leaving the status bar fields null in the app-wide region (the one in `MaterialApp.builder`). A screen with no `AppBar` (onboarding, a full-screen guide, a lock screen) then has no region setting `statusBarIconBrightness`. Checked 2026-11-28 (Flutter 3.50.1, Samsung A22, Android 13): the icons showed dark at first, then turned light on the light page after another activity closed over it (a translucent `PROCESS_TEXT` activity, the runtime permission prompt). Setting `statusBarIconBrightness` (light theme: `Brightness.dark`) and `statusBarBrightness` (iOS: the theme brightness) in the app-wide region fixed it. Screens with an `AppBar` keep their own style, because the app bar's region is deeper at the top point
- Running a debug build over a store build with a different signature. The install fails and the Flutter tool may uninstall the store build, which wipes the user's data on that phone.

## Custom floating tab bar: widget pitfalls

Checked on 2026-11-09 with Flutter 3.47.7, in widget tests.

- **Content room.** A floating bar inside `SafeArea` sits above the system bar, so its top edge is `gap + bar height + system inset`. A fixed bottom padding on the scroll view (for example 100) hides the last item on 3-button phones. Pad with `<room> + MediaQuery.viewPaddingOf(context).bottom`, and give the bar's `SafeArea` `maintainBottomViewPadding: true` so both use the same value and neither jumps when the keyboard opens.
- **Screen readers.** `Semantics(button: true, label: ..., excludeSemantics: true)` around an `InkWell` drops the InkWell's tap action: TalkBack can focus the tab but not open it. Pass `onTap` to the `Semantics` too. `tester.tap(find.bySemanticsLabel(...))` taps by position and does not catch this; `tester.semantics.tap(find.semantics.byLabel(...))` does (needs `tester.ensureSemantics()`).
- **Animated active pill.** If the active tab grows with `AnimatedSize` and is `Flexible` (so its label can ellipsize on narrow screens or large text), the old pill is still shrinking for a few frames and the new one gets less than its icon and padding: a `RenderFlex overflowed` error in debug. Put a `ConstraintsTransformBox(clipBehavior: Clip.hardEdge, constraintsTransform: (c) => c.copyWith(maxWidth: max(c.maxWidth, <icon + padding>)))` around the pill content: it clips without the overflow error. A test at 360dp width with `textScaleFactorTestValue = 2` reproduces it.

## Bottom sheets: useSafeArea skips the bottom

Checked on 2026-11-25 with Flutter 3.50.1, in the framework source and in widget tests. Reported first on a real Android phone with 3-button navigation.

- `showModalBottomSheet(useSafeArea: true)` wraps the sheet in `SafeArea(bottom: false)` (`material/bottom_sheet.dart`). It avoids the status bar and the sides only. The bottom inset is left to the content, so the sheet background can run under the bar.
- A sheet whose content pads its bottom by a constant (16 to 24) looks right with gesture navigation, since the handle fits in that padding. On 3-button navigation the bar (about 48dp) covers its last row, usually the action buttons.
- A sheet that only adds `MediaQuery.viewInsetsOf(context).bottom` for the keyboard has the same bug while the keyboard is closed.
- Fix at the call site, so a widget also shown in a dialog or a side pane is not padded there:

```dart
showModalBottomSheet<void>(
  context: context,
  isScrollControlled: true,
  useSafeArea: true,
  // useSafeArea leaves the bottom out.
  builder: (_) => const SafeArea(top: false, child: MySheet()),
);
```

- `SafeArea` reads `padding`, which drops to 0 while the keyboard is open. A sheet that also pads by `viewInsets` for the keyboard is not padded twice. Adding `viewPaddingOf(context).bottom` inside the content works too, but then needs a `max` with the keyboard inset.
- Find them all: search every `showModalBottomSheet` (and wrappers) and check each builder, or the widget it builds, for `SafeArea`, `paddingOf` or `viewPaddingOf`.
- Test: fake `tester.view.padding` and `viewPadding` at 48 logical px (multiply by `devicePixelRatio`), open the sheet, and expect its last button's bottom at or above `height - 48`. Then set `padding` to 0 and `viewInsets` to the keyboard to check nothing is counted twice. Run it once without the fix to see it fail.

## Scroll views: which ones clear the bar by themselves

Checked on 2026-11-26 with Flutter 3.50.1, in the framework source (`widgets/scroll_view.dart`, `BoxScrollView.buildSlivers`) and a widget test.

- `ListView` and `GridView` with `padding: null` pad themselves by `MediaQuery.padding` on the scroll axis, so the last item clears the bar.
- Give them any `padding` and that stops: a `ListView(padding: EdgeInsets.fromLTRB(16, 4, 16, 24))` ends 24 px from the screen edge, under a 48dp 3-button bar. Add `MediaQuery.paddingOf(context).bottom` to the bottom value yourself.
- `CustomScrollView` never adds it. A settings page built from `SliverPadding` with side padding only had its footer flush with the screen bottom (0 px, seen in a widget test). Add a last sliver: `SliverToBoxAdapter(child: SizedBox(height: MediaQuery.paddingOf(context).bottom + <extra>))`.
- `SingleChildScrollView` does not add it either (not a `BoxScrollView`). Wrap the page in `SafeArea` or pad by hand.
- `Scaffold` takes the bottom inset off the body's `MediaQuery` when `bottomNavigationBar` is set, even when that bar renders nothing (an ad slot that has not filled). Then neither the body nor the bar clears the system bar. A generous end space (for example 160) after the last item covers both cases and lets the last item be pulled well up the screen.
- Test: fake `padding` and `viewPadding` at 48, drag the list far past its end, and check the last item's bottom against `height - 48 - <extra>`.

## The app's own keyboard (InputMethodService)

Checked on 2026-11-20 on a Pixel 7a, Android 16 beta (SDK 36), 3-button navigation, app `targetSdk` 36. Not checked yet: Android 15 itself, gesture navigation.

- An IME window is edge to edge too. `adb shell dumpsys window windows` shows the `InputMethod` window with `pfl=EDGE_TO_EDGE_ENFORCED`, `fitSides=LEFT TOP RIGHT` (no bottom), and a frame down to the bottom of the screen. A native input view with no inset handling draws its last row under the back, home and recents buttons. Gboard looks fine, so the bug is easy to blame on the system.
- Fix in `onCreateInputView`: pad the root view's bottom by the navigation bar inset. Its background then fills the area under the buttons.

```kotlin
view.setOnApplyWindowInsetsListener { v, insets ->
    val bottom = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.R) {
        insets.getInsets(WindowInsets.Type.navigationBars()).bottom
    } else {
        0
    }
    v.setPadding(v.paddingLeft, v.paddingTop, v.paddingRight, bottom)
    insets
}
```

- The framework API is enough (no androidx.core needed): the system lays an IME out edge to edge only on Android 15+, and below API 30 the code pads nothing.
- `windowOptOutEdgeToEdgeEnforcement` is no way out: Android 16 ignores it for `targetSdk` 36.
- To check: `adb shell ime set <package>/.<Service>` shows the keyboard (save `settings get secure default_input_method` first and set it back after), focus a text field, screenshot.

## Approval points

Ask before:
- Turning the scrim off app-wide (state the dimming trade-off).
- Changing the layout of the bottom bar on gesture navigation or iOS.
- Installing a debug build on a device that has the store build.
- Committing, pushing, or opening a PR, unless the user already asked for it.

## Output

1. Root cause: scrim, layout, or both, with file:line of the regions and the bar widget.
2. The chosen option and its trade-off.
3. The diff: style function, root region, page overrides, bar layout, tests.
4. What was verified (tests, analyzer, device screenshots per mode and theme) and what was not.

## Acceptance checks

- [ ] Analyzer clean; existing and new tests pass.
- [ ] Cold start with 3-button navigation, light and dark: the bar matches the page on the native launch screen, the Flutter splash and the first page.
- [ ] Android 15+ with 3-button navigation, light theme: the bar shows the page color on every page, including pushed pages, dialogs and bottom sheets.
- [ ] Same in the dark theme.
- [ ] Every bottom sheet, 3-button navigation: its last button sits above the buttons, with and without the keyboard.
- [ ] Dark pages keep a dark bar with light icons in both themes.
- [ ] The floating bar keeps a gap above the 3 buttons, and content does not show between the buttons on that screen.
- [ ] Gesture navigation and iOS look the same as before.
- [ ] Opening the keyboard does not make the bottom bar jump.
- [ ] Android 14 or lower: the bar color follows the theme (the color field still applies there).
- [ ] An app keyboard (IME), 3-button navigation: its last row of keys sits above the buttons.
