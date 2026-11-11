# Android release build closes at launch: WorkDatabase and R8

Checked 2026-11-11 with a Flutter app: `google_mobile_ads` pulling `play-services-ads` 25.5.0, AGP 9.1.0, Kotlin 2.4.0, compileSdk 36, on an Android 13 phone.

## Symptom

Release builds only (debug builds are not shrunk). The app closes before Flutter draws anything. `adb logcat -b crash`:

```
java.lang.RuntimeException: Unable to get provider androidx.startup.InitializationProvider:
  ...: java.lang.RuntimeException: Failed to create an instance of androidx.work.impl.WorkDatabase
    at androidx.work.WorkManagerInitializer...
```

## Cause

- `play-services-ads` 25.5.0 (through `play-services-ads-api`) depends on `androidx.work:work-runtime:2.7.0`, which brings `androidx.room:room-runtime:2.2.5`
- Room creates `WorkDatabase_Impl` by reflection. Room 2.2's consumer R8 rules keep the class but not its constructor
- R8 in full mode, the default since AGP 8 and stricter with AGP 9, removes that constructor. WorkManager starts at launch through androidx.startup, so the app dies at once
- The Unity issue tracker reports the same crash after the AGP 9.0 upgrade (issue 23493, "InitializationProvider crash because of stricter R8 after AGP upgrade to 9.0")

## Check

```bash
cd android && ./gradlew -q :app:dependencies --configuration releaseRuntimeClasspath \
  | rg "androidx\.(work|room):(work-runtime|room-runtime):"
./gradlew -q :app:dependencyInsight --configuration releaseRuntimeClasspath \
  --dependency androidx.work:work-runtime
```

`work-runtime:2.7.0` with no `->` to a newer version, and `room-runtime:2.2.5`, means the app is exposed.

## Fix (verified on the device)

Add a newer WorkManager to the app module, so Gradle resolves the ads SDK's 2.7.0 up to it:

```kotlin
// android/app/build.gradle.kts
dependencies {
    implementation("androidx.work:work-runtime:2.11.2")
}
```

Resolved after: `work-runtime 2.7.0 -> 2.11.2`, `room-runtime 2.7.0`. The release build then opened, signed in and reached the home screen with no crash.

Not tried: a keep rule such as `-keep class * extends androidx.room.RoomDatabase { <init>(); }`, or turning R8 full mode off (`android.enableR8.fullMode=false`). Both should work in theory; the dependency bump fixes it at the source.

## Prevent

- After adding or upgrading an ads SDK, or upgrading AGP, install a **release** build on a device and open it before handing the build out. Unit tests and debug runs do not catch this
- Play refuses a second upload with the same `versionCode`: raise the build number for the fixed build
