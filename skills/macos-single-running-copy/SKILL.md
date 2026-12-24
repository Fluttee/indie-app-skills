---
name: macos-single-running-copy
description: Stop two copies of a macOS app (one in /Applications, one in Downloads or a build folder) from running at once and sharing one session, database or hotkey. A guard in the app delegate's init that opens the running copy and quits, and why LSMultipleInstancesProhibited or a plain bundle id check can break an in-app restart. Use when an app must run once, when two tray icons show, or when a second copy logs the first one out.
---

# One running copy of a macOS app

Checked 2026-12-24 on macOS 26.6 with two small AppKit apps of the same bundle id, not yet with a signed release build.

- macOS already opens the running app when the same bundle is opened again. It does not when a copy lies in **another folder**: both run.
- Guard, before anything heavy starts (Flutter: `override init()` of the `AppDelegate`, before the nib makes the window and the engine), release builds only so a debug build runs beside the installed app:
  1. `NSRunningApplication.runningApplications(withBundleIdentifier:)`, keep one not terminated, with a **lower pid** and a **different `bundleURL`** (symlinks resolved)
  2. `NSWorkspace.shared.openApplication(at: other.bundleURL, configuration: .init())`: the other copy gets `applicationShouldHandleReopen`, as from a click on its icon
  3. Wait on a semaphore for the completion, with a timeout, then `exit(0)`
- The lower pid rule: of two copies started together (at login) exactly one stays. Without it both can quit.
- The different folder rule leaves an in-app restart alone, which may open the same bundle while the old process is still there.
- `LSMultipleInstancesProhibited` was not used: `restart_app` before 1.10.3 opens the new copy before the old one quits, which that key can block.
- Test it with dummy bundles (an `Info.plist` with a made-up bundle id, ad-hoc signed), never with a second copy of a real app that is signed in.

## `restart_app` 1.11.0 on macOS

It now asks the app to quit first, and a small shell opens it again after the process is gone. This works inside the App Sandbox (checked 2026-12-24 with an ad-hoc signed sandboxed app).
