# Wiring the core into the plugin (Android + iOS + Dart)

All names are placeholders. `<core>` the C core, `com.example.<plugin>` the package,
`<LICENSE_KEY>` the config key holding the purchase code.

## The contract

Dart does almost nothing sensitive: on any http call the plugin's init path hands the
site **origin** to a native `resolve(origin)`. Everything else is native:

1. `resolve()` calls the **handshake first** (defuses the watchdog, see mechanism.md).
2. Reads `<LICENSE_KEY>` from platform config (Android manifest `meta-data`, iOS
   `Info.plist`). Empty → `block()` → abort.
3. Builds the request in the binary, POSTs it on the platform HTTP stack, passes
   `(status, body)` back into the binary's `check()`.
4. Arms the watchdog once, on plugin attach.

All of it is **debug-only** (see gating below).

## Android (Kotlin + JNI)

Declare an `external` object that mirrors the core, and load the library:

```kotlin
object Rt {
    init { System.loadLibrary("<core>") }   // loads lib<core>.so
    external fun warm(grace: Int)           // -> core_arm
    external fun ping()                      // -> core_hs (handshake)
    external fun prepare(origin: String, key: String): String?  // -> core_rq, "url\nbody"
    external fun inspect(code: Int, body: String)               // -> core_chk (may abort)
    external fun halt()                      // -> core_blk(NULL)
}
```

JNI bridge (`core_jni.c`) — **mind the `_1` mangling**: an `_` in the package name
becomes `_1` in the symbol. For `com.example.common_library.Rt.ping`:

```c
JNIEXPORT void JNICALL
Java_com_example_common_1library_Rt_ping(JNIEnv *env, jclass c) { core_hs(); }
```

`prepare` returns `"url\nbody"` (the Kotlin side splits on the first `\n`); `inspect`
calls `core_chk` which aborts inside the binary when the verdict is block, so Kotlin
cannot read a flag and skip it.

Debug gate + flow:

```kotlin
private fun isDebuggable(ctx: Context): Boolean =
    (ctx.applicationInfo.flags and ApplicationInfo.FLAG_DEBUGGABLE) != 0

private fun warmUp() { if (isDebuggable(app)) Rt.warm(WATCHDOG_GRACE_SEC) }  // on attach

private fun resolve(endpoint: String?) {
    if (!isDebuggable(app)) return
    Rt.ping()                                  // handshake FIRST, before network
    val key = readManifestMeta("com.example.<plugin>.<LICENSE_KEY>")
    if (key.isNullOrEmpty()) { Rt.halt() }     // no code -> abort
    val prepared = Rt.prepare(normalized, key) ?: return
    val (url, body) = prepared.split('\n', limit = 2)
    val response = httpPost(url, body)         // platform HTTP
    Rt.inspect(response.code, response.body)   // 403 -> abort inside binary
}
```

## iOS (Swift + vendored xcframework)

Vendor the framework in the podspec and `import <core>`:

```ruby
# <plugin>.podspec
s.vendored_frameworks = '<plugin>/Frameworks/<core>.xcframework'
```

```swift
#if DEBUG
core_arm(Int32(watchdogGraceSec))            // arm on register/attach
#endif

static func resolve(endpoint rawEndpoint: String) {
    #if DEBUG
    core_hs()                                 // handshake FIRST
    let key = Bundle.main.object(forInfoDictionaryKey: "<LICENSE_KEY>") as? String ?? ""
    if key.isEmpty { core_blk(nil) }          // abort
    var urlBuf = [CChar](repeating: 0, count: 128)
    var bodyBuf = [CChar](repeating: 0, count: 2048)
    let ok = core_rq(normalized, key, &urlBuf, 128, &bodyBuf, 2048)
    guard ok == 1 else { return }
    // URLSession POST, then on completion:
    core_chk(Int32(statusCode), responseBody) // 403 -> abort inside binary
    #endif
}
```

The whole body is under `#if DEBUG`, so release builds compile the check out entirely.

### iOS build integration

- **Use CocoaPods, not SPM** for the xcframework in the example/host. Disable SPM:
  `flutter config --no-enable-swift-package-manager`, then `pod install`.
- The `module.modulemap` shipped in the xcframework headers lets Swift `import <core>`.
- If the host makes plain-http calls in debug, add `NSAppTransportSecurity` →
  `NSAllowsArbitraryLoads = true` to the host Info.plist (test harness only).

## Config keys (where the purchase code lives)

- **Android:** `<meta-data android:name="com.example.<plugin>.<LICENSE_KEY>"
  android:value="..."/>` in the app manifest; read with `PackageManager` meta-data.
- **iOS:** a top-level `<LICENSE_KEY>` string in `Info.plist`; read with
  `object(forInfoDictionaryKey:)`.

Leave the value **empty at rest** in any committed example/harness; inject the real code
at test time. Never bake a real purchase code into a committed file.

## Keeping the source out of the shipped package

Only the compiled `.so` and `.xcframework` ship. Put the C source folder in `.pubignore`
(pub) or exclude it from the branch customers receive. The header can note "vendored
binary; source in a private repo". Never log the endpoint/token or comment how the
verdict is computed in any shipped file (app, manifest/plist, or the published package).
