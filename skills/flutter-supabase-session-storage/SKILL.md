---
name: flutter-supabase-session-storage
description: Where supabase_flutter keeps the signed-in session on each platform, and how to stop a restored backup or a reinstall from starting signed in with an old session. Covers a Keychain LocalStorage on iOS and macOS (this-device items, dropped on a fresh install), Android Auto Backup rules that leave out the legacy shared_preferences file while settings in DataStore are still restored, and the web. Use when adding Supabase Auth to a Flutter app, when a new phone or a reinstall opens already signed in, or before choosing backup rules on Android.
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
