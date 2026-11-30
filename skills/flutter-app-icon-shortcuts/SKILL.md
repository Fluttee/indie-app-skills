---
name: flutter-app-icon-shortcuts
description: Add app icon shortcuts (long press on the app icon, iOS Home Screen quick actions and Android launcher shortcuts) to a Flutter app with the quick_actions package, routed to in-app screens. Use when asked to open a screen quickly from the app icon, add "quick actions", "app shortcuts" or "3D Touch" items, or when an existing shortcut does nothing on a cold start.
---

# App icon shortcuts in Flutter

Long press on the app icon shows a few items that open a screen directly. Use the official `quick_actions` package; no native code is needed.

Checked 2026-11-28 with `quick_actions` 1.1.1 (`quick_actions_ios` 1.2.5, `quick_actions_android` 1.0.34) and Flutter 3.50.1. Verified by hand: iOS simulator (iOS 27, UIScene app) warm and cold start from static `Info.plist` items, and Android 13 on a real phone (warm and cold start, three dynamic shortcuts).

## Setup

1. `quick_actions: ^1.1.1` in `pubspec.yaml`.
2. **iOS: list the items statically in `Info.plist`**, not with `setShortcutItems`:
   - Static items show right after install, before the first launch.
   - Static items can use SF Symbols (`UIApplicationShortcutItemIconSymbolName`). Dynamic items from the plugin take only a template image name from the asset catalog (`UIApplicationShortcutIcon(templateImageName:)`).
   - The plugin sees only `shortcutItem.type`, so static and dynamic items reach the Dart handler the same way.
   - Pick symbols that exist on the deployment target (e.g. `checklist` is iOS 15+, `list.clipboard` iOS 16+). A missing symbol shows a blank icon.
   ```xml
   <key>UIApplicationShortcutItems</key>
   <array>
     <dict>
       <key>UIApplicationShortcutItemIconSymbolName</key><string>book</string>
       <key>UIApplicationShortcutItemTitle</key><string><Title></string>
       <key>UIApplicationShortcutItemType</key><string><type></string>
     </dict>
   </array>
   ```
3. **Android: add them at launch** with `setShortcutItems`. The `icon` is a drawable name. They show only after the app has run once.
4. In Dart, map each type to a route and send it through the same handler as notification taps or deep links (allowlist, and a queue until the router and first page exist):
   ```dart
   await const QuickActions().initialize((type) {
     final route = routes[type];
     if (route != null) open(route);
   });
   if (defaultTargetPlatform == TargetPlatform.android) {
     await const QuickActions().setShortcutItems(androidItems);
   }
   ```
   Call it once at startup, after the router is attached. Wrap it in try/catch and only log, since shortcuts are best effort. Skip it on web and desktop.

## Gotchas

- **UIScene apps**: `quick_actions_ios` 1.2.4+ registers as a `FlutterSceneLifeCycleDelegate`. A `SceneDelegate` subclass of `FlutterSceneDelegate` needs no change, as long as its overrides call `super` (e.g. `sceneDidBecomeActive`). Verified on the simulator.
- **iOS cold start**: the plugin stores the launch shortcut in `scene(_:willConnectTo:)` and pushes it to Dart on `sceneDidBecomeActive`. Dart `initialize` only sets the handler, so delivery relies on the platform channel buffering the message until the handler exists. This worked on the simulator, still test a cold start (kill the app, then tap a shortcut) after changing startup code.
- **Android cold start can deliver the same shortcut twice**: once when the plugin attaches to the activity, and again when `initialize` asks for the launch action. Drop the same type within a window. 2 seconds was enough on one Android 13 phone, but on a slower one (Galaxy A series, Android 13, debug build, 2026-11-30) the second came 2.3 seconds later: use 5 seconds. Also guard at the route: do not push a screen that is already on top (with `go_router`, compare `router.state.fullPath`). That second guard kept the screen single when the first one missed.
- **Titles in the app's language** (Android dynamic items): set them from a widget under `MaterialApp` (in its `builder`), in `didChangeDependencies`, keyed on `AppLocalizations.of(context).localeName`, so they change with an in-app language switch without calling the plugin on every rebuild. Verified on a phone 2026-11-30.
- **Open over the current screen**: `push` the target so Back returns to where the user was; `go` for a tab root. Signed out, the router's redirect sends the user to sign-in and the shortcut is not remembered after it: say so, or queue it.
- **A shared handler shares its guards**. A rule like "a notification tap must not leave the current session" also swallows shortcut taps: the app comes forward but stays on the old screen, which looks like a broken shortcut (seen on iOS, 2026-11-28). A shortcut is a deliberate choice, so guard only screens where leaving loses work (e.g. a timed exam) and let screens that already saved their state go. Also keep the user on an onboarding step: if a redirect sends unfinished onboarding back to its first page, a tap there would start it over. Covered by router unit tests. The fixed build is not yet checked on a device.
- **Android release builds shrink resources**. The plugin looks icons up by name (`getIdentifier`), so the shrinker removes them. Keep them in `res/raw/<name>_keep.xml`:
  ```xml
  <resources xmlns:tools="http://schemas.android.com/tools"
      tools:keep="@drawable/ic_shortcut_a,@drawable/ic_shortcut_b"
      tools:discard="@raw/<name>_keep" />
  ```
  `tools:keep` takes `*` wildcards (`@drawable/ic_shortcut_*`), which saves editing the list for each new shortcut. **Not yet checked in a release build.**
- Unit test the adapter with a class that `implements QuickActions` (keep the handler, record `setShortcutItems`) and an injected clock for the repeat window.
- Android shortcut icon: a 48dp vector with a filled circle and a 24dp stroke mark centred on it (`translateX/Y = 12`) works on all launchers. Check one launcher that masks icons.
- iOS adds its own items to the menu (Edit Home Screen, Share App, Remove App). Keep to two or three app items that people open directly.
- Add a unit test that parses `Info.plist` and checks its types and titles match the Android list. Otherwise a renamed type drifts silently and the handler ignores it.

## Testing on Android without the launcher

- Check the shortcuts were added: `adb shell dumpsys shortcut` and look under the app package (ids show as `***`, count the `ShortcutInfo` entries).
- Fire one the way the launcher does. `quick_actions_android` starts the launch intent with action `RUN` and the extra `some unique action key`:
  ```sh
  adb shell "am start -a android.intent.action.RUN -n <package>/.MainActivity --es 'some unique action key' <type> -f 0x30000000"
  ```
  App running: warm start. After `adb shell am force-stop <package>`: cold start (add `-W` to see `LaunchState: COLD`).
- A debug build cannot install over a store install (signature mismatch): `flutter run` uninstalls the store app first, which wipes its data. Ask before testing on a phone that has the store version.
