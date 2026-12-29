---
name: android-play-implied-hardware-features
description: Fix the Google Play Console pre-review blocker "Required hardware feature declarations are restricting your app's availability" (android.hardware.screen.portrait, screen.landscape, wifi, ...). Covers why an unchanged app suddenly gets it (implied features from orientation locks and permissions, often from SDK activities), the "Proceed anyway" bypass, the manifest fix, and how to verify with aapt2. Use when Play Console greys out "Send for review" with a hardware feature issue, or before a Play release of an app with orientation-locked activities.
---

# Play Console implied hardware features

Checked 2026-11-26 with Android build-tools 37.0.0 (aapt2), targetSdk 36. Play Console started flagging this around 2026-11-19 (first public reports); no official Google doc found yet.

## Activation triggers

- Play Console: "1 issue found ... Required hardware feature declarations are restricting your app's availability", listing `android.hardware.screen.portrait` (or `screen.landscape`, `wifi`) "affects Phone, Tablet, Desktop, and Android XR users".
- "Send/Submit for review" is greyed out on Publishing overview, while the code did not change.

## Why it happens

- If any activity in the **merged** manifest sets `android:screenOrientation="portrait"` (or `sensorPortrait`, `userPortrait`), aapt2 adds `android.hardware.screen.portrait` as a **required** feature. Landscape locks do the same for `screen.landscape`.
- Permissions imply features too: `ACCESS_FINE/COARSE_LOCATION` → `location`, `RECORD_AUDIO` → `microphone`, `CAMERA` → `camera`, `ACCESS_WIFI_STATE` → `wifi` (reported).
- The lock usually comes from a library activity (image cropper, payment, scanner, ad SDKs), not the app's own code. Devices without that feature never could install the app. The new part is that Play Console now blocks the review.

## Check

```sh
SDK=<android sdk>
BT=$(ls -d $SDK/build-tools/* | sort -V | tail -1)
$BT/aapt2 dump badging app-release.apk | grep -E 'feature'
```

`uses-feature: name='android.hardware.screen.portrait'` with `uses-implied-feature ... 'one or more activities have specified a portrait orientation'` is the cause. To find the activities: search the merged manifest (`build/app/intermediates/merged_manifest/release/.../AndroidManifest.xml` in Gradle builds) for `screenOrientation`.

## Fix

1. **Now, without a rebuild (reported, not verified by us):** in the issue dialog click "Proceed anyway", pick a reason in "Ignore this issue", click "Ignore issue", then submit. Reach stays as before; Play may remind on later updates.
2. **Next build:** declare the feature optional in the app manifest, above `<application>`. The activities stay locked on phones:
   ```xml
   <uses-feature
       android:name="android.hardware.screen.portrait"
       android:required="false" />
   ```
   Add the same for each feature Play lists. If a library declares the feature with `required="true"` explicitly, also add `tools:replace="android:required"` (with the `tools` namespace). Not needed when the feature is only implied.
3. On targetSdk 36, Android 16 ignores orientation locks on large screens (smallest width 600dp+), so marking portrait optional does not change tablet behavior.
4. **A new portrait lock of your own:** in Flutter, lock at run time instead of in the manifest, and only on phones: before `runApp`, call `SystemChrome.setPreferredOrientations([DeviceOrientation.portraitUp])` when the shortest side of `platformDispatcher.implicitView?.display` is under 600 dp. The size can still be empty then, so check again from a `WidgetsBindingObserver` in `didChangeMetrics`: a one-time check that skips an empty size left a store build turning sideways on an Android 13 phone (seen 2026-12-29). The manifest gets no `screenOrientation`, so nothing is implied. On iOS, list only portrait under `UISupportedInterfaceOrientations` (iPhone) and keep every orientation under `~ipad`. Used 2026-12-10, Flutter 3.50.1.

## Verified

- aapt2 37.0.0, minimal APK with one portrait activity: before → `uses-feature` + `uses-implied-feature`; after adding the declaration → `uses-feature-not-required: name='android.hardware.screen.portrait'`, no implied entry.

## Not verified yet

- That Play Console clears the issue after uploading a build with the fix (expected, per public reports).
- Fix 4 on a device: that the lock holds on phones and tablets still turn, and that aapt2 lists no implied `screen.portrait`.
- The exact list of features Play checks. Reports so far: screen.portrait, screen.landscape, wifi.
