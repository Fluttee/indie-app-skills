---
name: flutter-splash-screen
description: Build or update the launch flow of any Flutter app so the native launch screen (Android, Android 12+ SplashScreen API, iOS LaunchScreen.storyboard), the Flutter splash and the first app screen hand over without a flash, a jump of the logo, a blank frame or a color change. Works with hand-written native resources or flutter_native_splash, and with a splash built as a bootstrap overlay or as a router route. Covers the splash layout, matching logo size and background colors in light and dark, precaching the logo before the first frame, moving startup work behind the splash, a minimum splash duration, following the theme picked in the app, fading the splash out over the app, retry on startup failure, and widget tests. Use when a user asks to "add / redesign / update the splash screen", "add a slogan or animation to the splash", "the splash flashes white / black", "the logo jumps or blinks after the launch screen", "the splash ignores dark mode or the in-app theme", or "the splash disappears too fast".
---

# Flutter splash screen

A good launch is three screens that look like one: the **native launch screen** (drawn by the OS before Dart runs), the **Flutter splash** (the first Flutter frame, shown while the app starts) and the **first app screen**. The user should see the logo appear once, in one place, at one size, on one background, then the app fade in.

Most splash bugs are a mismatch between two of the three: a different logo size or position, a different background color, a theme that changes on the hand-off, a logo that decodes one frame late, or a crossfade that lets the empty window show through.

This skill is project-agnostic. Every name, size, color and duration below is an example default: take the real ones from the project and the user.

## Activation triggers

- "Add / redesign / update the splash", "add a slogan / tagline under the name", "animate the splash".
- "White (or black) flash when the app opens", "the logo jumps / blinks / resizes after the launch screen".
- "The splash is light while the app is set to dark", "native splash does not match the app colors".
- "The splash only flashes for a split second" or "the splash stays too long".

Not for: changing an existing launcher icon's artwork (`app-icon-update`; making the icons from a logo drawn in code is in step 4 here), onboarding screens, or a web-only app.

## Hand-off rules

These make the three screens look like one. Keep them whatever the splash shows:

1. **The logo does not move.** Same center, same size, same corner radius on the native screen and the first Flutter frame. It is already drawn on that frame and does not animate in. (If the user wants a logo animation, put it on the first screen after the splash, not on the splash. See "Animated logo" in step 4.)
2. **Same background** in light and dark on all three screens, including the Android window behind Flutter.
3. **Text hangs under the logo** without taking part in centering, so adding or removing a line never shifts the logo.
4. **No text on the native screens.** It cannot be localized or scaled and would jump when Flutter draws real text.
5. **Animations respect reduce motion** (`MediaQuery.disableAnimationsOf`): keep fades, drop movement.
6. **Animations end inside the minimum duration**, so the splash never leaves mid-animation.

## Content defaults

Propose these, but follow the user's or the project's design if it differs:

- Logo, app name, optional short slogan. No progress bar, tips, ads or credits unless asked.
- Name fades in after the hand-off, slogan a beat later (about 250 ms) rising a few px (about 8).
- Logo 96 dp, minimum duration about 1000 ms, splash fade-out about 350 ms, theme change about 300 ms.

## Required inputs

Ask only for what the codebase cannot answer:

1. Logo asset (prefer the 1024 px app icon PNG) and its shape: rounded app icon (corner radius ratio, iOS-like is about 0.225) or a bare mark on the background.
2. Text to show (name, slogan) and where the app's strings live (localization or constants).
3. Background color for light and dark. Default: the app's scaffold / canvas color in each mode.
4. Whether the app has a theme setting (light / dark / system) and where it is stored.
5. Whether the minimum duration should be a constant or come from the app's config / Remote Config.

## Artifacts read

- `pubspec.yaml`: `flutter_native_splash` (and its config block or `flutter_native_splash.yaml`), router package, state / DI setup.
- `lib/main.dart` and whatever builds the root widget: what is awaited before `runApp`, whether `FlutterNativeSplash.preserve` / `remove` is used.
- The current splash, if any: an overlay widget, a `MaterialApp.home`, or a route (`/splash` in go_router / auto_route, a redirect that waits for init). Its tests.
- Theme: light and dark canvas colors, how `themeMode` is resolved, where the theme setting is read.
- Android: `android/app/src/main/res/values*/styles.xml`, `values*/colors.xml`, `drawable*/launch_background.xml`, splash drawables, `AndroidManifest.xml` (`LaunchTheme`, `NormalTheme`).
- iOS: `ios/Runner/Base.lproj/LaunchScreen.storyboard`, `Assets.xcassets/LaunchImage.imageset`, background colorsets. For flavors, the per-flavor storyboards or asset catalogs too.

