---
name: flutter-plugin-kotlin-unit-tests
description: Add JVM unit tests (JUnit 4 + Robolectric) to the Android side of a local Flutter plugin, run them from the app's android folder, and test code that uses Android Keystore by splitting out its pure logic.
---

# Kotlin unit tests for a Flutter plugin's Android code

Use when a local Flutter plugin (for example `packages/<plugin>/android`) has Kotlin logic worth testing (list merging, parsing, ordering) and has no test setup yet.

## Setup (verified 2026-11-08: AGP 9.1, Kotlin 2.4, Gradle 9.3.1, JDK 21, compileSdk 36, Robolectric 4.17)

In `packages/<plugin>/android/build.gradle.kts`:

```kotlin
android {
    sourceSets {
        getByName("main") { java.srcDirs("src/main/kotlin") }
        getByName("test") { java.srcDirs("src/test/kotlin") }
    }
}

dependencies {
    testImplementation("junit:junit:4.13.2")
    testImplementation("org.robolectric:robolectric:4.17")
}
```

Tests go in `src/test/kotlin/<package path>/<Name>Test.kt`, annotated with `@RunWith(RobolectricTestRunner::class)`. Robolectric is needed as soon as the code touches `android.net.Uri`, `org.json`, `Base64` or a `Context`: plain JUnit gets stubs that throw or return defaults. A `Context`: `RuntimeEnvironment.getApplication()`.

Robolectric for SDK 35 and up needs JDK 21. Check with `./gradlew --version` (Daemon JVM).

## Running

The plugin is a subproject of the app's Gradle build, not a build of its own:

```sh
cd android
./gradlew :<plugin>:testDebugUnitTest
```

- `-q` hides the passes: read the counts from the XML report. Flutter moves build folders, so it is under the app's root `build/<plugin>/test-results/testDebugUnitTest/TEST-*.xml`, not under `packages/<plugin>/android/build`
- The first run downloads Robolectric's `android-all` jar for the SDK it picks: an offline CI needs it cached

## Code using Android Keystore

Robolectric does not provide the `AndroidKeyStore` provider (`KeyStore.getInstance("AndroidKeyStore")` fails). No maintained fake library was found (checked 2026-11-08); the known workaround is a hand-written fake `java.security.Provider` named `AndroidKeyStore`. Not tried here.

What worked instead: move the logic out of the sealed read/write into an `internal` pure function (for example `fun added(old: JSONArray, entry: JSONObject, kept: Int): List<JSONObject>?`), call it from the method that reads, decrypts, and writes, and test the pure function. Paths that return before touching the key (for example "no file yet, so off") can still be tested through the public method.

## Test tips

- Assert the order of a merge with inputs that are not already sorted (a pinned item lower down, a newer item after an older one), or a broken sort still passes
- For a "same item" check on two fields, add one input that matches only the first field and one that matches only the second
- For a length cut, test exactly at the limit, one over the limit, and a surrogate pair across the limit (`"a".repeat(limit - 1) + "😀"`)
