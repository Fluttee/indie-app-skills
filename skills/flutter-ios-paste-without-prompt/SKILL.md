---
name: flutter-ios-paste-without-prompt
description: Paste in a Flutter iOS app without the system "Allow Paste" prompt, using iOS's own Paste button (UIPasteControl) as a platform view, the system edit menu in text fields, and a link to the app's settings page for "Paste from Other Apps". Use when a Flutter iOS app shows "Allow Paste" on a Paste button, on a clipboard read, or when users ask why the app keeps asking to paste.
---

# Paste without "Allow Paste" in a Flutter iOS app

Checked on 2026-11-08 with Flutter 3.47.7, Xcode 26 and the iOS 27 simulator (iPhone, light and dark). Not checked on a device yet.

## Why the prompt shows

- From iOS 16, a read of the clipboard from code (`Clipboard.getData`, the `pasteboard` plugin, `UIPasteboard.general.string`) shows "Allow Paste" each time another app put the content there. A Flutter `IconButton` that reads the clipboard is "code", so it asks every time.
- No prompt: `UIPasteboard.changeCount`, `hasStrings` and the type checks (`hasImages`, `contains(pasteboardTypes:)`), the system edit menu, and iOS's own Paste button.

## Fixes, in the order to try them

1. **Text fields**: give the field `contextMenuBuilder` that returns `SystemContextMenu.editableText(editableTextState: ...)` when `SystemContextMenu.isSupported(context)`, else `AdaptiveTextSelectionToolbar.editableText`. Paste from that menu asks nothing.
2. **A Paste button**: show `UIPasteControl` (iOS 16+) in a `UiKitView` instead of a Flutter button. A tap on it pastes with no prompt. Checked working inside a modal bottom sheet, including a tap near the edge of a 48 pt box. See "Building the button".
3. **Reads that must stay in code** (send what is on the clipboard, watch it): offer a row that opens the app's page in Settings (`launchUrl(Uri.parse('app-settings:'), mode: LaunchMode.externalApplication)`, no `LSApplicationQueriesSchemes` needed), where "Paste from Other Apps" set to Allow stops the prompt. Show it on iOS 16+ only.

## Building the button

- Native, in the Runner target (add the Swift file to `project.pbxproj` when the project lists files):
  - A `FlutterPlatformViewFactory` registered with `registrar(forPlugin:)?.register(factory, withId: "<viewType>")`. With the implicit engine (`FlutterImplicitEngineDelegate`) the registrar comes from `engineBridge.pluginRegistry`.
  - The view's root is a `UIView` subclass that is the control's `target`. Set its `pasteConfiguration`: `UIPasteConfiguration(forAccepting: NSString.self)`, then `addTypeIdentifiers(forAccepting: NSURL.self)` (a link copied alone) and `UIImage.self` if images are taken. Override `paste(itemProviders:)`, load the items, and send them to Dart on a channel named with the view id (`"<viewType>/<viewId>"`). Hop to the main actor before `invokeMethod`: item provider callbacks run on a background queue.
  - `UIPasteControl.Configuration`: `displayMode = .iconOnly` to sit in a row of icon buttons, `cornerStyle`, and `baseForegroundColor` / `baseBackgroundColor` from Dart (ARGB ints in `creationParams`). Pin the control to the root's edges with constraints; it then fills the Flutter box.
  - A channel method `isSupported` answering `#available(iOS 16.0, *)`, so Dart keeps its own button on iOS 15.
- Dart: a `StatefulWidget` with `UiKitView(viewType:, creationParams:, creationParamsCodec: StandardMessageCodec(), onPlatformViewCreated:)` in a fixed-size box. Set the per-view channel's handler in `onPlatformViewCreated`, clear it in `dispose`. Key the view on its colors: iOS takes them once, at creation.
- The control cannot be disabled from Flutter. When the screen is busy, keep the pasted value and apply it once done instead of dropping the tap.
- Text first, as most apps paste: skip text that is only whitespace, so it does not hide an image. Hand PNG or JPEG bytes over as they are; turn another image type (HEIC) into PNG with `UIImage(data:)?.pngData()`, as the `pasteboard` plugin does.

## What iOS does around it (iOS 27 simulator, 2026-11-08)

- iOS greys the control out while nothing it accepts is on the clipboard, and turns it on once something is copied.
- After a paste through the control, a read from code of that same content did not prompt.
- "Paste from Other Apps" is missing from the app's page in Settings until the app has read the clipboard from code once; then it shows as "Ask". A link to Settings before that finds no such row.
- On the simulator a read from code of another app's copy showed no prompt at all: the read failed ("Operation not authorized", `pasted` logs "Error returned while setting TCC value to 'limited'"). Check the prompt itself on a device.

## Testing

- Widget tests: mock `SystemChannels.platform_views` (take the view id from the `create` call's `id`), then send `paste` on `"<viewType>/<id>"` with `TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger.handlePlatformMessage`. Override the "supported" provider rather than calling the channel.
- On the simulator, `xcrun simctl pbcopy` does not change the clipboard (see `flutter-ios-app-extension`). Copy from another app instead: open a page in Safari with `xcrun simctl openurl`, long-press a word, tap Copy.
