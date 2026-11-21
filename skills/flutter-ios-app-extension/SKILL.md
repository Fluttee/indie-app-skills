---
name: flutter-ios-app-extension
description: Add an iOS app extension (Share, Notification Service, Notification Content, widget) to a Flutter app, share the Keychain and an App Group with it, and use the app's signed-in session from Swift without breaking the app's own session. Also Control Center controls that open an app link (OpenURLIntent fails with 1107). Also App Intents that run on a locked phone (authenticationPolicy). Use when a Flutter iOS app needs native code that runs without the app, a control or widget button does nothing, or a Shortcut reads private data.
---

# iOS app extension in a Flutter app

Checked on 2026-11-06 with Flutter 3.x (Swift Package Manager plugins, no Podfile), Xcode 26, the iOS 27 simulator, supabase_flutter 2.18.3 (gotrue 2.27.3) and flutter_secure_storage_darwin 0.4.3. Not checked on a device yet (see the end).

## What an extension cannot do

- It cannot run Dart. Plugins and a Flutter engine are not available there, and a Share extension has about 120 MB of memory. Anything the app does in Dart (encryption, row format, API calls) needs a second copy in Swift, checked against fixed test vectors made by the Dart side.
- It cannot refresh a session whose refresh token rotates (Supabase, most OAuth servers). The app keeps the current refresh token in memory; if the extension uses the one in storage, the server sees a replaced refresh token come back and ends the whole session. So:
  - use the stored access token only while it has more than about a minute left;
  - otherwise save the work in the App Group, and let the app do it when it next opens.
- Supabase on iOS: `didChangeAppLifecycleState` restarts auto refresh on resume from the in-memory session and never re-reads storage, so a refresh done elsewhere is not picked up either.

## Adding the target from a script

Editing `project.pbxproj` by hand is fragile. The `xcodeproj` Ruby gem (ships with CocoaPods) does it; try the script on a copy of `Runner.xcodeproj` first and diff. Template: `references/add_extension.rb`.

- `new_target(:app_extension, ...)` creates Debug and Release only: add `Profile` (Flutter has three configurations).
- Base each configuration on `Flutter/Debug.xcconfig` or `Flutter/Release.xcconfig`, and set `MARKETING_VERSION = $(FLUTTER_BUILD_NAME)`, `CURRENT_PROJECT_VERSION = $(FLUTTER_BUILD_NUMBER)`: the extension's version must match the app's for App Store validation.
- `new_target` links `Foundation.framework` by a path inside one SDK version, and adds a `Frameworks` group for it. Swift does not need it: remove both.
- Put the "Embed Foundation Extensions" copy phase (`dstSubfolderSpec = 13`, plug-ins) before Flutter's "Thin Binary" run script, or the build reports a dependency cycle. Add a target dependency from Runner to the extension.
- Set `APPLICATION_EXTENSION_API_ONLY = YES`, `SKIP_INSTALL = YES`, `GENERATE_INFOPLIST_FILE = NO` with your own Info.plist, and leave `IPHONEOS_DEPLOYMENT_TARGET` and `SDKROOT` to the project.
- Saving with the gem re-sorts some entries and renames the `XCLocalSwiftPackageReference` comment for `FlutterGeneratedPluginSwiftPackage`: restore that comment with `sed` to keep the diff small.
- To match an existing extension, copy its `build_settings` and `base_configuration_reference` per configuration and change only the bundle id, Info.plist and entitlements paths. Check the diff by sorting the removed and added lines: the gem only re-sorts, so every removed line should come back.
- Shared Swift files (a `Shared/` group) go into the extension's Sources and the RunnerTests Sources, so they are unit tested without a test target for the extension.

## Keychain and App Group