## Workflow

### 1. Map the project and measure the hand-off

Write down:

- **Native side owner**: hand-written resources, or `flutter_native_splash` generated them (its files carry generated names like `background.png`, `splash.png`, `android12splash.png`, `LaunchBackground.imageset`). If the package owns them, change its config and regenerate. Do not hand-edit generated files.
- **Flutter splash shape**: none (all init awaited before `runApp`, the native screen stays up), an overlay bootstrap, or a route.
- For each of the three screens: background color (light and dark), logo size in dp / pt, position, corner radius. Read values from the files, not screenshots. Every difference is a visible jump.

Report this table to the user before changing anything when the project already has a splash.

### 2. Native launch screens

Pick one path and stay on it:

- **Hand-written** (full files): [references/native.md](references/native.md).
- **flutter_native_splash** (config): [references/flutter-native-splash.md](references/flutter-native-splash.md).

Either way the result must be:

- One background color for light and dark, used by the Android launch theme, the Android `NormalTheme` window (so the window behind Flutter is not default white or black) and the Android 12+ splash background, and by an iOS colorset with a dark appearance.
- Android 12+: logo at its splash size in the center of the 288 dp icon canvas, inside the 192 dp visible circle.
- Android below 12 and iOS: the same logo, centered on the full screen (not the safe area), at the same size.
- A comment next to each hand-written native color naming the Dart constant and the other platform's file.

### 3. Flutter splash shape

Choose with the user when the project does not already decide it:

- **Overlay bootstrap (recommended)**: `runApp` a small widget whose first frame is the splash, which runs startup and fades out over the app. Works with any router, keeps the app's state when the splash goes away. Code: [references/flutter.md](references/flutter.md).
- **Splash route** (project already routes `/splash`): keep it, but apply the same rules. Its first frame matches the native screen, the logo is precached, it holds for the minimum duration, and it leaves with a fade transition (`CustomTransitionPage` in go_router) instead of a push animation. Make sure deep links and notification taps still reach their target after it.
- **Native screen only** (all init before `runApp`): acceptable when startup is fast. Otherwise move the slow awaits into a bootstrap so the user sees a Flutter splash instead of a frozen native one. If the project uses `FlutterNativeSplash.preserve`, call `remove` when the first app frame is ready.

### 4. First frame already has the logo

- In `main`: `WidgetsFlutterBinding.ensureInitialized()..deferFirstFrame()`, precache the logo, `allowFirstFrame()` in `whenComplete`. The native screen stays up until then. With `flutter_native_splash`, `preserve` / `remove` around the precache does the same; use one mechanism, not both.
- Precache at the size it is drawn (`ResizeImage` at `size * devicePixelRatio`) with the same `ImageConfiguration` the `Image` widget builds, or the cache misses and the logo still decodes a frame late.
- Cap the wait (about 500 ms) and swallow every error: the first frame waits on this future.
- SVG logo: pre-load it with the SVG package's cache API instead, or ship a PNG for the splash.

#### Logo drawn in code: one widget makes the splash and the icons (checked 2026-12-11, Flutter 3.50, flutter_launcher_icons 0.14, flutter_native_splash 2.4)

- A logo painted with a `CustomPainter` needs no image to precache. A test file outside `test/` (for example `tool/branding/render_logo_test.dart`, run by the branding script, not by `flutter test`) renders it with `RenderRepaintBoundary.toImage(pixelRatio: 4)` into the native splash PNGs (96 dp and the 288 dp Android 12 canvas) and into the launcher icon sources. The native splash, the first Flutter frame and the icon then share the same pixels, and the icon is made again by one command (keep that command in the branding README).
- Keep the mark free of text: widget tests draw text with a box font, so a letter in the logo renders as boxes.
- Launcher icon: render it at 256 logical px at 4x for the 1024 px PNG, on an opaque background, because iOS refuses transparency. Leave a small margin inside the painter for glows and shadows, or the edges get cut.
- Android adaptive icon: `flutter_launcher_icons` with `adaptive_icon_foreground` writes `mipmap-anydpi-v26/ic_launcher.xml` with `android:inset="16%"` around the foreground. So render the foreground nearly full canvas (the mark at about 90% of it) on a clear background. A mark already shrunk to the 66% safe zone ends up about a third of the icon. Put `adaptive_icon_background` as a color, then check `values/colors.xml`: the generator appended `ic_launcher_background` with a tab and no final newline.
- After a regenerate, uninstall the app before checking: iOS caches launch screens, and hot restart shows neither the splash nor the icon.

