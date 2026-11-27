---
name: flutter-android-back-to-background
description: Make the Android back button or back gesture at a Flutter app's root screen send the app to the background (like Home) instead of finishing the activity, so reopening it does not run the splash and the whole start-up again. Uses FlutterActivity.popSystemNavigator with moveTaskToBack. Use when a user reports "back on the home screen closes the app", "reopening the app shows the splash again", "the app restarts after pressing back", or asks how to keep a Flutter app alive on back at the root.
---

# Back at the root sends the app to the background

Checked 2026-11-27 with Flutter 3.38 embedding v2 and go_router 18 (code path read in the embedding; the behavior was tried on an Android phone with 3-button and gesture navigation). Predictive back animations (`android:enableOnBackInvokedCallback="true"`) were not tested.

## Why the app restarts

When the last route pops, Flutter calls `SystemNavigator.pop()`. The embedding's `PlatformPlugin` first asks its delegate (`FlutterActivity.popSystemNavigator()`, which returns `false` by default), then finishes the activity. Reopening the app from the launcher then creates a new activity and a new Flutter engine: splash, `main()`, sign-in check and first load run again.

## Fix

`android/app/src/main/kotlin/<package path>/MainActivity.kt`:

```kotlin
class MainActivity : FlutterActivity() {
    // Back at the root route moves the task to the background instead of
    // finishing the activity, so reopening it resumes where it was.
    override fun popSystemNavigator(): Boolean {
        moveTaskToBack(true)
        return true
    }
}
```

- `true` tells the embedding the pop was handled, so it does not finish the activity.
- Pushed routes, dialogs, sheets and `PopScope` still handle back first: this runs only when nothing in Flutter can pop.
- With a tab shell (go_router `StatefulShellRoute`), back on a non-first tab still reaches this override unless the app first switches to the first tab on back. Decide which one the app wants.
- Android 12+ already keeps root launcher activities alive on back (`Activity.onBackPressed` moves the task back instead of finishing), but Flutter's `SystemNavigator.pop` calls `finish()` directly, so the override is still needed.

## Test

- Not testable in a widget test (the override is native). On a device: open the app, press back on the root screen, reopen from recents and from the launcher: no splash, the same screen.
- Android may still kill the process in the background under memory pressure; then the app starts fresh, as with Home.