- Keychain: give the app and the extension one `keychain-access-groups` entry, `$(AppIdentifierPrefix)<bundle id>.shared`. With it listed first, iOS saves every new item there, so flutter_secure_storage needs no change. Items saved before stay in the app's own group: not readable by the extension.
- Reading a flutter_secure_storage item from Swift: `kSecClassGenericPassword`, service `flutter_secure_storage_service` (its default), account = the Dart key, value UTF-8. Check on the simulator: `~/Library/Developer/CoreSimulator/Devices/<id>/data/Library/Keychains/keychain-2-debug.db`, table `genp`, column `agrp` (names are encrypted, the group is not).
- App Group: one project build setting, e.g. `APP_GROUP_ID = group.<bundle id>`, used in both entitlements (`com.apple.security.application-groups`) and as an Info.plist key (`AppGroupId = $(APP_GROUP_ID)`), so Swift reads it from `Bundle.main` instead of a hard-coded string.
- A plugin's Swift package is a separate module: it cannot use the app's `Shared/` files. Keep the few names it shares with the extension (folder, defaults key) as constants on both sides with a comment pointing at each other.
- Hand the extension what only Dart knows (server URL, key names) through a plugin method that writes App Group `UserDefaults` at each app start.
- A queue between extension and app: one file per item in the App Group container, named `<millis>-<uuid>.txt`, written `.atomic` with `.completeFileProtectionUntilFirstUserAuthentication`, folder excluded from backup. The app reads only `.txt` files (atomic writes rename at the end), sorted by name, and deletes a file only after reading it. Write the file before a network send and delete it on success, so an extension iOS ends mid-send still has its work done by the app; the cost is a rare duplicate when the reply is lost.

## Notification Service extension

Checked on 2026-11-07 with Xcode 27.1, the iOS 27 simulator and FCM HTTP v1.

- It runs only for a push with `mutable-content: 1` and an alert (title or body). With FCM v1, put `mutable-content` in `apns.payload.aps`; `notification.body` becomes the alert, and the `data` keys arrive in `userInfo` beside `aps`.
- APNs refuses a payload over 4096 bytes. Measure the whole payload (data, alert and `aps`), keep a margin for the few keys FCM adds, and send the sealed content only when it fits: otherwise send the plain alert, which the extension leaves as it is.
- When anything fails (no key yet, a row it cannot open), call the content handler with `request.content` unchanged, so the server's alert still shows.
- Reading the shared Keychain group is enough for it; it needs no App Group.
- Not verified: whether FCM writes non-ASCII as `\uXXXX` on the way to APNs. Counting each non-ASCII UTF-16 unit as 6 bytes covers both cases.

## Notification Content extension (a button in the expanded notification)

Checked on 2026-11-19 with Xcode 27.1 and the iOS 27 simulator, in a small test app and with `xcrun simctl push`. Not checked on a device.

- It can write the clipboard: `UIPasteboard.general.string = text` from a button in its view (`UNNotificationExtensionUserInteractionEnabled` true) and from a category action handled in `didReceive(_:completionHandler:)`. `simctl pbpaste` read the button's text back. Extensions with no UI cannot do this on a device, so test a device before relying on it.
- The app does not need to register the category. The extension shows for any notification whose `categoryIdentifier` matches `UNNotificationExtensionCategory` in its Info.plist. Only category actions need `setNotificationCategories`.
- `simctl push` with `aps.category` does reach a content extension, unlike a service extension.
- Link `UserNotificationsUI.framework` to the target in its Frameworks phase (`sourceTree = SDKROOT`, `path = System/Library/Frameworks/UserNotificationsUI.framework`), as Xcode's template does. `import UserNotificationsUI` alone did not link it in a target made with the `xcodeproj` gem: the extension crashed at launch (`EXC_BREAKPOINT`, `__extensionContextClass != nil` in ExtensionFoundation) and the expanded notification showed an empty area (checked 2026-11-19). `otool -L` on `<Name>.debug.dylib` shows whether it is linked. The gem's `add_system_framework` writes an SDK version into the path and adds an "iOS" group: fix both by hand.
- Not verified: a Notification Service extension setting `categoryIdentifier` on its mutable content, so the server need not send `category`. The API allows it.
- Not verified: a local notification posted with the same identifier as the push's `apns-collapse-id` replaces the push. If the app does that, give its notification the same category, and let the extension read the text from it too.
- Decrypt again in the content extension (it gets the original `userInfo`) instead of putting the whole plain text in the notification: the service extension shows only a preview.
- On a copy, dismiss with `extensionContext?.dismissNotificationContentExtension()`. Without text, `performNotificationDefaultAction()` opens the app as a tap would.

