---
name: flutter-background-sync-supabase
description: Send data from a Flutter Android app to Supabase while the app is closed, with WorkManager, without breaking the user's session. Covers why a background job must never use or refresh the user's Supabase session (rotating refresh tokens), a per-device secret checked by SQL functions open to anon, the workmanager plugin's engine and scheduling rules, sharing a credential between the app and the job with SharedPreferencesAsync, and races between sign-out and the job. Use when a user asks "sync in the background", "WorkManager with Supabase", "report while the app is closed", "background job gets signed out", or "periodic task in Flutter".
---

# Flutter background sync to Supabase (Android)

Checked 2026-11-13 by reading plugin sources and with unit and SQL tests: Flutter 3.50, `workmanager` 0.10.10 (`workmanager_android` 0.10.9), `shared_preferences` 2.5.6 (`shared_preferences_android` 2.5.4), `supabase_flutter` 2.18.3. Checked on one phone 2026-11-13 (Samsung Galaxy A22 5G, Android 13, debug build): the job ran headless with the app in the background, `usage_stats` 2.0.1 and `SharedPreferencesAsync` worked in the job's engine, and the report reached Supabase. **Not verified yet**: release builds, other vendors, battery-saver and Doze behavior.

## Activation triggers

- Data must reach the server even when the user never reopens the app.
- A WorkManager job that calls Supabase, or users signed out after a background job ran.

## 1. Never use the user's session in the job

Supabase Auth rotates refresh tokens: each refresh returns a new refresh token and the old one stops working after a short reuse window. If the job's engine loads the session and refreshes it, the app still holds the old token, and the user is signed out once the app's access token expires.

- Give the job its own `SupabaseClient(url, publishableKey, authOptions: const AuthClientOptions(autoRefreshToken: false))`. Never `Supabase.instance.client`, never `Supabase.initialize` in the job.
- Do not hand the access token to the job either: it expires in about an hour, and refreshing it is the problem above.

## 2. A per-device secret instead

1. Signed in, the app makes a random secret (32 bytes from `Random.secure()`, base64url) and calls an `authenticated` RPC `set_device_secret(device, secret)`. The server stores only `sha256(secret)` in a table clients cannot read, one row per device, replaced on each set. Check the device belongs to the caller and is not revoked.
2. The job calls `security definer` functions granted to `anon`: `plan(device, secret)` and `report(device, secret, ...)`. Each looks up the device's owner by hash, also checking the device is not revoked, and raises a distinct error (for example 42501 `bad device secret`) when it does not match.
3. Put the business rules in one private function that takes the user id, and call it from both the signed-in RPC (`auth.uid()`) and the device RPC. The rules then cannot drift apart.
4. Revoke `execute` on the private helpers from `public`, `anon` and `authenticated`, and test it with `has_function_privilege('authenticated', oid, 'execute')`. A helper that skips the sign-in check is a hole if a client can call it.
5. The secret only allows what the device could fake anyway (its own reports), so plain SharedPreferences is enough. Use secure storage if your secret allows more.

## 3. workmanager plugin rules (0.10.x, Android)

- The job always runs in a **new FlutterEngine** with plugins auto-registered. Nothing from the app's isolate exists there: load config (`.env`) again, create clients again.
- The callback must be a top-level or static function with `@pragma('vm:entry-point')`. Call `Workmanager().initialize(callback)` in `main` before `runApp`, and wrap it in try/catch so the app still opens if it fails.
- Periodic work has a 15-minute minimum. Use `registerPeriodicTask` with `ExistingPeriodicWorkPolicy.update` (hourly is a fair default), plus a one-off `registerOneOffTask` with `ExistingWorkPolicy.replace` and a few minutes delay when the app goes to the background (`AppLifecycleListener.onHide`).
- `Constraints` is not a const constructor: use a getter, not `static const`.
- Return `true` when there is nothing to do or the secret was rejected (retrying cannot help), `false` for errors worth a retry (network).
- Cancel both unique works on sign-out. Checked on the phone: no job left after sign-out, and signing in again set a new secret and scheduled the job again.
- Give the job's client a request timeout, `postgrestOptions: const PostgrestClientOptions(requestTimeout: Duration(seconds: 10))` (postgrest 2.9.1). It aborts the request for real; GET and HEAD are tried 3 times, then throw `TimeoutException`, and RPC calls (POST) are not retried. Treat the timeout as a retry (`false`). `Supabase.initialize(postgrestOptions: ...)` takes the same option for the app, and `functions.invoke(abortSignal: Future.delayed(...))` covers Edge Functions (throws `RequestAbortedException`).
- Testing: `adb shell cmd jobscheduler run -f <package> <job id>` does **not** run it early. WorkManager logs "Delaying execution ... because it is being executed before schedule" and reschedules. Wait for the one-off run instead, and find the job ids with `adb shell dumpsys jobscheduler | grep <package>`.
- Testing: `adb shell am force-stop <package>` removes the app's scheduled jobs (seen 2026-11-24, Samsung, Android 13). To test the job with the app closed, open the app so it schedules the work, then press Home. Do not force-stop.
- `debugPrint` in the job shows in logcat (`I/flutter`) under the app's process.

## 4. Sharing the credential between app and job

- Use `SharedPreferencesAsync`, not `SharedPreferences`: the legacy one caches in each engine, so the job can read a stale value. The async API has no cache (Android backend: DataStore).
- Store the credential as **one** JSON value. With several keys, a sign-out's `clear` can interleave with a save still in flight and leave half of each.
- In the job, on "secret rejected", re-read the store and clear it only if it still holds the rejected secret. The app may have set a new one meanwhile.
- In a Riverpod provider that sets the secret, do not treat "auth still loading" as signed out, or every app start clears and replaces the secret. Check `ref.mounted` after each await, before saving and before scheduling.
- Tests: `SharedPreferencesAsyncPlatform.instance = InMemorySharedPreferencesAsync.empty()` from `shared_preferences_platform_interface` (add it as a dev dependency).

## Open questions (not verified)

- Whether a stalled HTTP request in the app blocked the first secret call on one test phone (seen once, not seen again, cause unknown). Request timeouts (section 3) stop such a request from hanging forever; whether they fix that case is not verified.
- Other vendors (Xiaomi, Oppo and others delay or kill background jobs) and release builds.