#### Animated logo (checked 2026-11-21, Flutter 3.50, iOS simulator debug build)

- A raster logo can only fade, scale or turn as a whole. To move parts of it (draw a ring, grow strokes, turn an inner mark while the tile stays still), paint it with a `CustomPainter` built from the icon's source vector: same view box, same transform order, same corner ratio, same colors.
- The painted rest pose must equal the native logo pixel for pixel. Check it once by rendering the widget to PNG in a test (`RenderRepaintBoundary.toImage`) and diffing it against the launcher PNG at the same size. Only the anti-aliased corner edge may differ.
- Keep the splash logo still. The splash covers the busiest part of startup: SDK init, the first app frame and plugin calls all land there. Tickers run on wall-clock time, so a motion there skips most of its frames and looks like a jump. A short motion on the splash (a 650 ms turn and back) was barely visible in a debug build, and the fade-out shrank to about 2 frames.
- Play the motion on the first screen after the splash, such as a first-run welcome. That screen builds under the splash, so start its entrance only once the splash is gone. Have the overlay expose a "still covered" `ValueListenable<bool>` through an `InheritedWidget` above the app, and set it to false when the fade-out ends. The screen starts its controller then, or right away when there is no splash, as when the screen opens later. Return a cancel function and call it in `dispose`. A fixed delay, or an empty lead pose as long as the fade, does not work: the stall is longer and differs per device.
- Drive the logo and the screen's staggered entrance from one controller, so they stay in step and start together.
- Wrap the `CustomPaint` in a `RepaintBoundary` so each tick does not repaint the text around it. When reduce motion is on, jump the controller to its end.
- Not verified yet: the Android 12+ hand-off with a painted logo, and smoothness in a profile build on a real device.

#### The splash logo flies into the first screen (checked 2026-12-25, Flutter 3.50, widget tests; seen on a real Android phone 2026-12-26)

Seen by eye on a Pixel 7a (Android 17 beta, 3-button navigation), release build, cold start, 2026-12-26: no jump at the hand-off and the flight looked smooth. Not measured frame by frame, and not yet seen on a real iPhone.

When the splash logo itself should break apart or fly into the first screen (parts landing on a board, the name moving to the title), the first screen owns the motion and the overlay hands over to it without a fade:

