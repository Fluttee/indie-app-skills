---
name: macos-services-menu
description: Add an item to the macOS Services menu and the right-click menu of selected text (for example "Send to <App>") from a Flutter or native app, and test it end to end without clicking on the Mac, through NSPerformService. Use when a macOS app should take selected text from other apps, when the Services item does not show, or when a test call returns true but the app never gets the text.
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

- **Gotcha:** without `NSApplication.shared` and the run loop, `NSPerformService` still returns `true`, but the provider is never called. Seen 3 times in a row on 2026-11-19, and fixed by these two lines.
- Cover three cases: the window open, the app hidden, and the app quit (macOS should launch it, then call the provider).
- To see the result without taking over the screen, capture only the app's window. Find its id with `CGWindowListCopyWindowInfo` (owner name, `kCGWindowIsOnscreen`), then run `screencapture -x -o -l <id> out.png`.
- To confirm the selector runs, attach to a Debug build with `lldb -p <pid> -b -o "br set -r '<Provider>.<selectorName>'" -o continue -o "bt 8" -o detach`. The backtrace shows `NSServiceListener _doInvokeServiceIn`.
