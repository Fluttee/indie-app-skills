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

## What the package does not do

- Follow the in-app theme (native screens follow the system).
- Fade into the app: that is the Flutter splash's job ([flutter.md](flutter.md)).
- Keep the Android `NormalTheme` window color in sync on every version: after generating, check `values*/styles.xml` that `NormalTheme` uses the splash color, not the default white or black.