- Split the raster logo into layers (for example the main shape and a tool on top) from the same source that draws the icon, at the splash size, transparent. Check once that the layers stacked equal the icon (mean pixel difference near 0). Precache every layer in `main` with the logo.
- A small hand-off object passed down through an `InheritedWidget` above the app: `claim(start)` returns false once the overlay has started leaving or another screen claimed it. The first screen claims in `didChangeDependencies` only when it is the route on top, reduce motion is off and it has something to show; a deep link or a screen pushed over it must not claim.
- The claiming screen draws the splash pose itself (same background, the layers at the splash logo's exact place and size), so its first frame equals the splash. After the app's first `endOfFrame`, the overlay removes itself at once (no fade, since the screen under it looks the same), waits one more `endOfFrame`, then calls `start`. With no claim it fades out as before.
- In `start`, measure the targets (`GlobalKey` rects of the board and title), then run the controller from a post-frame callback: starting it in the same frame lets the heavy first frame eat the opening.
- Stop the entrance and show the plain screen when the size changes mid-way or another route covers the screen. Wait for it to end before showing in-app messages or dialogs. Keep the real title in semantics while it is hidden (`Opacity(alwaysIncludeSemantics: true)`) and block taps (`AbsorbPointer`) during the flight.
- Widget tests: the overlay leaves at once when a screen claims, no claim once it is leaving, no entrance behind a pushed route, none with reduce motion on or nothing to show. A test helper that turns animations off for every screen test hides the entrance: override it in that test.

### 5. Startup work behind the splash

- Start heavy work (storage, DI, config, Firebase, ads) after `WidgetsBinding.instance.waitUntilFirstFrameRasterized`. On Android, plugin calls during startup run on the main thread and can delay the first frame.
- **Minimum duration**: measured from when the splash appears, not from when startup ends. If reading it fails, open the app anyway. If it comes from Remote Config, only values already activated at startup apply: say so in the config docs.
- **Hand-off**: build the app under the splash, wait for `SchedulerBinding.instance.endOfFrame` (the first app frame is the slowest), then fade the splash out over the app and remove it when the fade ends. Do not crossfade: at 50 % each, the empty window shows through.
- While it fades: `IgnorePointer` on the splash, `ExcludeSemantics` on the app until the fade starts.
- **Failure**: catch startup errors, log them with the project's logger / crash reporter, show a retry action on the splash. Never leave the user on a splash that never ends.

### 6. Theme

- Native launch screens follow only the **system** theme. iOS has no way around it. Android 12+ can follow an in-app choice only through native code (`UiModeManager.setApplicationNightMode`): ask before adding it.
- So the Flutter splash starts on `ThemeMode.system`, reads the saved theme alongside startup, and animates to it (`MaterialApp.themeAnimationDuration`). If reading fails, stay on system.
- The splash uses the app's light and dark `ThemeData`, so its canvas is the app's canvas. Apps without a theme setting skip this step.

### 7. Tests

Widget tests that pin the hand-off, placed next to the project's other app-level tests. Checklist in [references/flutter.md](references/flutter.md#tests). Drop the ones for features the project does not have (theme setting, configurable duration).

## Pitfalls

- Hot reload and hot restart do **not** show native launch screen changes. Do a full rebuild. iOS caches the launch screen: delete the app (on a simulator, sometimes restart it) before judging.
- The Android 12+ splash icon shows when the app is opened from the launcher. Launching from the IDE can skip it.
- Android `NormalTheme` with the default white or black window background flashes between the native screen and the first Flutter frame, and on resume.
- Logo corner radius differs between native and Flutter: corners visibly change at the hand-off.
- iOS launch image sized in pixels instead of points shows the logo 2 or 3 times too big.
- Dark background changed in Dart but not in `values-night` / the colorset dark appearance: light flash on dark devices.
- `flutter_native_splash` regenerates and overwrites hand edits. Pick one owner.
- Flavors: each flavor's native resources need the same change.
- Debug builds on a simulator stutter at the hand-off. Judge smoothness in a profile build on a real device.
- **Logo jumps up on Android 14 and lower with 3-button navigation** (measured 2026-11-26, Flutter 3.50, Android 13 phone, 1080x2408): the Android 12+ system splash centers the logo on the full screen, but below Android 15 the Flutter view stops above the navigation bar, so a logo centered in Flutter sits half the bar higher (68 px here, about 26 dp). Seen the same in three apps with this skill's layout; Android 15+ (edge-to-edge forced) and gesture navigation hide it. Flutter cannot read the bar height when it does not draw under it, so an offset is not possible. Likely fix, not verified yet: `SystemChrome.setEnabledSystemUIMode(SystemUiMode.edgeToEdge)` before `runApp`, then check every bottom bar and pinned button keeps its `SafeArea`. To measure: record a cold start with `adb shell screenrecord`, split it with `ffmpeg -vf fps=10`, and compare the logo's center row on the native and the first Flutter frames.

## Approval points

Ask before:
- Adding native Kotlin / Swift code (for example Android 12+ following the in-app theme).
- Adding, removing or switching to / from `flutter_native_splash`.
- Changing the splash shape (route to overlay or the reverse), or moving init out of `main`.
- Adding a config or Remote Config parameter (it must be created in the console too).
- Changing logo artwork, app name or the agreed design.
- Committing, pushing, or opening a PR, unless the user already asked for it.

## Output

1. The table from step 1: what differed between the three screens and what now matches.
2. The diff: native resources or package config, `main`, the splash / bootstrap, config, tests.
3. What was verified (analyzer, widget tests, cold starts per platform and theme) and what was not.

## Acceptance checks

- [ ] Analyzer clean, splash tests pass.
- [ ] Cold start from the home screen, light and dark system theme, Android 12+, Android 11 or lower, iOS: same background, logo does not move, resize or blink at the hand-off.
- [ ] App theme opposite to the system (if the app has a theme setting): splash starts on the system theme and fades to the app theme, no flash when the app appears.
- [ ] Fast start: the splash stays at least the minimum duration. Slow start: it leaves as soon as the app is ready.
- [ ] Reduce motion on: nothing moves, fades still play.
- [ ] Startup failure (force an exception): retry appears and works.
- [ ] Deep link or notification tap on a cold start still opens its target.
- [ ] Screen reader: nothing from the app is read while the splash covers it.
- [ ] Profile build on a real device: no visible stutter when the splash fades.
