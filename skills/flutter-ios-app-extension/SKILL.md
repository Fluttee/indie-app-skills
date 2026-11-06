---
name: flutter-ios-app-extension
description: Add an iOS app extension (Share, Notification Service, widget) to a Flutter app, share the Keychain and an App Group with it, and use the app's signed-in session from Swift without breaking the app's own session. Use when a Flutter iOS app needs native code that runs without the app.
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
- Shared Swift files (a `Shared/` group) go into the extension's Sources and the RunnerTests Sources, so they are unit tested without a test target for the extension.

## Keychain and App Group

- Keychain: give the app and the extension one `keychain-access-groups` entry, `$(AppIdentifierPrefix)<bundle id>.shared`. With it listed first, iOS saves every new item there, so flutter_secure_storage needs no change. Items saved before stay in the app's own group: not readable by the extension.
- Reading a flutter_secure_storage item from Swift: `kSecClassGenericPassword`, service `flutter_secure_storage_service` (its default), account = the Dart key, value UTF-8. Check on the simulator: `~/Library/Developer/CoreSimulator/Devices/<id>/data/Library/Keychains/keychain-2-debug.db`, table `genp`, column `agrp` (names are encrypted, the group is not).
- App Group: one project build setting, e.g. `APP_GROUP_ID = group.<bundle id>`, used in both entitlements (`com.apple.security.application-groups`) and as an Info.plist key (`AppGroupId = $(APP_GROUP_ID)`), so Swift reads it from `Bundle.main` instead of a hard-coded string.
- A plugin's Swift package is a separate module: it cannot use the app's `Shared/` files. Keep the few names it shares with the extension (folder, defaults key) as constants on both sides with a comment pointing at each other.
- Hand the extension what only Dart knows (server URL, key names) through a plugin method that writes App Group `UserDefaults` at each app start.
- A queue between extension and app: one file per item in the App Group container, named `<millis>-<uuid>.txt`, written `.atomic` with `.completeFileProtectionUntilFirstUserAuthentication`, folder excluded from backup. The app reads only `.txt` files (atomic writes rename at the end), sorted by name, and deletes a file only after reading it. Write the file before a network send and delete it on success, so an extension iOS ends mid-send still has its work done by the app; the cost is a rare duplicate when the reply is lost.

## Testing

- The simulator honours both entitlements with a personal (free) team: Xcode writes "simulated" entitlements (`*-Simulated.xcent` in DerivedData). Checked: the App Group container and its `UserDefaults`, and Keychain items in the shared group.
- Swift unit tests: `xcodebuild test -workspace ios/Runner.xcworkspace -scheme Runner -destination 'id=<simulator id>' -only-testing:RunnerTests`. The console shows no test-case lines: read `xcrun xcresulttool get test-results tests --path <bundle>.xcresult`.
- `xcrun swift-format lint <files>` is in Xcode; no install needed.

## Not verified yet

- On a device: App Groups and shared Keychain groups need the paid Apple Developer Program; a personal team cannot sign them for a device (from Apple's capability list, not tried).
- The Share sheet itself, end to end, was not driven from a script.
