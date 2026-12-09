---
name: macos-services-menu
description: Add an item to the macOS Services menu and the right-click menu of selected text or of files in Finder (for example "Send to <App>") from a Flutter or native app, and test it end to end without clicking on the Mac, through NSPerformService. Use when a macOS app should take selected text or image files from other apps, when the Services item does not show, or when a test call returns true but the app never gets the text or files.
---

# macOS Services menu item

Checked on 2026-11-19 on macOS 26.6, Apple Silicon, with a sandboxed Flutter app (Debug build, Apple Development signing). Not checked yet on a notarized or App Store build, and the right-click menu itself was not clicked in this check.

## Setup

- `Info.plist`, `NSServices`: one dict with `NSMenuItem` `{default: "<Item title>"}`, `NSMessage` `<selectorName>`, `NSPortName` `$(PRODUCT_NAME)`, `NSSendTypes` `[public.utf8-plain-text]`.
- An empty `NSRequiredContext` dict lets macOS show the item without the user turning it on in Keyboard settings.
- The provider is an `NSObject` with `@objc func <selectorName>(_ pasteboard: NSPasteboard, userData: String?, error: AutoreleasingUnsafeMutablePointer<NSString?>)`. Set `error.pointee` to refuse, for example for blank text.
- Set `NSApp.servicesProvider = provider` early. In a Flutter plugin, `register(with:)` is early enough.
- The call comes on the main thread. To hand it to Dart, use an `FlutterEventChannel` sink. Keep a small queue while nothing listens (signed out, still starting), and flush it in `onListen`.
- No App Group or extra entitlement is needed. The app stays sandboxed.

## Files from Finder (checked 2026-12-06, macOS 26.6, sandboxed Debug build)

- A second `NSServices` dict with `NSSendFileTypes` `[public.image]` (or another UTI) in place of `NSSendTypes`, and an empty `NSRequiredContext`. Finder shows it in the right-click menu of matching files, in the bottom group with other apps' items.
- The same `NSMenuItem` title as the text item is allowed: `pbs -dump` lists two entries with their own `NSUUID`.
- In the provider, `pasteboard.readObjects(forClasses: [NSURL.self], options: [.urlReadingFileURLsOnly: true]) as? [URL]` gives every picked file. A sandboxed app with only `files.user-selected.read-write` could read them with `Data(contentsOf:)`, also on a background queue after the provider returned, with no `startAccessingSecurityScopedResource`. Checked through `NSPerformService` from an unsandboxed tool; a real click in Finder's menu was not checked.
- Read and convert the files off the main thread, and send the result to Dart on the main thread. Cap the count and the total bytes of one pick: every file is held in memory and copied again over the channel.
- Not verified: whether Finder hides the item when the selection mixes matching and other files. Skip files that are not the type in code anyway.

## Check the registration

- `/System/Library/CoreServices/pbs -update` refreshes the list. `pbs -dump` shows the entry with its `NSBundlePath`.
- With several copies of the same bundle id on disk (a build folder, a worktree, /Applications), `NSBundlePath` names only one of them. A running copy gets the call through its port. With none running, macOS launches the copy at `NSBundlePath`, which may be an older build.

## Test without clicks

A small Swift tool calls the item by its title, so the test sends no key or mouse events on a Mac someone is using:

```swift
import AppKit
_ = NSApplication.shared                    // Needed, see below
NSApp.setActivationPolicy(.prohibited)
let pb = NSPasteboard.withUniqueName()
pb.clearContents()
pb.setString(CommandLine.arguments[1], forType: .string)
print(NSPerformService("<Item title>", pb))
RunLoop.main.run(until: Date().addingTimeInterval(3))
pb.releaseGlobally()
```

- **Gotcha:** without `NSApplication.shared` and the run loop, `NSPerformService` still returns `true`, but the provider is never called. Seen 3 times in a row on 2026-11-19, and fixed by these two lines. (On 2026-12-06 a tool without them did reach the provider; keep them anyway.)
- **Files:** write one `NSPasteboardItem` per file with `item.setString(url.absoluteString, forType: .fileURL)`, then `pb.writeObjects(items)`. `pb.writeObjects([url as NSURL])` returned `true` but the service saw an empty pasteboard ("Pasteboard contained types ()") and the provider was not called.
- **Same title twice:** `NSPerformService("<Item title>", pb)` picks the first `NSServices` entry with that title, whatever is on the pasteboard ("service expects types (public.utf8-plain-text)"). To test the second entry, put it first for the test build, or give the items distinct titles. Finder picks by type, so this only affects the tool.
- **Two running copies of one bundle id:** the one started while another copy runs never opens its Services port: the call waits, then logs "never opened its Services port before the timeout". Quit every other copy, then start the build under test.
- **Build folder:** a `flutter build macos` run recreated the whole `build/macos` folder once (2026-12-06), deleting a release export kept inside it. Keep exports you still need outside `build/macos` before a test build.
- Cover three cases: the window open, the app hidden, and the app quit (macOS should launch it, then call the provider).
- To see the result without taking over the screen, capture only the app's window. Find its id with `CGWindowListCopyWindowInfo` (owner name, `kCGWindowIsOnscreen`), then run `screencapture -x -o -l <id> out.png`.
- To read and press a Flutter macOS app's widgets without clicks (2026-12-09, macOS 26, Flutter debug build), use the AX API from a tool the Terminal's Accessibility permission covers:
  - On `AXUIElementCreateApplication(pid)`, set `AXManualAccessibility` to true. The window's tree stayed empty at first. After `AXEnhancedUserInterface` was also set (it returned error -25208) it filled in with labels, buttons and the snackbar text. Not verified which of the two did it
  - `AXUIElementPerformAction(element, kAXPressAction)` pressed Flutter buttons (a SnackBar's actions) and the app's menu bar items, with no key or mouse event
  - Match labels exactly: a "contains Settings…" match hit the Apple menu's "System Settings…" first and opened it
  - Icon buttons with only a tooltip did not show in the tree. Reach their screen through the menu bar
  - A Flutter `MenuAnchor` popup was on screen but none of its items were in the tree (also missing from Android's `uiautomator dump`). Not checked with VoiceOver
  - A left click sent with `CGEvent.postToPid` to the app in the background did nothing in the Flutter view. Picking from such a menu needs a real click
- To confirm the selector runs, attach to a Debug build with `lldb -p <pid> -b -o "br set -r '<Provider>.<selectorName>'" -o continue -o "bt 8" -o detach`. The backtrace shows `NSServiceListener _doInvokeServiceIn`.
