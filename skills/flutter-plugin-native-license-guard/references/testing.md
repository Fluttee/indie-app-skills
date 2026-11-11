# Testing a check whose verdict is a native abort()

The pass path leaves the app alive; every block path is a native `abort()` that crashes
the whole process. So the test must observe the process from **outside**.

## Why not a Flutter integration_test

An in-process Dart `integration_test` runs inside the very process that `abort()` kills.
When the verdict is block, the test harness dies with the app and cannot report. Use a
**host-side shell script** that launches the example app and scores PASS/FAIL by whether
the process stayed alive or crashed. Run it on a real Android device and a booted iOS
simulator.

## Harness shape

1. The example app auto-fires the check shortly after launch (no manual taps):

   ```dart
   static const _auto = bool.fromEnvironment('AUTO');   // "true"/"false" ONLY
   if (_auto) Future.delayed(const Duration(seconds: 1), _resolve);
   ```

   Build with `--dart-define=AUTO=true`. **`AUTO=1` leaves it false** —
   `bool.fromEnvironment` accepts only the literal strings `"true"`/`"false"`.

2. The script, per scenario, injects a purchase code into the config, rebuilds, launches,
   waits, then scores. It restores the config files on exit (even on Ctrl-C) and never
   overwrites a good backup with an injected one (restore any leftover backup first, then
   back up fresh).

## Scenarios

| Scenario      | Setup                              | Expected      |
|---------------|------------------------------------|---------------|
| `happy`       | valid code + licensed domain       | 200 → alive   |
| `invalid`     | bogus code                         | 403 → crash   |
| `empty`       | no code                            | block → crash |
| `watchdog`    | no handshake (AUTO off, no calls)  | ~grace → crash|
| `wrongdomain` | valid code + unlicensed domain     | 403 → crash (shows domain binding) |

A strict scorer: `happy` passes only if the process is **alive and uncrashed**;
block scenarios pass only if the process is **both crashed and gone**. "Not running, no
crash evidence" is a FAIL, not a pass.

## Injecting the code

- **iOS Info.plist:** `plutil -remove <LICENSE_KEY>` then
  `plutil -insert <LICENSE_KEY> -string "<code>"` (empty string for the `empty` case).
- **Android manifest:** regex-replace the `android:value` of the `<LICENSE_KEY>`
  meta-data (empty string clears it). The element must already exist for the replace to
  match, so keep it present (value empty) at rest.

## Detecting a crash — platform gotchas

**iOS — the `.ips` crash report is flushed a few seconds AFTER the crash (race).** Do
not read it once at a fixed delay. Record a timestamp before launch, then poll (e.g. up
to ~6×2s) for the newest `~/Library/Logs/DiagnosticReports/Runner-*.ips` whose mtime is
≥ that timestamp AND whose contents contain the host **bundle id** (another crashing
Runner app would otherwise match). Give the wait ~20s total. The report's frames show the
chain (`abort → core_chk → resolve → URLSession → CFNetwork`, or `wd_run` for watchdog).

**iOS — detect "alive" by the process, not by a UI probe.** List simulator processes and
match the bundle id with the PID in column 1 (`awk` on the first numeric column) rather
than piping through tools that can SIGPIPE and flip the result.

**Android — the tombstone is in the `crash` logcat buffer, not `main`.** Clear only that
buffer (`adb logcat -b crash -c`) before the run, then look for the header
`F DEBUG ... signal 6 (SIGABRT) ... >>> <app.id> <<<` with
`grep -qF ">>> <app.id> <<<"`. Also `uninstall` before `install` so stale app data from a
previous scenario does not leak in.

**Android — `adb shell date '+%H:%M:%S'` loses the time** because the unquoted spaces are
re-split on the device shell; it returns only the date. Don't anchor logcat on a device
timestamp — clear the buffer instead.

## Watchdog confirmation

- `watchdog` scenario: AUTO off and the app makes no network call → after `grace`
  seconds it aborts (Android `E/<tag>` + SIGABRT; iOS crash frame `wd_run`).
- Watchdog-**defused** check: run `happy` but wait **longer than `grace`** (e.g. 100s for
  a 90s grace). The one handshake from the single `resolve` call keeps the app alive past
  the grace — proof that one network call permanently defuses the watchdog.

## Credentials for the runner

Read the license code / `<DOMAIN>` from the environment or a local `.env`-style file so no
code is typed per run, and let env vars override the file. Keep real credentials out of
any shared/public location; a private repo is fine.
