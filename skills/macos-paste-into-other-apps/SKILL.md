---
name: macos-paste-into-other-apps
description: Paste into the app that was in front from a macOS app (a clipboard history picker, a snippet tool), by giving focus back and posting Cmd+V with CGEvent, including the Accessibility permission (PostEvent) and why a switch turned on in System Settings does not take effect until the app restarts. Use when a macOS app should paste for the user, when the paste does nothing and the user has to press Cmd+V, or when the app keeps asking for Accessibility after it was allowed.
---

# Paste into other apps on macOS

Checked on 2026-11-10 on macOS 26.6 (25G72), Apple Silicon, with a sandboxed Flutter app (Debug build, Apple Development signing). Not checked yet on a Release, notarized or App Store build.

## How the paste works

1. Before the popup takes focus, keep `NSWorkspace.shared.frontmostApplication` (drop it when it is this app).
2. Put the picked item on `NSPasteboard.general` first. A paste that fails then still leaves it there for a manual Cmd+V.
3. On close, hide the popup, then `app.activate(options: [])` on the kept app.
4. Only when `CGPreflightPostEventAccess()` is true, wait until that app is frontmost (check `processIdentifier` every ~0.15 s, a few tries), then post Cmd+V:

```swift
let source = CGEventSource(stateID: .combinedSessionState)
for keyDown in [true, false] {
  let event = CGEvent(keyboardEventSource: source, virtualKey: CGKeyCode(kVK_ANSI_V), keyDown: keyDown)
  event?.flags = .maskCommand
  event?.post(tap: .cghidEventTap)
}
```

Give up when the app does not come to the front in time. Pasting into whatever app the user switched to meanwhile is worse than not pasting.

## Permission

- `CGRequestPostEventAccess()` adds the app to System Settings → Privacy & Security → Accessibility. The user turns the switch on there. When it returns false, open `x-apple.systempreferences:com.apple.preference.security?Privacy_Accessibility`.
- The App Sandbox does not block this: a sandboxed app pasted fine once allowed (verified).
- **The running app does not see the new permission.** After the switch was turned on, `CGPreflightPostEventAccess()` kept returning false in the running process, both in the app's own settings row and for the paste. It returned true after a quit and relaunch (verified 2026-11-10). So:
  - Re-reading the permission when the app becomes active again is not enough.
  - Once the user pressed Allow and access is still false, tell them in one line to turn it on, then restart the app. Keep the "pressed Allow" flag in app state, not in the settings screen, so leaving and reopening settings does not lose the hint.
  - Not verified: whether `AXIsProcessTrusted()` updates live.
- **An in-app Restart button works** (verified 2026-11-10, same setup): `NSWorkspace.shared.openApplication(at: Bundle.main.bundleURL, configuration:)` with `createsNewApplicationInstance = true`, then `NSApp.terminate(nil)` a moment later (Flutter: the `restart_app` package does this on macOS). The new process saw the permission, and its hotkey and status item worked.
  - The old and new process overlap briefly. Release global resources first: unregister the global hotkey and hide the status item, then register them again when the relaunch fails. Done this way, it worked. Not verified: what happens without the release (the new process may fail to take the same hotkey, and two tray icons may show for a moment).
  - Guard the button against a second press while restarting.
  - `restart_app` 1.11.0 (checked 2026-12-24 in a sandboxed test app) quits first and opens the app again after the old process is gone, so the two no longer overlap. Let go of the hotkey and icon all the same.
- When paste access is missing, the code above skips the paste without a word. Show it where the user picks: in the popup's footer ("Allow paste in Settings", Return copies only) and in the settings row, so "it only copies" has a visible reason.
- A paste wait of ~1.5 s in all (10 tries of 0.15 s) covers apps slow to come back (Electron apps, another Space, a busy Mac).

## Troubleshooting

- The switch is on but the app still asks: quit and relaunch first. If it still asks, the list may hold an old entry for another build with the same name. Reset and allow again:
  `tccutil reset Accessibility <bundle-id>` and `tccutil reset PostEvent <bundle-id>`, remove leftover entries with `−`, relaunch, press Allow, turn it on, relaunch.
- The entry is tied to the build's signature, not only its bundle id (verified 2026-11-22). Builds of the same app signed differently (a Debug build with Apple Development, an archive with Developer ID or another team, an App Store build) look like one app in the list but only one of them matches the switch. Run the build that was allowed, or reset and allow the one being run. `codesign -dr - <App>.app` shows the requirement a build carries.
- A crash report from `IMAutomaticHistoryDeletionAgent` (parent `launchd_sim`, in `_dispatch_ios_simulator_memorypressure_init`) comes from an iOS Simulator, not from the app. Ignore it.
