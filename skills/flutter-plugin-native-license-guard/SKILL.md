---
name: flutter-plugin-native-license-guard
description: Hide a sensitive runtime check (a paid-app license / anti-piracy check, or any secret-bearing verdict) inside a precompiled native binary shipped with a Flutter plugin, so the endpoint, token, request fields, block decision and a tamper watchdog are machine code instead of readable Dart. Covers why Dart cannot hold the secret, the C core + Android .so (JNI) + iOS static .xcframework layout, XOR-obfuscated secret tables, a handshake that defuses a watchdog on the first network call, the three kill paths, debug-only gating, server-side domain binding, and how to test a check whose verdict is a native abort(). Use when asked to "stop people cracking the paid app", "hide the license key / endpoint from the package", "move the check into native code", "add a tamper watchdog", or "why can customers just delete the Dart license check".
---

# Native-hidden license guard for a Flutter plugin

A technique for keeping a sensitive verdict out of readable source: the logic that
decides "is this install allowed" lives in a compiled C core, shipped as an Android
`.so` and an iOS static `.xcframework` inside a Flutter plugin. Dart always ships as
source, so anything in Dart (an endpoint, a token, the block branch) can be read and
patched out of a purchased package. Moving it to machine code raises the bar.

Checked 2026-11-11 on Flutter 3.47.7, Android NDK (API 21 floor), iOS min 13.0,
clang C11 (`<stdatomic.h>`, `pthread`). Verified end to end on a real Android device
and a booted iOS simulator.

Placeholders used below (rule: this skill is project-agnostic). Swap for your own:
`<core>` the C core name, `<plugin>`/`com.example.<plugin>` the plugin package,
`<Vendor>` your vendor prefix, `<LICENSE_KEY>` the config key holding the purchase
code. The real secret tables, endpoint and token live only in the private plugin
repo's C source, never in a shared skill.

## Activation triggers

- "People are cracking the paid app / sharing it", "add anti-piracy / a license check".
- "Hide the license key / endpoint / token so it is not in the package".
- "Move the check into native code", "they just deleted the Dart check".
- "Add a tamper watchdog / kill switch that fires if the check is stripped".
- "How do I test a check that crashes the app on purpose".

Not for: store-level licensing (Play Licensing / StoreKit receipts), server-only
gating with no client secret, or obfuscating the whole app (use the toolchain's
R8/`--obfuscate` for that). This is for one sensitive verdict that must run client-side.

## The core idea

- **Dart ships as source. Secrets cannot live there.** A customer who receives the
  package can read every `.dart` file and delete or short-circuit any check written in
  it. So the endpoint, auth token, request field names, the pass/block decision, and
  the watchdog all live in a C core compiled to a binary. The customer gets only `.so`
  / `.xcframework`; the Dart side just forwards a URL origin and reads a config value.
- **Keep network I/O and config reads on the platform side**, not in the binary API,
  so the binary stays a pure function table (build request, evaluate verdict, block,
  watchdog) that is easy to compile for every ABI.
- **Gate the whole thing to debug builds.** The check (watchdog included) only runs
  when the app is debuggable. Release builds that end users run never execute it, so a
  false positive can never crash a shipped app. The target is developers running an
  unlicensed copy in debug, not end users. See [references/integration.md](references/integration.md).

## Shape

```
Dart (always source)              Native core (compiled; secrets live here)
────────────────────              ─────────────────────────────────────────
any http call ─ init path ─▶ resolve(origin):      [debug-only]
                               1. handshake()      → defuses the watchdog (once)
                               2. read <LICENSE_KEY> from platform config
                                  (empty → block() → abort)
                               3. build_request(origin, key)  → url + body
                                  (endpoint + token decoded from XOR tables)
                               4. POST, then check(status, body)
                                     403 → block(msg) → abort()
plugin attach ─▶ arm(grace):   watchdog thread; no handshake in `grace`s → abort()
```

## Three kill paths (all a native `abort()`, debug only)

1. **No license key present** → `block(nil)` right away.
2. **Server rejects** (bad code, or code not licensed for that domain) → the response
   is `403` → `check()` → `block(msg)`. The verdict is evaluated **inside** the binary
   so the Dart/Kotlin/Swift caller cannot read a flag and skip the crash.
3. **Watchdog** → the binary arms a thread on plugin attach; if the Dart→native path is
   stripped so the handshake never fires, after `grace` seconds (e.g. 90) it blocks.

## Key facts and gotchas (verified 2026-11-11)