## App Intents (Shortcuts) that call Dart

Checked on 2026-11-08 with Xcode 27.1, the iOS 27 simulator, a debug build, a Flutter app using `UIScene` and an implicit engine.

- The iOS 27 simulator runs App Shortcuts from the Shortcuts app.
- An intent that runs with the app ended launches the app in the background, and that launch creates the scene (`UILinkConnectionAction` in the scene-create log): Flutter starts its implicit engine and runs `main`. Frames are not reliable there: in one run the first frame was drawn and none after it, in later runs none at all. So start code that waits for the first frame (`WidgetsBinding.waitUntilFirstFrameRasterized`, often used to keep plugin calls off the first frame) may never run, and screens built later (behind a splash, after an async start) never are. Start the services on the first channel call too, for example `Future.any([firstFrameRasterized, firstCall])`, and answer from them, not from a screen. Checked: with that, the app started in the background and the intent got its value.
- So a Dart method channel handler that only a screen sets is missing. Flutter then buffers the call instead of failing it: Swift waits until its own timeout, and the buffered call still runs once the screen sets its handler, maybe after the native side already gave up and took another path (a duplicate; read in Flutter's `ChannelBuffers`, not run). Set one handler from `main` that always replies, and let screens plug into it.
- Do not start a second, headless engine beside the app's to answer instead: plugins with one instance per app (firebase_messaging 17.0.1 keeps one `sharedInstance` and its channel) move to the newer engine and stay on it once it is destroyed.
- A debug build starts much slower than release, so do not size a native timeout from it. In the case checked, `Supabase.initialize` alone took 3 to 4.5 s in a simulator debug build (JIT), in the foreground too, while a profile build (AOT) on a mid-range Android phone started Firebase, Supabase and SQLite in about 140 ms. The iOS simulator runs debug builds only: measure the start with a profile build on a device, and test the full path on the simulator with a longer wait.
- Not verified: the same on a device, and on a release build.

## Control Center controls that open an app link

Checked on 2026-11-19 with Xcode 27.1 on the iOS 27.1 simulator, a `ControlWidgetButton` in a widget extension, and a Flutter app that reads links with an app-links plugin.

- `ControlWidgetButton(action: OpenURLIntent(url))` does nothing: the control fails with error 1107 and the app never opens.
- A custom `AppIntent` whose `perform` returns `.result(opensIntent: OpenURLIntent(url))` is not run either, with or without `openAppWhenRun`.
- What works: a custom intent with `static let openAppWhenRun = true` whose `perform` (on the main actor) runs in the app and opens the app's own URL through a hook the app sets at launch:

```swift
enum ControlLinks { @MainActor static var open: ((URL) -> Void)? }

@available(iOS 18.0, *)
struct OpenThingControlIntent: AppIntent {
  static let title: LocalizedStringResource = "Open Thing"
  static let isDiscoverable = false
  static let openAppWhenRun = true
  @MainActor func perform() async throws -> some IntentResult {
    ControlLinks.open?(URL(string: "myapp://thing")!)
    return .result()
  }
}
// In AppDelegate.didFinishLaunching, before `return super...`:
// ControlLinks.open = { url in UIApplication.shared.open(url) }
```

- Compile the intent's file into both the app target and the widget extension target, so both get it in their `Metadata.appintents`. The control in the extension then runs `perform` in the app process, where the hook is set, and the link plugin receives the URL as from any other link.
- Not verified: on a device, and from a cold start where the app was not running.

## Share extension: taking an image

Checked 2026-11-19 (Xcode 27.1, iOS 27 simulator, unit tests only; not yet on a device):

- Activation: add `NSExtensionActivationSupportsImageWithMaxCount` (an integer) to the `NSExtensionActivationRule` dictionary next to the text and web URL keys; the sheet then shows for a share that has any one of them.
- Load text and web links first, then images. A file URL conforms to `public.url`, so a loader that turns any `URL` into text sends a photo's file path: skip `url.isFileURL` there.
- Load the image with `loadFileRepresentation(forTypeIdentifier:)`, using the first registered type that conforms to `UTType.image` (keeps HEIC, JPEG, PNG as they are). The file is deleted once the handler returns: check its size there, and map it (`Data(contentsOf:options: .alwaysMapped)`) rather than read it into memory. Fall back to `loadItem`, which can give a `URL`, `Data` or `UIImage`.
- Decode with ImageIO, not `UIImage`: `CGImageSourceCopyPropertiesAtIndex` reads the size and EXIF orientation from the header, and `CGImageSourceCreateThumbnailAtIndex` with `kCGImageSourceCreateThumbnailFromImageAlways`, `kCGImageSourceCreateThumbnailWithTransform` and `kCGImageSourceThumbnailMaxPixelSize` draws it upright at the size asked, without decoding the full image first. Writing the `CGImage` with `CGImageDestination` keeps no metadata (location included).
- Memory: a drawn image takes 4 bytes a pixel, so a 24 MP photo is about 96 MB, close to the extension's limit on its own. Cap the pixels drawn at once (12 MP is about 48 MB), and do not draw a second copy to check for transparent pixels on a large image (`CGImage.alphaInfo` of `.none`/`.noneSkip*` already says opaque).
- Orientation 5 to 8 turns the image a quarter: swap width and height for the size the user sees. A JPEG with orientation other than 1 is best drawn again upright, since not every receiving decoder applies EXIF orientation (not verified per platform).
- Queue before sending, as for text, but mark the file as in flight (for example a `.sending` extension, renamed when the send fails). The app becomes active while the extension still uploads (the user can switch apps with the sheet open), and without the marker it opens the same image to send a second time. Take an in-flight file only after the longest send can take, when iOS ended the extension.
- Uploading a signed URL from Swift: set exactly the headers the signer returned, except `Content-Length`, which `URLSession.upload(for:from:)` sets from the body.

## Testing

- The simulator honours both entitlements with a personal (free) team: Xcode writes "simulated" entitlements (`*-Simulated.xcent` in DerivedData). Checked: the App Group container and its `UserDefaults`, and Keychain items in the shared group.
- Swift unit tests: `xcodebuild test -workspace ios/Runner.xcworkspace -scheme Runner -destination 'id=<simulator id>' -only-testing:RunnerTests`. The console shows no test-case lines: read `xcrun xcresulttool get test-results tests --path <bundle>.xcresult`.
- `xcrun swift-format lint <files>` is in Xcode; no install needed.
- A small test app built with the iOS 27 SDK and no `UIApplicationSceneManifest` crashes at launch (`EXC_BREAKPOINT` in `_UIApplicationEvaluateRuntimeIssueForNoSceneLifecycleAdoption`, checked 2026-11-19). Give it a scene delegate.
- Driving SpringBoard from XCUITest (checked 2026-11-19, Xcode 27.1, iOS 27 simulator), with no mouse helper: `XCUIApplication(bundleIdentifier: "com.apple.springboard")`. The permission prompt is `springboard.alerts.firstMatch`; tap its last button. The banner has the identifier `NotificationShortLookView`, but its element type changed: query `descendants(matching: .any)["NotificationShortLookView"].firstMatch`, not `otherElements[...]` (it was `BannerNotification` in a later run on the same setup); `press(forDuration: 1.5)` expands it, and a content extension's buttons show in the SpringBoard tree by their title. Have the test write a marker file in `/tmp` when it waits for the push, and push from the host when it appears.
- `xcrun simctl push <device> <bundle id> <file>.apns` (with a `"Simulator Target Bundle"` key) shows the alert, but never runs a Notification Service extension, even with `mutable-content: 1`: the request is added through CoreSimulatorBridge, not APNs. It fails with UNErrorDomain 2003 "Source is not authorized" until notifications are allowed for the app (Settings, Apps, <app>, Notifications). Test the extension's logic with unit tests on the shared Swift files, and the extension itself with a real push.
- Tapping in the simulator from a script, with no idb or other tool installed (checked 2026-11-08, macOS 26.6, Xcode 27.1, iOS 27 simulator): `simctl` has no tap, and System Events `click at` returns `missing value` without reaching the device screen. A real mouse event works: a few lines of Swift posting `CGEvent` `leftMouseDown` then `leftMouseUp` at a screen point to `.cghidEventTap` (build it with `swiftc`; the terminal needs Accessibility access, the same access that lets System Events read the window). Get the window with `tell application "System Events" to tell process "Simulator" to get {name, position, size} of every window`, raise it with `perform action "AXRaise" of (first window whose name starts with "<device name>")`, take `screencapture -x -R<x>,<y>,<w>,<h>`, and map image pixels back to points (the image is 2x on a Retina screen). This drives a custom keyboard too: focus a text field, then tap the globe key until the keyboard shows.
- With that mouse helper (checked 2026-11-08, same setup): a long press needs the button held about 1.5 s between down and up; 0.9 s still counts as a tap. `xcrun simctl pbcopy <device>` returned without error but did not change the simulator's clipboard (on 2026-11-19 it did, but the Simulator's pasteboard sync can put the Mac's clipboard back); `simctl pbpaste` reads text only (empty for an image, while `simctl pbinfo` lists the image type). Both `pbpaste` and `pbinfo` can hang: run them with a timeout.
- Typing into the simulator from a script (checked 2026-11-08, same setup): neither System Events `keystroke` nor posted `CGEvent` key events (unicode string or key codes, with "Connect Hardware Keyboard" on) reached a text field; only menu shortcuts reached the Simulator app. With the hardware keyboard off (Cmd+Shift+K), tapping the keys of the on-screen keyboard with the mouse helper works. Avoid pasting from the Mac clipboard when a clipboard sync app runs there: it may sync a password.
- Reading a Postgres `timestamptz` from REST in Swift: Postgres sends up to six fraction digits and drops the fraction when it is zero (`10:00:00+00:00`). An `ISO8601DateFormatter` with `.withFractionalSeconds` reads six digits (cut to milliseconds, as Dart's `millisecondsSinceEpoch`) but returns nil for a time without a fraction, and the default one returns nil for a time with one. Read the fraction apart, or try both formatters (checked 2026-11-08 with a Swift script on macOS 26.6; not checked on iOS itself).
- FCM registers an iOS simulator token without an APNs key, but refuses every send to it with 401 "Invalid APNs credential" (`THIRD_PARTY_AUTH_ERROR`). Upload the APNs `.p8` key in Firebase (Project settings, Cloud Messaging) first; that key needs the paid Apple Developer Program.

## Not verified yet

- On a device: App Groups and shared Keychain groups need the paid Apple Developer Program; a personal team cannot sign them for a device (from Apple's capability list, not tried).
- The Share sheet itself, end to end, was not driven from a script.
- A Notification Service extension opening a real APNs push, on the simulator or a device, and reading the Keychain while the phone is locked after the first unlock.

## App Intents run on a locked phone

- An `AppIntent` runs while the phone is locked unless it says otherwise: Apple's docs give `authenticationPolicy` a default of `.alwaysAllowed`. An App Shortcut with a Siri phrase can then read or send private data from a locked phone (after the first unlock).
- For an intent that returns or sends user data, set:

```swift
static let authenticationPolicy: IntentAuthenticationPolicy = .requiresAuthentication
```

- An intent with `openAppWhenRun = true` opens the app, which needs an unlock anyway.
- Checked on 2026-11-21: it compiles with a simulator build (Xcode, iOS 27 SDK). Not verified on a device: that Siri asks for the unlock on a locked phone.
