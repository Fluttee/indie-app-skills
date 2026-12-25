---
name: flutter-android-release-signing
description: Sign a Flutter app's Android release with an upload key from android/key.properties in build.gradle.kts, keep `flutter run --release` working without the key, and make sure a Play bundle is never signed with the debug key. Covers a missing or incomplete key.properties, checking an .aab's signer with keytool (and why an APK does not show it), ~ in storeFile, and a release script that refuses a debug-signed bundle. Use when setting up Play releases, writing a release script, or when Play Console says "You uploaded an APK or Android App Bundle that was signed in debug mode".
---

# Flutter Android release signing

Checked 2026-11-30 with Flutter 3.50.1 and the Kotlin DSL (`build.gradle.kts`) on macOS: a bundle signed with a test upload key, a bundle that fell back to the debug key, and a key file missing one entry.

## Activation triggers

- First Play release of an app, or a release script for it.
- Play Console rejects a bundle "signed in debug mode".
- A release build fails with a vague `file(null)` or keystore error.

## Setup

1. Upload key (Play App Signing holds the app key, so a lost upload key can be reset in Play Console):
   ```sh
   keytool -genkey -v -keystore ~/keys/<app>-upload.jks -keyalg RSA \
     -keysize 2048 -validity 10000 -alias upload
   ```
2. `android/key.properties`, git-ignored (with `*.jks` and `*.keystore`):
   ```properties
   storePassword=<password>
   keyPassword=<password>
   keyAlias=upload
   storeFile=/Users/<you>/keys/<app>-upload.jks
   ```
   `storeFile` is relative to `android/app` or absolute. Gradle does not expand `~`.
3. `android/app/build.gradle.kts`:
   ```kotlin
   import java.util.Properties

   val keyFile = rootProject.file("key.properties")
   val keyProperties = Properties().apply {
       if (keyFile.isFile) keyFile.inputStream().use { load(it) }
   }
   fun signingKey(name: String): String =
       keyProperties.getProperty(name)?.takeIf { it.isNotBlank() }
           ?: error("android/key.properties has no $name.")

   android {
       signingConfigs {
           if (keyFile.isFile) {
               create("release") {
                   keyAlias = signingKey("keyAlias")
                   keyPassword = signingKey("keyPassword")
                   storeFile = file(signingKey("storeFile"))
                   storePassword = signingKey("storePassword")
               }
           }
       }
       buildTypes {
           release {
               signingConfig = signingConfigs.findByName("release")
                   ?: signingConfigs.getByName("debug")
           }
       }
   }
   ```
   - Fall back to the debug key only when the file is **absent**, so `flutter run --release` works on any machine.
   - When the file exists but lacks an entry, fail with its name. Checking `keyProperties.isEmpty` instead lets an empty file fall back to the debug key without a word.

## Catch a debug-signed bundle

The fallback means a hand-run `flutter build appbundle` without the key builds fine and Play refuses it at upload. In the release script, check the signer after the build:

```sh
aab=build/app/outputs/bundle/release/app-release.aab
! keytool -printcert -jarfile "$aab" 2>/dev/null | grep -q "CN=Android Debug" ||
  { echo "$aab is signed with the debug key" >&2; exit 1; }
```

- An `.aab` is jar-signed, so `keytool -printcert -jarfile` shows `Owner: ...` (`C=US, O=Android, CN=Android Debug` for the debug key).
- For a Flutter debug **APK**, `keytool -printcert -jarfile` printed nothing: it has no v1 jar signature, only the newer APK schemes. A release APK was not checked. Use `apksigner verify --print-certs` (build-tools) for an APK.

## Release script

- Build only from a clean commit, and print the version and commit.
- Run `flutter pub get` before `dart analyze`: the analyzer reads the package config the last `pub get` left.
- Check `android/key.properties` exists before the long build.
- Building from a new git worktree: ignored files are not there. When `build.gradle.kts` applies the Google services plugin only if `google-services.json` exists, a release without it builds with no error and without that config. The same goes for a git-ignored `key.properties` (debug key). Copy the ignored files the build needs first, and list them with `git status --ignored` in the main checkout (seen 2026-12-26: the missing `google-services.json` was found before the build, so the app's behavior without it was not tested).
- Upload the `.aab` in Play Console, or with a Play API service account (not covered here).

## Checklist

- [ ] `key.properties`, `*.jks`, `*.keystore` git-ignored
- [ ] Incomplete `key.properties` fails with the missing entry
- [ ] Release script refuses a bundle signed by `CN=Android Debug`
- [ ] The upload key's SHA-1 added wherever the app's Android signing is registered (Google sign-in client, Firebase), next to Play App Signing's
