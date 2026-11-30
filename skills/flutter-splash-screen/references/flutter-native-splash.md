# flutter_native_splash path

Use when the project already depends on `flutter_native_splash`, or the user prefers generated native files. Checked against 2.4.8. Check the installed version's README in `~/.pub-cache/hosted/pub.dev/flutter_native_splash-<version>/README.md` before relying on the keys below; they change between major versions.

## Config

In `pubspec.yaml` under `flutter_native_splash:` or in `flutter_native_splash.yaml`:

```yaml
flutter_native_splash:
  color: "#F5F5F5"          # light canvas of the app
  color_dark: "#111111"     # dark canvas of the app
  image: assets/splash/logo.png        # 4x PNG, see sizing
  image_dark: assets/splash/logo.png   # only if the dark logo differs

  android_12:
    color: "#F5F5F5"
    color_dark: "#111111"
    image: assets/splash/logo_android12.png
    # icon_background_color only if the logo needs a filled circle behind it

  # Optional: fullscreen, branding (keep it off: no text on native screens)
```

Regenerate with `dart run flutter_native_splash:create` (`-p <file>` for a yaml elsewhere). Flavors use one `flutter_native_splash-<flavor>.yaml` per flavor and `--flavor <name>`, `--flavors a,b` or `--all-flavors`. iOS flavors also need each generated `LaunchScreen<Flavor>.storyboard` wired in Xcode, as the README describes. Never hand-edit the files it writes; they are overwritten on the next run.

## Sizing so the logo matches Flutter

- **`image`** (Android below 12, iOS): a PNG sized for 4x pixel density, drawn centered. So the PNG is 4 x `logoSize` px (a 96 dp logo is a 384 px PNG, no extra padding). The drawn logo must equal `logoSize` dp / pt.
- **`android_12.image`**: the system icon canvas. Without `icon_background_color`: 1152 x 1152 px (288 dp at 4x), logo inside a 768 px circle (192 dp). With it: 960 x 960 px, logo inside a 640 px circle. For a 96 dp logo without a background, draw it 384 px wide in the center of the 1152 px canvas.
- Rounded app icon logos: bake the corner radius into the PNG with the same ratio the Flutter widget uses.

## Holding the native screen

```dart
void main() {
  final binding = WidgetsFlutterBinding.ensureInitialized();
  FlutterNativeSplash.preserve(widgetsBinding: binding);
  unawaited(SplashScreen.precacheLogo().whenComplete(FlutterNativeSplash.remove));
  runApp(AppBootstrap(/* ... */));
}
```

`preserve` defers the first frame like `deferFirstFrame`. Use one of the two, not both. Do not keep the native screen up for the whole startup: the user then stares at a frozen screen with no retry. Remove it as soon as the Flutter splash can draw.

## Render the logo from the Flutter widget

When the Flutter splash draws its logo as a widget (a painted mark, `FlutterLogo`), render that same widget into the native images instead of exporting them by hand, so both show the same pixels. Checked 2026-11-30, Flutter 3.50.1:

- A `testWidgets` file outside `test/` (so `flutter test` does not run it), run by the regenerate script: pump the widget in a `RepaintBoundary` inside a `SizedBox.square` of the canvas size (logo size for `image`, 288 for `android_12.image`), then in `tester.runAsync` call `toImage(pixelRatio: 4)` and write `toByteData(format: png)`.
- Keep the logo free of text: tests draw text as boxes.
- A widget test can keep the native colors in sync: read the yaml and the generated `values-v31/styles.xml` (`windowSplashScreenBackground`) and compare them with the theme's colors.

## Side effects to undo (checked 2026-11-30)

flutter_native_splash 2.4.8 and flutter_launcher_icons 0.14.4, run on a Flutter 3.50 project:

- flutter_native_splash parses and rewrites all of `ios/Runner/Info.plist` (new indentation, comments shifted) only to add `UIStatusBarHidden` false, the default. With `fullscreen: true` it also adds `UIViewControllerBasedStatusBarAppearance`, which then must stay.
- flutter_launcher_icons sets **every** build setting line containing `ASSETCATALOG` in `project.pbxproj` to the icon name, so `ASSETCATALOG_COMPILER_GENERATE_SWIFT_ASSET_SYMBOL_EXTENSIONS = YES` becomes `= AppIcon`. With the default name `AppIcon` nothing else is needed from that edit.
- flutter_launcher_icons with `web.generate` drops the last line break of `web/manifest.json`, and writes legacy iOS icon sizes (57, 50, 72) into the appiconset. Xcode 26 built them with no warning.
- A regenerate script can save those three files before and copy them back in an `EXIT` trap (so a failed run restores them too), and refuse settings that need them (`fullscreen`, web colors, flavors, a custom iOS icon name).
- flutter_native_splash only edits the `LaunchTheme` style. Pointing `NormalTheme`'s `windowBackground` at a color resource with the splash color survives reruns. It rewrites the styles file from its template only when the file is missing.

## Seeing the native splash on an iOS simulator

- A debug build opened from the home screen or `simctl launch`, without `flutter run` attached, stayed on a black screen (Flutter 3.50.1, iOS 26 simulator). It says nothing about the launch screen. Judge it under `flutter run`.
- The launch is too short for screenshots in a loop. Record it: `xcrun simctl io <device> recordVideo --codec=h264 launch.mp4` in the background, run `flutter run`, stop the recording with SIGINT, then `ffmpeg -i launch.mp4 -vf fps=10 frames/%03d.png`. Compare the logo's bounding box across frames (`magick f.png -crop ... +repage -fuzz 8% -format '%@' info:`).
- Dark mode: `xcrun simctl ui <device> appearance dark`, uninstall, reboot the simulator, then record as above (checked 2026-11-30: the `color_dark` launch screen showed). Set it back to `light` after.
- After changing the launch screen, uninstall the app. If the old launch screen still shows, shut down and boot the same simulator: iOS caches the launch snapshot.

## What the package does not do

- Follow the in-app theme (native screens follow the system).
- Fade into the app: that is the Flutter splash's job ([flutter.md](flutter.md)).
- Keep the Android `NormalTheme` window color in sync on every version: after generating, check `values*/styles.xml` that `NormalTheme` uses the splash color, not the default white or black.
