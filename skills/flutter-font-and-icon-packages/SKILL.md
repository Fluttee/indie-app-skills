---
name: flutter-font-and-icon-packages
description: Pick and wire brand fonts and an icon package in a Flutter app without surprises in tests, release builds or app size. Covers the Material 3 letter spacing a custom TextTheme inherits, checking a family for Vietnamese and tabular digits, google_fonts loading order (bundled asset, device cache, network), how its errors behave in widget tests, the INTERNET permission that release Android builds need, and icon packages that ship extra font files the tree shaker cannot remove (lucide_icons_flutter variable fonts). Use when a user asks "use Google Fonts", "fonts missing in release", "google_fonts errors in tests", "why is the APK so big after adding icons", or "bundle fonts instead of downloading".
---

# Flutter font and icon packages

Checked on 2026-11-09 with Flutter 3.47.7, `google_fonts` 9.0.0 and `lucide_icons_flutter` 4.0.2, by reading the package sources and building a release APK.

## Activation triggers

- "Use Google Fonts", "load the brand fonts", "bundle the fonts".
- "Fonts work in debug but not in release" (Android).
- "google_fonts prints errors in tests".
- "The APK grew a lot after adding an icon package".

Not for: app icons or splash (see `app-icon-update`, `flutter-splash-screen`).

## google_fonts 9.0.0

- `GoogleFontsLite.getFont(family, textStyle: ...)` (import `package:google_fonts/google_fonts_lite.dart`) looks up any family by name, so you do not need the generated `GoogleFonts.<family>()` methods.
- Load order for each family and weight (`loadFontIfNecessary` in `lib/src/google_fonts_base.dart`):
  1. A matching `.ttf` / `.otf` in the app's assets (found through `AssetManifest`).
  2. The device cache from an earlier download.
  3. HTTP download, unless `GoogleFontsLite.config.allowRuntimeFetching = false` (then it throws: font not in assets).
- So bundling later needs no code change: add the files to `assets` with the names the package expects and they win over the network. Set `allowRuntimeFetching = false` once all are bundled, so a missing file fails loudly in development.
- Errors: a failed load is printed with `debugPrint` and rethrown into a future that `getFont` already handles with `.ignore()`. It does not fail a widget test or crash the app, but it fills the test log. The text falls back to the family listed in `fontFamilyFallback`.
- Widget tests have no network. A simple switch avoids the noise: a static flag on the app's font helper that `test/flutter_test_config.dart` turns off, and the helper then returns `TextStyle(fontFamily: family)` instead of calling `getFont`. Widget tests render text in the test font anyway, so text width checks are not meaningful there.
- Until fonts are bundled, the first launch shows the fallback font until the download finishes.

## Check a family before you pick it

- Vietnamese (or another script): read the `subsets` of the family in `https://fonts.google.com/metadata/fonts` (strip the leading `)]}'` line before parsing JSON). On 2026-11-10 these had no `vietnamese` subset: Figtree, Albert Sans, Outfit, Sora, DM Sans, Instrument Sans, Urbanist, Rubik.
- Fredoka has no Vietnamese letters either (checked 2026-12-24 in the font files). Baloo 2 is a close rounded match that has them: use it as the family for that locale, not only as a fallback, or one word mixes both fonts.
- Tabular digits: many sans families have proportional digits by default, so countdowns and durations jitter. Download one weight (`https://fonts.gstatic.com/s/a/<sha256>.ttf`, hash from `google_fonts_lite.dart`) and list GSUB features with fontTools; if `tnum` is there, set `fontFeatures: [FontFeature.tabularFigures()]` on number styles instead of adding a mono family.
- Google Sans Flex (checked 2026-11-10): in `google_fonts` 9.0.0 as static weights 100 to 900, about 128KB each; full Vietnamese; digits proportional by default, `tnum`, `lnum`, `zero`, `frac` present. Rendered on an iOS 27.0 simulator through `GoogleFontsLite.getFont`; not yet checked on an Android release build.

