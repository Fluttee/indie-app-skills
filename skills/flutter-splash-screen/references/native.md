# Native launch screens

Example values: logo 96 dp / pt, light background `#F5F5F5`, dark background `#111111`, logo fill `@color/brand`. Replace them with the app's canvas colors and logo size. The logo size must equal the Flutter splash `logoSize`.

## Android

### Colors

`android/app/src/main/res/values/colors.xml`

```xml
<?xml version="1.0" encoding="utf-8"?>
<resources>
    <!-- Launch screen background. Keep in sync with the light canvas color in
         lib/.../app_theme.dart, the dark one in values-night/colors.xml, and
         ios/Runner/Assets.xcassets/LaunchBackground.colorset. -->
    <color name="splash_background">#F5F5F5</color>
    <color name="brand">#1E5EFF</color>
</resources>
```

`android/app/src/main/res/values-night/colors.xml`

```xml
<?xml version="1.0" encoding="utf-8"?>
<resources>
    <color name="splash_background">#111111</color>
</resources>
```

### Styles (all Android versions)

`values/styles.xml` (and the same in `values-night/styles.xml` with `Theme.Black.NoTitleBar` parents):

```xml
<style name="LaunchTheme" parent="@android:style/Theme.Light.NoTitleBar">
    <item name="android:windowBackground">@drawable/launch_background</item>
</style>
<!-- The window behind Flutter while it runs. Same color as the launch
     screen, so nothing flashes on the hand-off or on resume. -->
<style name="NormalTheme" parent="@android:style/Theme.Light.NoTitleBar">
    <item name="android:windowBackground">@color/splash_background</item>
</style>
```

### Android 12+ system splash

`values-v31/styles.xml` (and `values-night-v31/styles.xml` with `Theme.Black.NoTitleBar`):

```xml
<style name="LaunchTheme" parent="@android:style/Theme.Light.NoTitleBar">
    <item name="android:windowBackground">@drawable/launch_background</item>
    <item name="android:windowSplashScreenBackground">@color/splash_background</item>
    <item name="android:windowSplashScreenAnimatedIcon">@drawable/splash_icon</item>
</style>
```

Dark mode comes from `values-night/colors.xml`, so no separate color is needed here.

### Splash icon

`drawable/splash_icon.xml`: a 288 dp canvas (the Android 12+ icon size without an icon background, of which only the inner 192 dp circle is visible) with the logo drawn at 96 dp in the center (offset 96). The same drawable is reused by the pre-12 layer list, so both show the logo at 96 dp.

```xml
<?xml version="1.0" encoding="utf-8"?>
<!-- Splash logo: the rounded app mark, 96dp centered in a 288dp canvas so
     Android 12+ shows it unclipped. Matches the Flutter splash logo size and
     corner ratio, so the hand-off does not move or resize it. -->
<vector xmlns:android="http://schemas.android.com/apk/res/android"
    android:width="288dp"
    android:height="288dp"
    android:viewportWidth="288"
    android:viewportHeight="288">
    <!-- Rounded square 96..192 with corner radius 21.6 (0.225 x 96). -->
    <path
        android:fillColor="@color/brand"
        android:pathData="M117.6,96h52.8a21.6,21.6 0 0 1 21.6,21.6v52.8a21.6,21.6 0 0 1 -21.6,21.6h-52.8a21.6,21.6 0 0 1 -21.6,-21.6v-52.8a21.6,21.6 0 0 1 21.6,-21.6z" />
    <!-- The mark, drawn in its own viewport and scaled into the square:
         scale = 96 / mark viewport size, translate = 96. -->
    <group
        android:scaleX="0.8889"
        android:scaleY="0.8889"
        android:translateX="96"
        android:translateY="96">
        <!-- mark paths -->
    </group>
</vector>
```

Converting the icon's SVG: export the foreground mark as a vector (Android Studio > Vector Asset, or an SVG to VectorDrawable converter), then wrap its paths in the `<group>`. Keep colors as `@color/...` references so a brand color change is one edit.

### Below Android 12

`drawable/launch_background.xml` and `drawable-v21/launch_background.xml`:

```xml
<?xml version="1.0" encoding="utf-8"?>
<layer-list xmlns:android="http://schemas.android.com/apk/res/android">
    <item android:drawable="@color/splash_background" />
    <item
        android:drawable="@drawable/splash_icon"
        android:gravity="center" />
</layer-list>
```

`gravity="center"` keeps the 288 dp canvas at its intrinsic size, so the 96 dp logo lands in the exact center.

## iOS

### Background colorset

`ios/Runner/Assets.xcassets/LaunchBackground.colorset/Contents.json`

```json
{
  "colors" : [
    {
      "color" : {
        "color-space" : "srgb",
        "components" : { "alpha" : "1.000", "red" : "0xF5", "green" : "0xF5", "blue" : "0xF5" }
      },
      "idiom" : "universal"
    },
    {
      "appearances" : [ { "appearance" : "luminosity", "value" : "dark" } ],
      "color" : {
        "color-space" : "srgb",
        "components" : { "alpha" : "1.000", "red" : "0x11", "green" : "0x11", "blue" : "0x11" }
      },
      "idiom" : "universal"
    }
  ],
  "info" : { "author" : "xcode", "version" : 1 }
}
```

### Launch image

`ios/Runner/Assets.xcassets/LaunchImage.imageset/`: `LaunchImage.png` 96 px, `LaunchImage@2x.png` 192 px, `LaunchImage@3x.png` 288 px. Rounded corners baked in (radius 0.225 of the size), transparent outside. Generate from the 1024 px icon, for example with ImageMagick:

```bash
for s in 96 192 288; do
  r=$(echo "$s * 0.225" | bc)
  magick icon-1024.png -resize ${s}x${s} \
    \( -size ${s}x${s} xc:none -fill white \
       -draw "roundrectangle 0,0 $((s-1)),$((s-1)) $r,$r" \) \
    -compose DstIn -composite out-$s.png
done
```

### Storyboard

`ios/Runner/Base.lproj/LaunchScreen.storyboard`: one image view, centered on X and Y, `contentMode="center"`, and the named color as the view background.

```xml
<imageView opaque="NO" clipsSubviews="YES" multipleTouchEnabled="YES" contentMode="center"
    image="LaunchImage" translatesAutoresizingMaskIntoConstraints="NO" id="YRO-k0-Ey4"/>
...
<color key="backgroundColor" name="LaunchBackground"/>
<constraints>
    <constraint firstItem="YRO-k0-Ey4" firstAttribute="centerX" secondItem="Ze5-6b-2t3" secondAttribute="centerX" id="1a2-6s-vTC"/>
    <constraint firstItem="YRO-k0-Ey4" firstAttribute="centerY" secondItem="Ze5-6b-2t3" secondAttribute="centerY" id="4X2-HB-R7a"/>
</constraints>
...
<resources>
    <image name="LaunchImage" width="96" height="96"/>
    <namedColor name="LaunchBackground">
        <color red="1" green="1" blue="1" alpha="1" colorSpace="custom" customColorSpace="sRGB"/>
    </namedColor>
</resources>
```

Add `<capability name="Named colors" minToolsVersion="9.0"/>` to `<dependencies>` when the storyboard did not use named colors before. Center on the whole view, not the safe area, because the Flutter splash centers on the full screen too.

## Checking the result

- Full rebuild (`flutter run` after a stop, or a release build). Hot restart keeps the old native screen.
- iOS: delete the app first. The system caches launch screens per install.
- Android 12+: open from the launcher.
- Compare with a screen recording at the hand-off frame, light and dark.
