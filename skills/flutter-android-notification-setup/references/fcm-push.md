# FCM push in a Flutter app (Android and iOS)

Checked 2026-11-30 with firebase_messaging 17.1.0, firebase_core 5.2.0 and flutter_local_notifications 23.0.4. "Verified" means seen in a build, a merged manifest or a test run. The rest was read in the package source and is **not seen on a device yet**.

## Build

- flutter_local_notifications 23.0.4 needs `compileSdk` 37 and core library desugaring (`isCoreLibraryDesugaringEnabled = true` plus `coreLibraryDesugaring("com.android.tools:desugar_jdk_libs:2.1.4")`). Verified by a debug build.
- The merged manifest already has `POST_NOTIFICATIONS` from the plugins: no manual entry needed. Verified in `build/app/intermediates/merged_manifests`.
- iOS: `Runner.entitlements` with `aps-environment` (`development`; Xcode signs it as `production` for TestFlight and the App Store). Check it on the first TestFlight build. Not verified yet.

## Start FCM only when the feature is on

- Auto-init off natively, so an app with push switched off makes no token:
  - Android `AndroidManifest.xml`: `<meta-data android:name="firebase_messaging_auto_init_enabled" android:value="false" />`
  - iOS `Info.plist`: `FirebaseMessagingAutoInitEnabled` = `false`
- Before the first `getToken()`, call `FirebaseMessaging.instance.setAutoInitEnabled(true)`.
- Wrap `getToken()` in a timeout (about 15 s) and treat a timeout or error as "no token". On an iOS simulator without APNs it never returns.

## Background pushes land on the app's channel and icon

```xml
<meta-data android:name="com.google.firebase.messaging.default_notification_icon"
    android:resource="@drawable/<notification_icon>" />
<meta-data android:name="com.google.firebase.messaging.default_notification_channel_id"
    android:value="<channel_id>" />
```

Create `<channel_id>` from Dart with `createNotificationChannel` (importance high). Creating it again with another name only renames it, so it can follow the app language.

## Foreground display

- Android: FCM shows nothing while the app is open. Listen to `FirebaseMessaging.onMessage` and show it with the shared `FlutterLocalNotificationsPlugin` (the one the app already initialises), with a payload that marks it as a push (for example a `push:` prefix plus JSON of the message id and data). Read taps from the plugin's `onDidReceiveNotificationResponse`, and a cold start from `getNotificationAppLaunchDetails()`.
- iOS: `setForegroundNotificationPresentationOptions(alert: true, badge: true, sound: true)`. The system shows it.

## Taps

- Sources: `getInitialMessage()` (cold start), `onMessageOpenedApp` (background), and the local plugin's tap and launch details (Android foreground pushes).
- The same tap can arrive twice on a cold start. Keep a set of opened `messageId`s and drop repeats.
- Keep the service one per process. A "Try again" path that builds the services again would otherwise listen twice and show each push twice.
- Open only routes the app allows (an allow-list), and skip the push when that screen is already on top, so Back does not need two presses.

## Tokens on a shared device

- Register the token for the signed-in user on start, on sign-in and on `onTokenRefresh`. Save the last registered token locally.
- On sign-out, unregister it through a function that anonymous callers may run (the user is already signed out). Use `getToken()`, falling back to the saved token (offline or APNs not ready).
- Write the token to a "pending" key before the call and clear it after. On the next start, retry a pending one.
- Run register and unregister in one serial queue, so a sign-out right after a sign-in is not overtaken.

## Sending with FCM HTTP v1 (server side)

- Delete a stored token only for the error code `UNREGISTERED`, a 403 `SENDER_ID_MISMATCH`, or a 400 `INVALID_ARGUMENT` whose message names the registration token.
- A bare 404 without `UNREGISTERED` usually means a wrong project id in the URL. Treat it as a failure; deleting would wipe every token.
- A bad service account must fail the request (a 5xx), not answer 200 with nothing sent.
- On 401, get a new access token once. On 429, 500 and 503, retry once after `Retry-After` (capped).
- Cache the OAuth access token until shortly before it expires, with one fetch in flight.
- Drop tokens not refreshed for about 60 days before sending.
