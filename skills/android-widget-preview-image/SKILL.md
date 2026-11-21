---
name: android-widget-preview-image
description: Give Android home screen widgets a preview in launchers that ignore android:previewLayout (Xiaomi's shows only the app icon), by adding android:previewImage PNGs rendered from the widget's own layouts with a Robolectric test (native graphics), light and night. Use when a widget shows its preview on Samsung or Pixel but only an app icon in the Xiaomi or another launcher's widget list, or when widget preview images must be made again after a layout change.
---

# Widget preview images for launchers without previewLayout

Checked 2026-11-22: Xiaomi HyperOS 1.0 (Android 13), launcher `com.miui.home` 4.39; Robolectric 4.17, AGP 9, Gradle 9.5, JDK 21, compileSdk 36.

## The problem (verified)

- `android:previewLayout` (Android 12+) in `res/xml/<widget>_info.xml` draws the preview from a layout. Samsung's launcher shows it.
- The Xiaomi launcher ignores it and shows the app icon in the widget list, so the user has to add the widget to see it.
- `android:previewImage` is the older attribute every launcher reads. Name both: launchers that support `previewLayout` prefer it.

```xml
<appwidget-provider ...
    android:previewLayout="@layout/<widget>"
    android:previewImage="@drawable/<widget>_preview" />
```

Not verified yet: that the Xiaomi launcher shows the image once it is there (the APK with the images was not installed on the device yet). Recheck and update this line.

## Render the images from the layouts (verified)

Drawing them by hand drifts from the layout. A Robolectric test with native graphics inflates the real layout and draws it to a PNG on the JVM (Roboto text renders):

```kotlin
@RunWith(RobolectricTestRunner::class)
@GraphicsMode(GraphicsMode.Mode.NATIVE)
// A plain Application: the app's own may start Firebase or other SDKs.
@Config(sdk = [33], application = Application::class, qualifiers = "en-xxhdpi")
class WidgetPreviewImages {
    private class Preview(val layout: Int, val name: String, val widthDp: Int, val heightDp: Int)
    private val previews = listOf(
        Preview(R.layout.<widget>, "<widget>_preview", 150, 150),
    )

    @Test
    fun render() {
        val out = System.getenv("WIDGET_PREVIEW_OUT")
        assumeTrue("WIDGET_PREVIEW_OUT is not set", !out.isNullOrEmpty())
        renderAll(File(out!!, "drawable-nodpi"))
        RuntimeEnvironment.setQualifiers("+night")
        renderAll(File(out, "drawable-night-nodpi"))
    }

    private fun renderAll(dir: File) {
        dir.mkdirs()
        val context = RuntimeEnvironment.getApplication()
        val density = context.resources.displayMetrics.density
        for (p in previews) {
            val view = LayoutInflater.from(context).inflate(p.layout, null, false)
            val w = (p.widthDp * density).roundToInt()
            val h = (p.heightDp * density).roundToInt()
            view.measure(
                View.MeasureSpec.makeMeasureSpec(w, View.MeasureSpec.EXACTLY),
                View.MeasureSpec.makeMeasureSpec(h, View.MeasureSpec.EXACTLY),
            )
            view.layout(0, 0, w, h)
            val bitmap = Bitmap.createBitmap(w, h, Bitmap.Config.ARGB_8888)
            view.draw(Canvas(bitmap))
            File(dir, "${p.name}.png").outputStream().use {
                bitmap.compress(Bitmap.CompressFormat.PNG, 100, it)
            }
        }
    }
}
```

Setup in `android/app/build.gradle.kts`:

```kotlin
android {
    testOptions { unitTests.isIncludeAndroidResources = true }
}
dependencies {
    testImplementation("junit:junit:4.13.2")
    testImplementation("org.robolectric:robolectric:4.17")
}
```

Run it into the app's `res`:

```sh
cd android
WIDGET_PREVIEW_OUT="$PWD/app/src/main/res" ./gradlew :app:testDebugUnitTest \
  --tests '<package>.WidgetPreviewImages' --rerun
```

Notes:

- The environment variable is not a task input, so Gradle calls the test up to date: pass `--rerun` (only this task), not `--rerun-tasks` (rebuilds everything, slow).
- Without the variable, the test is skipped, so it costs nothing in a normal test run.
- `drawable-nodpi` and `drawable-night-nodpi`, rendered at xxhdpi (3 px per dp): the launcher scales them, `nodpi` stops the system scaling them again.
- Sizes: about the widget's default cells on a phone (1x1 ~72 dp, 2x2 ~150 dp, 4x2 ~320 x 150 dp).
- Output is deterministic (same bytes on a rerun) and rounded corners from a shape background stay transparent.
- One locale (the `qualifiers` above): per-language images are possible with `drawable-<lang>-nodpi`, at the cost of many files.
- Order for a new widget: render first, then name the image in its XML. The test builds the app's resources, and `aapt` fails to link a `previewImage` that does not exist yet.
- Keep the render command in a script and a README next to the test, so the images are made again after a layout, color or string change.
