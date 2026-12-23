---
name: flutter-android-second-engine
description: Find and fix a hidden second Flutter engine on Android that runs main() twice in one process, corrupts Hive boxes and loses saved settings. Usual cause is the audio_service plugin with a MainActivity that does not extend its activity class. Use when a saved language, theme or setting is lost after reopening the Android app, when logcat shows "Recovering corrupted box", when start-up code or API calls run twice, or when adding audio_service.
---

# A hidden second engine corrupts local data

Checked 2026-12-23 on a Pixel 7a, release build, Flutter 3.50.1, `audio_service` 0.18.19, `hive_ce` 2.19.3.

## Symptoms

- A setting is applied at once but is gone after the app is killed and reopened. It does not happen every time.
- `Recovering corrupted box.` in logcat on some starts, more than one per start.
- Web is fine: only one engine there.

## Cause

`AudioServicePlugin.onAttachedToActivity` always calls `getFlutterEngine()`. If the activity does not use the plugin's shared engine, this creates another engine and runs the default entrypoint, so `main()` runs twice. It happens even when the app never calls `AudioService.init`.

Both isolates open the same Hive files. Hive's file lock does not stop it (same process), and each one keeps its own write position, so frames overwrite each other. On the next open, Hive truncates the file at the first bad frame: everything written after it is lost, including valid frames.

## Confirm it

With the app running (`<id>` = application id):

```sh
pid=$(adb shell pidof <id>)
# One engine prints 1, a hidden second one prints 2 (Impeller builds).
adb logcat -d --pid=$pid | grep -c 'Impeller rendering backend'
# Needs a debuggable build. One engine: each .hive file is open 2 times. Two engines: 4.
adb shell "run-as <id> ls -l /proc/$pid/fd" | grep '\.hive' | awk '{print $NF}' | sort | uniq -c
```

For a release build, set `android:debuggable="true"` in a throwaway copy of the project only, never in a build that ships.

## Fix

**Audio not used: remove the plugin.** Take it (or the local package that brings it in) out of `pubspec.yaml`. Commenting out the Dart calls is not enough: the plugin is still registered. This leaves `MainActivity`, payments, push and links untouched. Checked 2026-12-23: one engine at launch, no plugin code in the APK.

**Audio used:** use the plugin's activity, as its README asks, and destroy the shared engine when the app is closed:

```kotlin
import com.ryanheise.audioservice.AudioServiceFragmentActivity // or AudioServiceActivity
import com.ryanheise.audioservice.AudioServicePlugin

class MainActivity : AudioServiceFragmentActivity() {
    override fun onDestroy() {
        super.onDestroy()
        if (isFinishing) AudioServicePlugin.disposeFlutterEngine()
    }
}
```

- Use the Fragment class if the activity was a `FlutterFragmentActivity` (needed by `local_auth` and some payment SDKs). With the non-Fragment `AudioServiceActivity`, `flutter_stripe` 14.0.0 reports an initialization error.
- Why `onDestroy`: the plugin's classes keep the engine after the activity is destroyed. After back and reopen the app came back with white status bar icons on a white screen, because the style was not sent to the new activity. With the override the next launch starts fresh.
- `isFinishing` leaves a gap: when the system destroys the activity but keeps the process, the engine survives. From source: `firebase_messaging` 17.1.0+ then loses the push tap, and plugins that drop their channel handler in `onDetachedFromActivity` (a Midtrans plugin does) stop answering. Disposing without the check closes the gap. Not run yet.
- Leave the override out if audio must keep playing after the app is closed, and set the status bar style again on resume.

Result in the check: one engine, the language survived every kill (also about 2 seconds after choosing it), no corrupted box. Before, it was lost every time it was tried. Back and reopen, removal from recents, and app links (open, background, closed) worked.

## Not verified yet

- Tapping a real push notification, returning from a payment SDK, and audio playback with this activity.
- `hive_ce` 2.20.1 and later throw instead of wiping a box when the first frame cannot be read. That does not fix two writers.

## Related

`flutter-windows-second-engine` covers a second engine made on purpose on Windows.