- **Handshake fires on the FIRST network call, before the network, so it works
  offline.** `resolve()` calls `handshake()` as its first statement, before reading the
  key or hitting the network. One `httpGet`/`httpPost` anywhere in the app defuses the
  watchdog permanently, even with no connectivity and even if that request fails. A real
  app that never makes any network call for `grace` seconds is the only thing the
  watchdog bites — acceptable because such an app is almost certainly a stripped build.
- **Watchdog is a single-shot, idempotent, atomic test-and-set.** `arm()` uses
  `atomic_compare_exchange_strong` on an armed flag so at most one thread ever starts;
  the handshake sets an `_Atomic int` flag that the thread polls (`while(left>0 && !hs)`).
- **Export only the public API under `-fvisibility=hidden`.** Compile with
  `-fvisibility=hidden` and mark the handful of entry points
  `__attribute__((visibility("default")))`; internal helpers (decode, request build,
  JSON scan) stay hidden. Strip with `-Wl,-s` and `--gc-sections`.
- **Secrets are XOR-obfuscated byte tables, decoded at runtime into stack buffers.** A
  short rolling key XORs each secret (endpoint, field names, token, default message).
  Never store them as plaintext string literals — `strings` on the binary would dump
  them. Decode into a local buffer only for the moment they are used. Details and the
  encoder approach: [references/mechanism.md](references/mechanism.md).
- **JNI name mangling: `_` in a package becomes `_1`.** A method `ping` in
  `com.example.common_library.Rt` is `Java_com_example_common_1library_Rt_ping`. Getting
  this wrong gives `UnsatisfiedLinkError` at runtime, not a build error. `System.loadLibrary("<core>")` loads `lib<core>.so`.
- **iOS consumes the `.xcframework` through CocoaPods, not SPM.** Add a `module.modulemap`
  so Swift can `import <core>`, vendor the framework in the podspec, and disable SPM
  (`flutter config --no-enable-swift-package-manager`) so the example/host builds against
  the pod. Build device (arm64) and a fat simulator slice (arm64+x86_64) with
  `xcodebuild -create-xcframework`.
- **Server enforces domain binding.** A valid code succeeds on its licensed domain
  (200) and is rejected on any other (403 → crash). Confirmed via the server-reject code
  path, not a network error, on both platforms. The origin the app sends is the binding
  the server checks.
- **`bool.fromEnvironment('X')` only accepts the strings `"true"`/`"false"`.** A test
  harness built with `--dart-define=X=1` leaves the flag **false**. Use `X=true`.
- **Testing needs a host-side script, not a Flutter `integration_test`.** The unlicensed
  verdict is a native `abort()` that crashes the whole process; an in-process Dart test
  dies with it and cannot assert. Drive the example app from a shell script that injects
  a code per scenario, launches, and scores PASS/FAIL by whether the process stays alive
  or aborts. Crash-detection gotchas (iOS `.ips` flush race, Android tombstone lives in
  the `crash` logcat buffer) are in [references/testing.md](references/testing.md).

## Workflow

1. **Write the C core** as a pure function table: `build_request`, `evaluate`, `check`
   (evaluate-and-block), `block`, `handshake`, `arm` (watchdog). Keep network and config
   out of it. See [references/mechanism.md](references/mechanism.md).
2. **Obfuscate every secret** (endpoint, field names, token, message) as XOR byte tables
   with a rolling key; decode at point of use. Keep the encoder script in the private
   repo only.
3. **Bridge per platform.** Android: a JNI file mapping an `external` Kotlin `object` to
   the core (mind `_1` mangling); `System.loadLibrary`. iOS: a module map + vendored
   `.xcframework`, `import <core>` in Swift. See [references/integration.md](references/integration.md).
4. **Wire the Dart→native path.** Call `handshake()` first in `resolve()`, read the
   config key, block if empty, build the request, POST, then `check(status, body)`. Arm
   the watchdog on plugin attach. Gate everything to debug builds.
5. **Keep the source out of the shipped package.** Only the compiled `.so`/`.xcframework`
   ship; list the C source folder in `.pubignore` (for pub) or exclude it from the
   customer branch. Never log or comment how the verdict works in shipped code.
6. **Test with a host-side runner** on a real device + simulator. See
   [references/testing.md](references/testing.md).

## Do not

- Do not put the endpoint, token, or the block decision in Dart, or expose a native
  function that merely *returns* the verdict for Dart to act on — the caller would skip
  it. The binary must `abort()` itself.
- Do not run the check in release builds. A network blip or server outage would crash
  real users' apps. Debug-only keeps the blast radius on developers.
- Do not store secrets as plaintext literals in the C source — XOR-encode them, or
  `strings` on the binary reveals them.
- Do not document the live endpoint/token/XOR key outside the private plugin repo (this
  skill included).
