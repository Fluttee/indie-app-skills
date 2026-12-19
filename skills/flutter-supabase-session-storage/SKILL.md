---
name: flutter-supabase-session-storage
description: Where supabase_flutter keeps the signed-in session on each platform, and how to stop a restored backup or a reinstall from starting signed in with an old session. Covers a Keychain LocalStorage on iOS and macOS (this-device items, dropped on a fresh install), Android Auto Backup rules that leave out the legacy shared_preferences file while settings in DataStore are still restored, and the web. Use when adding Supabase Auth to a Flutter app, when a new phone or a reinstall opens already signed in, or before choosing backup rules on Android. Also how to tell a session ended by another device (refused refresh) from a sign-out made here.
---

# Supabase session storage in Flutter

Checked 2026-11-30 with supabase_flutter 2.18.3, shared_preferences 2.5.6 (shared_preferences_android 2.5.5), flutter_secure_storage 11.2.0, Flutter 3.50. Unit tests and builds only: **not verified** on a real restore or device transfer yet.

## Where the SDK keeps it by default

| Platform | Default | Carried to a new device |
|---|---|---|
| iOS, macOS | `SharedPreferencesLocalStorage`, so `NSUserDefaults` | Yes: iCloud and computer backups restore it |
| Android | `SharedPreferencesLocalStorage`: the **legacy** API, file `shared_prefs/FlutterSharedPreferences.xml`. The PKCE code verifier (`SharedPreferencesGotrueAsyncStorage`) is in the same file | Yes: Auto Backup and device transfer, unless excluded |
| Web | `localStorage` | No |

The key is `sb-<project ref>-auth-token`. Read the installed package's `lib/src/local_storage.dart` before relying on this: the defaults can change.

## iOS and macOS: a Keychain LocalStorage

Pass `authOptions: FlutterAuthClientOptions(localStorage: ...)` with a class extending `LocalStorage` over flutter_secure_storage:

- `IOSOptions(accessibility: KeychainAccessibility.first_unlock_this_device)`: a `this_device` item is never restored onto another device, and `first_unlock` lets a background refresh read it.
- Keychain items outlive an uninstall. Keep a flag in SharedPreferences (`<key>-keychain`): on `initialize`, when it is missing (a fresh install), delete the Keychain session, then set the flag. A reinstall then starts signed out.
- On `initialize`, move a session an older build kept in SharedPreferences under the same key into the Keychain (a newer Keychain one wins) and remove it there.
- Log, do not throw, from `initialize` and the reads: a Keychain error should start the app signed out, not on an error screen.
- Return null (the SDK default) on other platforms, so one factory serves all.

## Android: leave the session out of Auto Backup

