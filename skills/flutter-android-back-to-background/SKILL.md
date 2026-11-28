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
- With a tab shell (go_router `StatefulShellRoute`), back on a non-first tab still reaches this override unless the app first switches to the first tab on back. Decide which one the app wants (see below).

## Back on another tab goes to the first tab

Most tab apps (Play Store, YouTube) switch to the first tab on back and only leave from there. Checked 2026-11-28 with Flutter 3.50.1 and go_router 18 (`StatefulShellRoute.indexedStack`), on a Samsung phone and in widget tests. Wrap the shell's scaffold in a `PopScope`:

```dart
// In the widget that gets the StatefulNavigationShell.
return PopScope(
  canPop: shell.currentIndex == 0,
  onPopInvokedWithResult: (didPop, _) {
    if (!didPop) shell.goBranch(0);
  },
  child: Scaffold(body: shell, bottomNavigationBar: /* tabs */),
);
```

- Routes pushed above the shell (details, dialogs, sheets) still pop first: the `PopScope` only gets back when the shell route is on top.
- On the first tab `canPop` is true, so back leaves the app (or reaches `popSystemNavigator` above).
- Predictive back: with `canPop: false` the system preview is skipped on the other tabs. Expected for `PopScope`.
- Widget test: tap another tab, `await tester.binding.handlePopRoute()` returns `true` and the index is 0; on the first tab it returns `false` (left to the system). Also test that a pushed screen pops before the tab changes.
- Android 12+ already keeps root launcher activities alive on back (`Activity.onBackPressed` moves the task back instead of finishing), but Flutter's `SystemNavigator.pop` calls `finish()` directly, so the override is still needed.

## Test

- Not testable in a widget test (the override is native). On a device: open the app, press back on the root screen, reopen from recents and from the launcher: no splash, the same screen.
- Android may still kill the process in the background under memory pressure; then the app starts fresh, as with Home.
