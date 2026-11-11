---
name: native-binary-release-checks
description: Verify portable iOS XCFrameworks and minified Android AARs before shipping them. Use for native binary build scripts, compiler compatibility, loader paths, metadata cleanup, and lifecycle regression checks. Excludes ordinary Dart UI changes and store submission workflows.
---

# Native binary release checks

Verified on 2026-11-10 with Xcode 26.6 / Swift 6.3.3 and Android Gradle Plugin 8.13.2.

## iOS frameworks

- Select the intended Xcode per command with `DEVELOPER_DIR`; do not change the global selection merely to rebuild a dependency. Inspect `xcodebuild -version` and `swiftc --version` rather than inferring the Swift minor version from Xcode's major version.
- When invoking `swiftc -emit-library` directly for a framework, explicitly pass `-Xlinker -install_name -Xlinker @rpath/<Module>.framework/<Module>`. Otherwise the output path can become an absolute install name, which consumers inherit during linking.
- Check `otool -D` on every architecture, including both slices of a universal simulator framework. Also inspect a linked consumer with `otool -L`.
- Inspect textual interface headers, then compile and link a minimal consumer with each supported toolchain. A newer compiler version in the header alone does not prove an import failure. A successful test of one toolchain does not establish compatibility with every older compiler.
- Optimize distributable builds explicitly, for example with `-O -wmo`. If source metadata is not part of the distribution, remove `.abi.json` and `.swiftsourceinfo` from the final copied framework.
- Search raw binary bytes for build-machine paths as well as using `strings`. A default `strings` scan can miss paths in Mach-O load commands. Verify the final shipped copy, not only an intermediate framework.

## Android AARs

- Inspect `classes.jar` inside the AAR. Put obfuscated internals in a library-specific namespace to reduce collisions between independently pre-obfuscated libraries.
- Keep producer shrinker rules separate from consumer rules. Identical keep declarations may be needed at both stages.
- Scope public API assertions to the intended wrapper. R8 can promote internal bytecode members to public for optimization.
- Source tests that reflect private names require an unminified variant. Test the minified artifact separately through its public API in a consuming app.

## Lifecycle and test evidence

- With UIScene lifecycle enabled, use scene activation callbacks or notifications. Retain pending presentation state when no foreground scene exists, and release or replace windows associated with disconnected scenes.
- Avoid retaining an Activity during executor work. Use application context for non-UI work, resolve a weak current Activity on the main thread, and restore pending UI when a new host starts.
- Rotation does not necessarily recreate an Activity: inspect `android:configChanges` and explicitly exercise recreation when testing it.
- Give asynchronous test launches unique result paths. Require evidence that the intended mock was called, so stale files or transport failure cannot masquerade as success.
- Distinguish simulated lifecycle notifications from actual scene disconnection, mocked server responses from live service checks, and native probes from full host-app tests.

## Full host-app probes (Android 13 device, Flutter 3.47.7, checked 2026-11-10)

- To force a real Activity recreation when `configChanges` covers orientation, font scale and ui mode, change a config it does not list: `adb shell settings put secure font_weight_adjustment 300` (Android 12+), then `settings delete secure font_weight_adjustment`. Confirm with `wm_on_destroy_called` and `wm_on_create_called` in `logcat -b events`. If no `wm_relaunch_resume_activity` appears, set a different value.
- `settings put global always_finish_activities 1` did not destroy Activities on the tested device. Do not rely on it from the shell.
- A library dialog still showing when its Activity is destroyed logs `android.view.WindowLeaked` (no crash) unless it is dismissed before destroy. Dismissing it from `ActivityLifecycleCallbacks.onActivityDestroyed` is the likely fix (not verified yet).
- When the main thread is busy and screenshots show nothing, count the app's windows in `dumpsys window windows` to tell whether a dialog was added.
- Dart VM service: `dart:` libraries are not debuggable by default. Call `setLibraryDebuggable` before `addBreakpointAtEntry` on `dart:io` `exit`, then `getStack` shows who exits the app. A Flutter app can have several isolates named `main`; pick the one with `PauseStart` after a `start-paused` launch.
- Do not test Android lifecycle while the UI isolate is paused in a debugger: it froze the main thread and caused an ANR (probably the merged platform and UI threads, not confirmed).

## Sources

- [Apple: run-path dependent libraries](https://developer.apple.com/library/archive/documentation/DeveloperTools/Conceptual/DynamicLibraries/100-Articles/RunpathDependentLibraries.html)
- [Apple: scene activation notifications](https://developer.apple.com/documentation/uikit/uiscene/didactivatenotification)
- [Apple: scene disconnection notifications](https://developer.apple.com/documentation/uikit/uiscene/diddisconnectnotification)
- [Android: handling configuration changes](https://developer.android.com/guide/topics/resources/runtime-changes)
- [Swift: library evolution](https://www.swift.org/blog/library-evolution/)
