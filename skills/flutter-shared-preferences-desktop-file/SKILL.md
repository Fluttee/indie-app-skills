---
name: flutter-shared-preferences-desktop-file
description: Use SharedPreferencesAsync (or SharedPreferencesWithCache) next to the legacy SharedPreferences.getInstance() in one Flutter app without the two overwriting each other on Windows and Linux, and move app settings out of flutter_secure_storage. Use when adding SharedPreferencesAsync to an app where a package (for example the Supabase session) already uses the legacy API, or when a desktop setting reverts or a session is lost after a write.
---

# shared_preferences: one file per store on Windows and Linux

Built 2026-11-18 on `shared_preferences` 2.5.x. The clash below was read from the plugin's Windows and Linux code, **not reproduced** on a device.

## The clash

On Windows and Linux both the legacy `SharedPreferences.getInstance()` and `SharedPreferencesAsync` default to the same `shared_preferences.json`. Each store keeps its own copy in memory and rewrites the whole file from it on every write. So a write through one store can undo a write through the other: a setting reverts, or a package that keeps its session with the legacy API (for example `supabase_flutter`) loses it.

Fix: give the new store its own file.

```dart
SharedPreferencesOptions get settingsFileOptions => kIsWeb
    ? const SharedPreferencesOptions()
    : switch (defaultTargetPlatform) {
        TargetPlatform.windows =>
          const SharedPreferencesWindowsOptions(fileName: 'settings'),
        TargetPlatform.linux =>
          const SharedPreferencesLinuxOptions(fileName: 'settings'),
        _ => const SharedPreferencesOptions(),
      };

final prefs = SharedPreferencesAsync(options: settingsFileOptions);
```

Android (DataStore for the async API, the XML file for the legacy one) and iOS and macOS (`NSUserDefaults`, written key by key) do not rewrite the other store's data, so they need no option.

## Settings out of flutter_secure_storage

App settings (theme, toggles, limits) need no encryption. In the Keychain or DPAPI they cost a slower read, can fail before the first unlock, and on iOS the default access group starts with the team ID, which an App Transfer loses (`apple-app-transfer`). Move them once:

- On the first read, a value already in shared_preferences wins; otherwise copy the secure value over, then delete the secure item.
- Keep in secure storage only what an extension must read from the shared Keychain group, and real secrets (keys, tokens).
- `SharedPreferencesAsync` reads from the platform each time, so a background isolate (a push handler) sees the main isolate's writes.
