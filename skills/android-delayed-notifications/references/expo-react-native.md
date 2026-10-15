# Expo / React Native: expo-notifications

Verified against `expo-notifications` 57.0.22. Re-check `node_modules/expo-notifications/android/src/main/java/expo/modules/notifications/service/delegates/ExpoSchedulingDelegate.kt` (`setupAlarm`) before relying on the notes below.

## What the library does

- `setupAlarm` uses `setExactAndAllowWhileIdle` when the API level is below 31 or `canScheduleExactAlarms()` is true, otherwise `setAndAllowWhileIdle`. It **falls back silently** to inexact, so nothing crashes, but nothing tells you the reminder will be late either.
- The JS API has **no** function to check or request exact alarm access. You need a small native module, or an intent without detection.
- Repeating triggers re-run `setupAlarm` on every fire (`triggerNotification` calls `NotificationsService.schedule`), so they pick exact mode on the next fire after the user grants access.

## Recipe

### 1. Permission

`app.json`:

```json
"android": {
  "permissions": ["POST_NOTIFICATIONS", "SCHEDULE_EXACT_ALARM"]
}
```

Do not add `USE_EXACT_ALARM` unless the app is an alarm clock or calendar.

### 2. Local Expo module (Android only)

Default location is `modules/exact-alarm/`. If the build platform forbids new top-level folders (for example a hosted builder whose MCP only writes inside known roots), put it under an allowed folder and point autolinking at it in `package.json`:

```json
"expo": {
  "autolinking": {
    "nativeModulesDir": "./src/native"
  }
}
```

Check it links: `npx expo-modules-autolinking resolve --platform android --json` should list `exact-alarm`.

`exact-alarm/expo-module.config.json`:

```json
{
  "platforms": ["android"],
  "android": {
    "modules": ["expo.modules.exactalarm.ExactAlarmModule"]
  }
}
```

`exact-alarm/android/build.gradle`:

```gradle
plugins {
  id 'com.android.library'
  id 'expo-module-gradle-plugin'
}

group = 'com.example.exactalarm'
version = '1.0.0'

android {
  namespace "expo.modules.exactalarm"
  defaultConfig {
    versionCode 1
    versionName '1.0.0'
  }
}
```

`exact-alarm/android/src/main/AndroidManifest.xml`:

```xml
<manifest xmlns:android="http://schemas.android.com/apk/res/android">
</manifest>
```

`exact-alarm/android/src/main/java/expo/modules/exactalarm/ExactAlarmModule.kt`:

```kotlin
package expo.modules.exactalarm

import android.app.AlarmManager
import android.content.ActivityNotFoundException
import android.content.Context
import android.content.Intent
import android.net.Uri
import android.os.Build
import android.provider.Settings
import expo.modules.kotlin.exception.Exceptions
import expo.modules.kotlin.modules.Module
import expo.modules.kotlin.modules.ModuleDefinition

/**
 * Exact-alarm access (Android 12+). Without it the OS delays scheduled
 * notifications by minutes to hours while the device idles.
 */
class ExactAlarmModule : Module() {
  private val context: Context
    get() = appContext.reactContext ?: throw Exceptions.ReactContextLost()

  override fun definition() = ModuleDefinition {
    Name("ExactAlarm")

    Function("canScheduleExactAlarms") {
      if (Build.VERSION.SDK_INT < Build.VERSION_CODES.S) {
        true
      } else {
        (context.getSystemService(Context.ALARM_SERVICE) as AlarmManager).canScheduleExactAlarms()
      }
    }

    // Opens this app's "Alarms & reminders" page, or the app details page when the system has none.
    Function("openSettings") {
      val uri = Uri.parse("package:${context.packageName}")
      val action =
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.S) Settings.ACTION_REQUEST_SCHEDULE_EXACT_ALARM
        else Settings.ACTION_APPLICATION_DETAILS_SETTINGS
      try {
        context.startActivity(Intent(action, uri).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK))
      } catch (_: ActivityNotFoundException) {
        context.startActivity(
          Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS, uri).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
        )
      }
    }
  }
}
```

### 3. JS wrapper (`notifier.native.ts`)

Use `requireOptionalNativeModule` so iOS, web, and builds made before the module existed keep working:

```ts
import { Platform } from "react-native";
import { requireOptionalNativeModule } from "expo";

const ExactAlarm = requireOptionalNativeModule<{
  canScheduleExactAlarms(): boolean;
  openSettings(): void;
}>("ExactAlarm");

/** False only when Android holds back exact alarms. Anything unknown reads as allowed. */
export function exactAlarmAllowed(): boolean {
  if (Platform.OS !== "android" || !ExactAlarm) return true;
  try {
    return ExactAlarm.canScheduleExactAlarms();
  } catch {
    return true;
  }
}

/** Opens the "Alarms & reminders" page for this app; false when it cannot open. */
export function openExactAlarmSettings(): boolean {
  if (!ExactAlarm) return false;
  try {
    ExactAlarm.openSettings();
    return true;
  } catch {
    return false;
  }
}
```

Web stub (`notifier.web.ts`): `exactAlarmAllowed` returns `true`, `openExactAlarmSettings` returns `false`.

Caveat: "missing module reads as allowed" hides the notice in builds without the module. That is intended (no false alarm on iOS), but it means the fix only shows up after a native rebuild.

### 4. UI

Re-read `exactAlarmAllowed()` whenever the app returns to the foreground (`AppState` "active"), keep it in the alarms store, and on Android show a notice with an "Allow exact timing" button calling `openExactAlarmSettings()` while it is false and a reminder is enabled. Granting access and coming back hides the notice.

Add the two strings (notice text, button label) to every locale file.

## Without a native module

If the hosting build cannot compile a local module, skip detection and offer a settings button. `expo-intent-launcher` can pass the package URI (`IntentLauncherParams.data`, checked in 57.0.1 typings):

```ts
import * as IntentLauncher from "expo-intent-launcher";
import * as Application from "expo-application";

await IntentLauncher.startActivityAsync(
  "android.settings.REQUEST_SCHEDULE_EXACT_ALARM",
  { data: `package:${Application.applicationId}` },
);
```

`Linking.sendIntent` cannot set the data URI, so it opens the global "Alarms & reminders" list instead of the app's page.

## Verification

- `tsc`, `eslint`, `jest` only check the JS. Run `npx expo prebuild` plus a Gradle build (or an EAS / hosted Android build) to compile the Kotlin module.
- Hosted check runners that only bundle JS do not prove native linkage. Look for `exact-alarm` in the Gradle log.
