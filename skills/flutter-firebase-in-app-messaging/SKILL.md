---
name: flutter-firebase-in-app-messaging
description: Add Firebase In-App Messaging (popups set in Firebase Console campaigns) to a Flutter app without them covering the consent, tracking or notification prompts or onboarding. Covers the native keys that keep it from fetching until the app starts it, suppressing it at start and showing campaigns on a custom trigger once the main screen is on top, a ModalRoute.isCurrentOf gate for any popup, and the store privacy forms. Use when asked to "add in-app messages", "show a popup from Firebase", "announce a feature or sale in the app", or when IAM popups show over a permission prompt.
---

# Firebase In-App Messaging in Flutter

Checked 2026-11-30 with `firebase_in_app_messaging` 0.10.2 and Flutter 3.50.1: the native keys in the SDK sources (the Android aar's classes, `FIRIAMRuntimeManager.m` on iOS), an iOS simulator build with Swift Package Manager, and widget tests for the gate. **A real campaign on a device was not verified.**

Placeholders: `<event>` (a custom trigger such as `home_open`), `<HomeScreen>`.

## Nothing fetched until the app says so

By default the SDK fetches campaigns and can show them on its built-in triggers (`app_launch`, `on_foreground`) as soon as Firebase starts. Switch that off natively, then turn it on from Dart only when the feature is on:

- Android `AndroidManifest.xml`, in `<application>`:
  ```xml
  <meta-data
      android:name="firebase_inapp_messaging_auto_data_collection_enabled"
      android:value="false"/>
  ```
- iOS `Info.plist`: `FirebaseInAppMessagingAutomaticDataCollectionEnabled` false.
- At start: `setMessagesSuppressed(true)` first, then `setAutomaticDataCollectionEnabled(on)`. The setter persists on the device and wins over the native key from then on, so call it on every start with the current choice (a feature switched off remotely must send false).
- It sends a device id (the Firebase installation id) and impressions, so pass false while the user opts out of usage data too. If the app keeps that choice in local storage, read it before this call.
- `setMessagesSuppressed` is not saved and runs only once Dart is up, while the native SDK starts before. Once collection was saved as on, a campaign on `app_launch` or `on_foreground` can show before the app suppresses it (from the order of the calls, not seen on a device). Put every campaign on the custom trigger.
- Wrap each plugin call in try/catch and only log: popups are best effort.

## Show them where they cannot cover anything

- Keep messages suppressed until the main screen is on top, then `setMessagesSuppressed(false)` and `triggerEvent('<event>')`. Create the campaigns in Firebase Console on that custom trigger, not on `app_launch`.
- Start from the second app start (count starts in local storage, stop counting at 2). The first start belongs to onboarding and the consent, tracking and notification prompts.
- Run it after those prompts in the same post-frame sequence, and only once per start.
- Wait about 1 second with `<HomeScreen>` on top, so a popup does not land during a route transition or right before the user taps away.

### The "on top" gate (any popup)

```dart
@override
void didChangeDependencies() {
  super.didChangeDependencies();
  // Rebuilt when a route is pushed over this one or popped back to it.
  _onTop = ModalRoute.isCurrentOf(context) ?? false;
  _showWhenOnTop(); // starts or cancels the 1 s timer
}
```

- `ModalRoute.isCurrentOf` makes the widget depend on its route, so `didChangeDependencies` runs again when a screen or dialog opens above it or closes. Cancel the timer when it turns false and in `dispose`. Covered by widget tests (a pushed page and a dialog both hold the popup back).

## Store forms

Firebase's data disclosure lists device identifiers for In-App Messaging: declare them in Play Data safety and the App Store privacy labels (from Firebase's docs, not re-read for this version).

## Not verified yet

- A campaign showing on a device, and how soon after `triggerEvent` it appears on a cold start (the fetch may not be done yet).
- Whether an `on_foreground` campaign shows after the app unsuppresses on a later return to the app.
