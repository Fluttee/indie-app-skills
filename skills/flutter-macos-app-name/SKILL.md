---
name: flutter-macos-app-name
description: Give a Flutter macOS app a readable name (in the menu bar, Dock, Finder, About and the .app file) instead of the Dart package name like my_app. Covers PRODUCT_NAME in AppInfo.xcconfig, the Xcode project and scheme entries that must follow it, and how to build-check the result when `flutter build macos` stops on signing. Also covers a window title that must differ from the app name. Use when the macOS menu shows a snake_case name, when renaming the macOS app, or when a window title set in Swift is ignored.
---

# Flutter macOS app name

Checked 2026-11-09 with Flutter 3.47.7 and Xcode on macOS 26: a Debug build produced `<App Name>.app` with `CFBundleName` and `CFBundleExecutable` set to the new name.

## Activation triggers

- The app menu (next to the Apple menu), Quit item, About box or Dock show `my_app`.
- "Rename the macOS app", "the .app file is called my_app.app".

## Change

The template sets the name once, from the package name. Change it in every place that names the built product:

1. `macos/Runner/Configs/AppInfo.xcconfig`: `PRODUCT_NAME = <App Name>` (spaces are fine, no quotes). `Info.plist` reads it as `CFBundleName = $(PRODUCT_NAME)`. `MainMenu.xib` writes the menu items as `APP_NAME` ("Quit APP_NAME"); leave them, the menu is expected to show the bundle name (not checked by launching the build).
2. `macos/Runner.xcodeproj/project.pbxproj`:
   - the product file reference: `/* <App Name>.app */` and `path = "<App Name>.app";` (quoted because of the space), with the same comment where it is listed under Products and in `productReference`;
   - every `TEST_HOST` (Debug, Release, Profile of RunnerTests): `"$(BUILT_PRODUCTS_DIR)/<App Name>.app/$(BUNDLE_EXECUTABLE_FOLDER_PATH)/<App Name>"`. A stale one breaks the macOS unit test target, not the app.
3. `macos/Runner.xcodeproj/xcshareddata/xcschemes/Runner.xcscheme`: every `BuildableName = "<App Name>.app"`.

The bundle id (`PRODUCT_BUNDLE_IDENTIFIER`) stays as is: renaming the product does not move Keychain items, preferences or the sandbox container.

## A window title that differs from the app name

A title set in `MainFlutterWindow.awakeFromNib` does not stay: `FlutterAppDelegate.applicationWillFinishLaunching` sets the window title to the app name after it. Change it in `AppDelegate.swift`, after `super`:

```swift
override func applicationWillFinishLaunching(_ notification: Notification) {
  super.applicationWillFinishLaunching(notification)
  mainFlutterWindow?.title += " - <website>"
}
```

Seen and fixed with Flutter 3.50.1 (2026-12-16), checked on the running release app. `MaterialApp.title` did not change the window title on macOS.

## Check

- `rg -n "<old_name>\.app|PRODUCT_NAME" macos` finds nothing old.
- Build. When `flutter build macos` stops with "No profiles for '<bundle id>'... pass -allowProvisioningUpdates", build with Xcode instead:
  ```sh
  cd macos && xcodebuild -workspace Runner.xcworkspace -scheme Runner \
    -configuration Debug -allowProvisioningUpdates -derivedDataPath ../build/macos build
  /usr/libexec/PlistBuddy -c "Print CFBundleName" -c "Print CFBundleExecutable" \
    "../build/macos/Build/Products/Debug/<App Name>.app/Contents/Info.plist"
  ```
- The old `<old_name>.app` stays in the build folder until a clean; it is not rebuilt.

## Not verified yet

- The menu text at runtime (launch the app and look at the app menu, About and Quit).
- A Release archive and notarization with a name that has a space.
- Scripts or CI steps that hard-code the old `.app` path (search for them).