App settings written with `SharedPreferencesAsync` go to **DataStore** (`files/datastore/FlutterSharedPreferences.preferences_pb`; DataStore is that API's default backend on Android). Only the legacy API writes `FlutterSharedPreferences.xml`. So when the app's own code uses only the async API, excluding that one file drops the session and keeps the settings.

`res/xml/data_extraction_rules.xml` (Android 12+):

```xml
<data-extraction-rules>
    <cloud-backup>
        <exclude domain="sharedpref" path="FlutterSharedPreferences.xml"/>
    </cloud-backup>
    <device-transfer>
        <exclude domain="sharedpref" path="FlutterSharedPreferences.xml"/>
    </device-transfer>
</data-extraction-rules>
```

`res/xml/backup_rules.xml` (Android 11 and below): `<full-backup-content>` with the same `<exclude>`. In the manifest's `<application>`: `android:dataExtractionRules="@xml/data_extraction_rules"`, `android:fullBackupContent="@xml/backup_rules"`, and `tools:targetApi="31"` (with `xmlns:tools`). With only `<exclude>` rules, everything else is still backed up.

- Check the merged manifest (`build/app/intermediates/merged_manifest/<variant>/.../AndroidManifest.xml`) still has both attributes: a library can override them.
- Before excluding, search the app's code for the legacy API (`SharedPreferences.getInstance`): anything it keeps there is no longer restored.
- Other plugins keep their own prefs files (consent, scheduled notifications) and are still backed up.
- A test that reads the rule files and the manifest keeps a later edit from dropping the exclusion.

## Web

`localStorage` stays in that browser. Nothing to do for backups.

## Telling a sign-out made elsewhere from one made here

Read in the source of `supabase_flutter` 2.18.3 and `gotrue` 2.27.3 on 2026-12-08. Seen on a macOS debug build on 2026-12-08: the login-screen line shows for Sign Out Other Devices with the app open and at launch, and not for a sign-out made here.

- At `Supabase.initialize` the stored session is set at once (`setInitialSession`), even when expired; the refresh runs later (`recoverSession`). So the first frame sees a session, and a session revoked while the app was closed ends after that.
- A refresh the server refuses for good (not `AuthRetryableFetchException`) makes the SDK drop the session and emit `signedOut` by itself (`_callRefreshToken`). A password change elsewhere, a sign-out with scope `others`, or a deleted session all end up there. No need to tell the user to sign out: say it reconnects.
- `onAuthStateChange` gives the same `signedOut` for a sign-out the app made. To tell them apart, mark it explicitly: a small object that notes "a session was seen" on each build with a session, "signing out here" at the start of the app's own sign-out and account delete (cleared when they fail or are cancelled), and on the first build with no session says "ended elsewhere" when a session was seen and no sign-out here was marked. Keep the answer until the next session.
- Do not infer it from the auth view model's state or from whether it exists: a root listener (a store or plan provider) often builds it at launch, and a launch with no session would then look like a revoked one.
- Worth doing when a sign-out costs the user something (local data cleared, a second secret such as an encryption PIN needed again): the login screen then says why, and what comes next.
- **Do not clear local-only data on a sign-out the server made** (seen 2026-12-19 on a macOS app, Supabase Auth): a refresh refused with `refresh_token_already_used` ("Possible abuse attempt") ends the whole session, the SDK emits `signedOut`, and an app that runs its full sign-out cleanup then deletes data the server never had (pins, folders, local files). Clear such data only on a sign-out the user tapped, an account delete, or when a different user id signs in; on a server-made sign-out drop only the secrets
- **Two copies of a desktop app can trip refresh token reuse** (same date): a second copy of the same bundle id in another folder (a build output Spotlight found) sent a refresh token older than the one the first copy had saved an hour before, and the server ended the session. Why it read an older token is not verified. Keep one copy per machine: delete exported app bundles after a release, or let a second launch hand over to the running one
- macOS ends a running app on its own when the disk is nearly full: `CacheDeleteAppContainerCaches` terminates it to purge its container's caches (launchd exit reason `0xbaddd15c`, seen 2026-12-19 at 97% full). Do not keep anything the app cannot rebuild under `Library/Caches`

Added 2026-12-08 from a second app (supabase_flutter 2.x, go_router, Riverpod 3). Covered by unit and widget tests with a mocked `GoTrueClient`; **not verified** on a device yet.

- Clear the "signing out here" mark on the next sign-in (a no-user to user change), not when `signOut()` returns: the `signedOut` event can arrive after it returns, and would then read as "ended elsewhere". Clear it right away when `signOut()` rethrows because the session is still there.
- Expose it as one stream (`watchSessionLost()`) built on the repository's user stream, with one listener (the router). A second listener that starts during a sign-out sees the user first, clears the mark, then counts the sign-out as lost.
- Build it with `Stream.multi` plus `listen`, like the user stream. An `async*` generator with `await for` over it made the test's `cancel()` hang (cause not looked into).
- Going back after a new sign-in with go_router: in a `routerDelegate` listener, keep `(userId, router.state.uri)` only while a user is signed in, so the redirect to the login screen never overwrites it. On the lost event, save that pair. In `redirect`, a signed-in user on a public route goes to the saved place only when the user id matches, else home; clear it either way.
- Say it on the login screen, not where the event arrives: the event and the redirect come in either order. Keep a provider flag; the login screen watches it, and in a post-frame callback shows a snackbar and clears it.
- A note after an account delete: take `ScaffoldMessenger.of(context)` before the awaits and show the snackbar after `signOut()`. The root messenger keeps it across the redirect to the login screen.

## Noticing a session revoked while the app sits open

Verified 2026-12-08 on a macOS debug build (supabase_flutter 2.18.3) with a phone revoking it; the phone side is covered by widget tests only.

- When another device revokes a session (deletes its `auth.sessions` row, or signs out with scope `others`), the revoked device's access token keeps working locally until it expires (up to the JWT expiry, 1 hour by default). RLS that also checks the session (a `session_is_active()` function: `exists` on `auth.sessions` where `id = auth.jwt() ->> 'session_id'` and `user_id = auth.uid()`) refuses its reads and writes at once, but nothing tells the app: realtime `postgres_changes` just stops delivering, with no error.
- So an app left on screen keeps its signed-in UI until something asks the server: a pull, a refused write, a realtime reconnect, or the SDK's token refresh near expiry. To end it sooner, ask the RPC and, on `false`, call `refreshSession()`: the server refuses the refresh and the SDK signs out by itself (see above).
- When to ask, cheaply, from a widget wrapping the signed-in screens with an `AppLifecycleListener`:
  - a one-shot `Timer` 5 minutes after the last check, rescheduled when each check ends (not when it starts, or a check that hangs past the interval stops the chain), only while shown (`onShow` starts it, `onHide` cancels it);
  - `onResume`, at most once a minute: on desktop it fires on every window focus (`inactive` to `resumed`), on mobile after `onShow` when coming back;
  - a timeout on each check (30 s), so a hung call gives way;
  - after the await, reschedule only when `mounted`: the check may have signed out and disposed the widget.
- Load: one tiny RPC per device every few minutes while the app shows. Measured: a Mac left on Home, untouched, signed out about 3 minutes after the revoke.
- In widget tests, a check that never completes leaves its timeout `Timer` pending, which fails the test ("A Timer is still pending even after the widget tree was disposed"): pump past the timeout before the test ends.
