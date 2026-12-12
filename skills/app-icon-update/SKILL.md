---
name: app-icon-update
description: Change the artwork of an existing app icon (resize, rotate or redraw the mark) in a Flutter or native mobile app and carry the change to every copy of it, so the icon looks the same size on iOS and Android and no old copy is left behind. Covers the Android adaptive icon visible area, iOS 26 .icon layers, launcher-icon generators, native launch images, notification icons, web and landing icons, and share images. Use when a user says "the icon looks too big on Android / too small on iOS", "rotate / resize the logo in the app icon", "update the app icon everywhere", or "is the old icon still used anywhere".
---

# App icon update

An icon change is rarely one file. The mark is copied into launcher icons, launch screens, notification icons, web and landing assets and share images, and each platform shows a different part of the canvas. Change the sources, regenerate, then hunt down every copy.

This skill is project-agnostic. Paths such as `<icons>/` stand for the project's icon source folder.

## Why the same artwork looks bigger on Android

An Android adaptive icon is drawn on a 108dp canvas, but launchers show only about the middle 72dp through the mask (circle, squircle or rounded square). The safe zone for content is a 66dp circle.

So a mark drawn at the same ratio on both platforms looks about 1.5 times bigger on Android:

| Mark diameter in its canvas | iOS (whole 1024 canvas visible) | Android (72 of 108 visible) |
| --- | --- | --- |
| 56% | 56% of the icon | 84% of the icon, almost touching the mask |

### Ratios that worked (round mark, Nov 2026)

Chosen by the user from side-by-side renders, for a round mark (a ring with a few spokes, full-bleed solid background):

| Platform | Mark diameter | In canvas terms |
| --- | --- | --- |
| iOS (rounded square) | 67% of the icon width | about 685 px of 1024 |
| Android adaptive | 71% of the visible 72dp | about 51dp of 108 (47%), inside the 66dp safe zone |

- Compared for iOS: 63% looked lost at home-screen size, 71% looked cramped against the rounded corners, 67% was picked.
- The two platforms look about the same size at these numbers because the circular Android mask trims more around a round mark.
- A square or wide mark needs its own comparison. Treat these as a starting point, not a rule.

Size each platform against what is visible, not against its canvas. Pick the ratio by rendering both side by side (rounded square for iOS, circle and rounded square masks for Android) at home-screen size, not by numbers alone. A circle inside a circular mask needs a higher ratio than the same mark in a rounded square to look the same size, because the mask cuts the corners away.

## Sources first, then regenerate

1. Edit the vector sources, not generated files. Scale and rotate about the canvas centre with a group:
   - SVG: `<g transform="translate(c c) scale(k) translate(-c -c) rotate(deg c c)">`
   - Android VectorDrawable: `<group android:pivotX="c" android:pivotY="c" android:scaleX="k" android:scaleY="k" android:rotation="deg">`. Positive rotation is clockwise, like SVG.
   - Uniform scale and rotation about the same pivot commute, so their order does not matter.
2. Render the raster master (1024 PNG) from the SVG with headless Chrome, not ImageMagick's built-in SVG renderer:
   `chrome --headless=new --hide-scrollbars --force-device-scale-factor=1 --window-size=1024,1024 --screenshot=out.png file://page.html`
3. Run the launcher-icon generator and review its side effects. Generators can rewrite unrelated files (colors.xml losing a trailing newline, Xcode project references). Restore anything that is not an icon.
4. Validate:
   - Android vectors: `aapt2 compile <file>.xml -o <dir>` from the SDK build-tools.
   - iOS 26 `.icon`: `xcrun actool <path>/AppIcon.icon --compile <dir> --platform iphoneos --minimum-deployment-target <ver> --app-icon AppIcon --output-partial-info-plist <dir>/p.plist`, then look at the rendered PNG. Verified on Xcode 27.1 (Nov 2026): a `<g transform>` with scale and rotate in the layer SVG compiles and renders correctly.

## Placeholder icon drawn in code

Checked 2026-11-30 (Flutter 3.50.1, `launcher_icons` 0.16 as a dev dependency). For an app with no artwork yet, draw a placeholder that can be regenerated:

- A `flutter test` file under `tool/` (for example `tool/make_icons_test.dart`) paints with `dart:ui` `PictureRecorder` and `Canvas`, then `picture.toImage(w, h)` and `toByteData(format: ImageByteFormat.png)`, and writes the files.
- Outputs: the 1024 px icon, the Android adaptive foreground (art inside the 66% safe zone, transparent background), and the iOS `LaunchImage` PNGs at @1x, @2x and @3x.
- Then run the generator: `dart run launcher_icons` (the config sets the adaptive background color and, for iOS, `remove_alpha: true`).
- Keep a README next to the script with both commands: the `flutter test` command for the script and the generator command. Commit the script, so the placeholder can be redrawn when the artwork changes.

## Keep the splash hand-off still

If the native launch screen and the first Flutter frame both show the icon, they must match in size, position and rotation, or the logo jumps. When the icon artwork changes, also redo:

- Android launch drawable (vector or bitmap used by the SplashScreen API).
- iOS `LaunchImage` assets shown by `LaunchScreen.storyboard`. These are plain PNGs that no generator touches.

Check by rendering the native version and the in-app version at the same size and diffing the pixels. See the `flutter-splash-screen` skill for the hand-off itself.

## Copies to hunt down

Search by geometry (distinctive path numbers, radii) and by file names (`icon`, `logo`, `launch`, `splash`, `og`, `favicon`), then look at each image:

- [ ] iOS: appiconset PNGs and the `.icon` layer (generator), `LaunchImage` (manual)
- [ ] Android: adaptive foreground and monochrome, legacy mipmap PNGs (generator), launch drawable, small notification icon (status bar glyph), large notification bitmap (manual)
- [ ] macOS and web icons (generator)
- [ ] In-app widgets that show the icon (usually one asset; confirm they all use it)
- [ ] Landing: favicon, apple-touch-icon, manifest icons, header image copy
- [ ] Share image (`og-image`): often has no source file. Redraw only the mark region in place; verify the redraw by first rendering the old mark and diffing it against the original
- [ ] Store consoles, outside the repo: Play 512 icon and feature graphic. The App Store takes the icon from the build

Legacy Android mipmap PNGs are generated from the shared raster master, so they follow the iOS ratio. They are used only below API 26.

## Web caching

Favicons and share images keep showing the old version for a while: browser favicon caches, the site's own `Cache-Control` on assets, and social link previews (re-scrape with the platform's sharing debugger).