## Release Android builds need INTERNET

The Flutter template puts `android.permission.INTERNET` only in `src/debug` and `src/profile` manifests. Anything that loads from the network at runtime (a backend SDK, google_fonts downloads, network images) works in debug and fails in release unless the main `src/main/AndroidManifest.xml` declares it.

## Icon packages and app size

- Icon fonts in a package are tree-shaken only when used through `IconData` constants that the tree shaker can see. Extra font families a package declares in its own `pubspec.yaml` are bundled as they are.
- `lucide_icons_flutter` 4.0.2 declares `Lucide` (tree-shaken to about 3KB in a test build) plus six variable fonts `Lucide100` to `Lucide600` (`assets/build_font/LucideVariable-w*.ttf`). They added about 3.1MB to the release APK even though only `LucideIcons` (the default font) was used.
- Options: accept the size, find a package without the extra fonts (read its `pubspec.yaml` `flutter: fonts:` first), or build a font with only the icons you use (maintenance cost).
- Not verified yet: how much of `libapp.so` the `google_fonts` family table takes. Measure with `flutter build apk --release --analyze-size --target-platform android-arm64` before deciding.

## Custom TextTheme and Material 3 letter spacing

Checked 2026-11-27 with Flutter 3.50.1 by reading `material/typography.dart` and `material/theme_data.dart`, then comparing screenshots on an iOS simulator.

- `ThemeData` merges a custom `textTheme` over the Material 3 defaults (`defaultTextTheme.merge(textTheme)`, defaults from `Typography.englishLike2021`). A style that leaves `letterSpacing` null keeps the default value.
- M3 defaults: bodyLarge 0.5, bodyMedium 0.25, bodySmall 0.4, labelLarge 0.1, labelMedium and labelSmall 0.5, titleMedium 0.15, titleSmall 0.1, titleLarge and headlines 0.
- Symptom: with a brand font, body and label text look spaced out next to titles, most visible in Vietnamese with many diacritics.
- Fix: set `letterSpacing` explicitly (usually `0`) on every style of the custom `TextTheme`, not only on the ones that look wrong. Widgets that copy a theme style with `copyWith` then inherit `0` too.

## Checks

- [ ] `flutter build apk --release`, install, open with no cached fonts: text loads (needs INTERNET) or uses bundled files.
- [ ] Unzip the APK and list `assets/flutter_assets/` and the `fonts/` entries of each package to spot fonts you did not expect.
- [ ] Widget tests run without google_fonts errors in the log.

## Brand icons the icon font does not have

Checked 2026-11-26 with Flutter 3.50.1 and `lucide_icons_flutter` 4.0.1 on Android and macOS.

Lucide 4.x ships no brand icons (GitHub, X, Discord). Options:

| Option | Trade-off |
|---|---|
| Monochrome PNG + `ImageIcon` | No new dependency; tints like an icon; three files per icon |
| `flutter_svg` + the SVG | Sharp at any size; one more dependency; tint with `colorFilter` |
| A brand icon package (Font Awesome, Simple Icons) | Many brands; adds a font and its size to the app |

The PNG route, when only one or two marks are needed:

1. Take the official SVG (for GitHub: Octicons `mark-github`, MIT) and keep it in the repo with a README that names the source, version and license.
2. Render it at 1x, 2x and 3x with headless Chrome, transparent background:
   `"<chrome>" --headless=new --screenshot=out.png --force-device-scale-factor=<N> --default-background-color=00000000 --window-size=24,24 icon.svg`
3. Put the files at `assets/<name>.png`, `assets/2.0x/<name>.png`, `assets/3.0x/<name>.png` and list `assets/<name>.png` in `pubspec.yaml`.
4. `leading: const ImageIcon(AssetImage('assets/<name>.png'))`. `ImageIcon` uses only the alpha channel and paints the `IconTheme` color, so it follows the theme like the other icons.

Test it with `find.byWidgetPredicate((w) => w is ImageIcon && w.image == const AssetImage('assets/<name>.png'))`.
