---
name: iphone-duo-support
description: Check and fix a Flutter or React Native (Expo) app on the iPhone Duo, Apple's book foldable (iOS 27+), with a 466x678 cover screen and a 669x951 inner screen. Covers the poses with their sizes and asymmetric safe areas, the 84 pt system column, which orientation the app controls and which iOS controls, measuring the window instead of the screen, layouts that overflow or slide under the column after folding or rotating, images that all flash to loading on fold (looks like a reload), Apple's guidance for the open book (pages around the hinge, list and detail), store screenshots, and driving the Duo simulator in Device Hub (including when it hangs). Use when a user asks "does the app support the iPhone Duo (or "dou") / should we build a UI for it", reports "the app reloads when I fold it", "the app is sideways or stays portrait when I open the phone", "the camera / clock column covers the content", "the button is shorter than the cards", "the right side is empty", sees "UISceneErrorDomain Code=101 The current windowing mode does not allow for programmatic changes to interface orientation", wants a two-page layout on the open phone, or asks how to fold the simulator.
---

# iPhone Duo support

The iPhone Duo has two screens: a phone-sized cover screen and an inner screen that opens like a book. Folding, unfolding and rotating change the window while the app keeps running. Most bugs come from that: code that reads the size once, caches something by it, reads the screen instead of the window, pads only the top and bottom, or locks the orientation.

On the inner screen iOS takes part of the orientation decision. Some of what looks wrong there is the system, not the app. Tell those apart before fixing anything.

This skill is project-agnostic. The numbers were measured on the iOS 27.1 simulator (Xcode 27.1, device type `iPhone Duo`, `iPhone19,4`) with Flutter 3.47 and Expo/React Native. Recheck them on a new iOS version, a new framework version or a real device. File, widget and component names are placeholders.

## Activation triggers

- "Does the app support the iPhone Duo?", "Should we build a UI for it?" (users also type "dou").
- "The app reloads when I fold or unfold the phone."
- "The app is sideways / stays portrait when I open the phone."
- "When I open the phone held landscape, the app comes up portrait."
- "The camera, clock and Wi-Fi column covers the content", "the button is shorter than the cards", "the tab bar sits off to one side", "the right side is empty".
- The log `Failed to change device orientation: Error Domain=UISceneErrorDomain Code=101`.
- "Make the open phone show list and detail side by side."
- "Does App Store Connect need iPhone Duo screenshots?"
- "How do I fold the simulator?", "Device Hub hangs".

Not for: Android foldables alone (they share the layout points, but Android rotates with the sensor and has its own fold APIs), or iPad-only multitasking.

## The device

| Pose | Window (pt) | Safe area top / right / bottom / left | Orientation mode |
|---|---|---|---|
| Shut, upright (cover) | 466 x 678 | 0 / **84** / 34 / 0 | `dynamic` |
| Shut, on its side | 678 x 466 | 0 / 0 / 34 / **84** | `dynamic` |
| Open as a book (how it is held) | 951 x 669 | 0 / **84** / 34 / 0 | `alwaysAll` |
| Open, upright | 669 x 951 | **82** / 0 / 34 / 0 | `alwaysAll` |
| Partially open | as open | as open | `alwaysAll` |

- **System column (84 pt).** Where the status bar would be: trailing when shut upright and open as a book, leading when shut on its side. On the cover the camera takes the top of it, and the time and one round status glyph (about 42 pt) start near y = 86. Open as a book they start near y = 28. Shut on its side the column shows no status at all. Only open upright has a normal top band (82 pt). Insets are asymmetric: never compute `left * 2`.
- **Content width.** The cover is 382 pt wide after the column (466 - 84) and only 678 pt tall. With 16 pt margins about 350 pt is left for content. Keep first-screen content compact.
- **Inner panel.** Natively landscape (`nativeOrientation 270`): the book pose is the default way to hold it. Every iPhone app gets the open screen, whatever "supports tablet" says.
- **Points are not pixels / 3.** Apple's specs: cover 5.4", 1398 x 2034 px, 460 ppi (exactly 3x of 466 x 678). Inner 7.6", 1878 x 2670 px, 430 ppi, while the simulator renders it at 2007 x 2853 (3x of 669 x 951) and scales down, like the Plus iPhones. Dividing the panel pixels by 3 gives a wrong 626 x 890, which blog posts repeated. Use measured points.
- **Corners.** Cover: 8 pt at the hinge side, 59 pt on the other side. Inner: 55 pt.
- **Hinge.** Vertical in the middle of the book pose (x = 475.5 of 951). Apple reserves a folding region only while partially folded, and an app cannot tell partially folded from fully open. Nothing is drawn at the fold. Flutter (3.47) exposes no `ReservedRegion` and `MediaQuery.displayFeatures` is empty in every pose. React Native has no binding either.
- **Native bars (SwiftUI).** The tab bar becomes a vertical icon-only capsule (49 x 163 pt) inside the system column, about 22 pt above the bottom. Open upright, it is a floating horizontal capsule (about 275 x 63, 20 pt above the bottom). The navigation bar stays at the top in every pose (large title 34 pt, 28 pt inline on the book), although Apple's guidance describes a vertical toolbar. No home indicator was drawn, though the bottom inset is 34.
- **Size classes.** Cover: compact x regular (portrait), compact x compact (landscape). Open: regular x regular.
- **Breakpoints.** Shortest side: cover 466, open 669. A "tablet = shortest side >= 600" rule treats the cover as a phone and the open screen as a tablet. Ratio: both screens are squarer (1.42 to 1.46) than phones (16:9 = 1.78 or longer). An open window with a long side under 1000 pt is a foldable. Every iPad is 1024 or more on its long side.

Cross-check for the numbers: `docs/reference/iphone-duo.md` in the GitHub repo `BiAksoy/recital`, and the device type files in Xcode ([references/simulator.md](references/simulator.md#device-numbers)). Apple's guidance and page geometry: [references/design.md](references/design.md).

## Orientation: what the app controls

Read this before touching orientation code.

1. **Cover screen (`dynamic`).** The app's supported orientations apply as on any iPhone.
2. **Inner screen (`alwaysAll` in the UIKit log).**
   - Programmatic changes are refused: `UISceneErrorDomain Code=101 "The current windowing mode does not allow for programmatic changes to interface orientation."` Flutter's engine logs it (`FlutterViewController.mm`, `requestGeometryUpdateForWindowScenes`) whenever `SystemChrome.setPreferredOrientations` runs there, so only an engine change could hide it. It is **harmless**: the new mask is still saved (`Scene updated orientation preferences: ( Pu ) -> ( Pu Ll Lr )`). Do not try to silence it.
   - On unfold, SpringBoard sets the orientation (`Did set interfaceOrientation[1]`), and about 1.5 s later moves the whole system (status bar too) to portrait, even when the phone is held landscape. The app cannot change that. Treat it as system behavior, not an app bug, unless a native app (Settings, Safari) or a real device behaves differently. That comparison has not been done yet.
   - The declared mask decides rotation there. An app whose iPhone `Info.plist` and runtime lock both said portrait stayed 669 x 951 through five rotations and was drawn sideways when held as a book. The same app, with the scene delegate mask of option B (`.allButUpsideDown` on the inner screen), turned to 951 x 669 after one rotation (iOS 27.1 simulator, 2026-11-06). So iOS does not ignore the app's orientation on the inner screen: allow landscape there if it should rotate.
3. **Measure the window, not the screen.** On the inner screen, `UIScreen` and Flutter's `FlutterView.display.size` still reported the cover screen (466 x 678). A lock based on the display stayed locked when open. Use the window: `UIWindow.bounds`, Flutter `view.physicalSize / devicePixelRatio` or `MediaQuery.sizeOf`, React Native `useWindowDimensions`. A window rule must still exempt tablets (iPad idiom, or Android shortest side >= 600 dp), or a narrow split-screen window locks to portrait.
4. **Unlocking does not rotate.** On iOS 16+ a wider mask only rotates when the current orientation is no longer allowed. "Lock portrait first, unlock when the screen turns out large" leaves the app portrait until the phone moves again. Decide the mask before the first frame, from the window.
5. **Metrics can arrive out of step.** Right after unfolding, one sample read the new insets with the old size (466 x 678 with top 82). Lay out from the latest values and do not act on a single sample.
6. **Closing while landscape** on the simulator can draw the closed device upside down with no rotation event, so the app keeps landscape. A real device sends one as soon as the phone moves.

Two ways to apply a phone portrait lock that leaves the Duo free:

| Option | How | Trade-off |
|---|---|---|
| A. Runtime rule (Dart or JS) | `Info.plist` lists every orientation. At startup and on every metrics change, allow all when the window is squarer than a phone (`longest / shortest < 1.7`) or tablet sized (`shortest >= 600`), else portrait. Call the platform only when the result changes | One place for iOS and Android. A phone held sideways may show a landscape frame at launch. With the ratio rule the cover screen rotates too (confirm with the user) |
| B. Native, iOS | `Info.plist` lists portrait only for iPhone. The scene delegate's `supportedInterfaceOrientations(for:)` (iOS 27) returns `.all` on iPad, `.allButUpsideDown` when the scene's shortest side is 600 or more, else `.portrait`. Keep a runtime rule for Android only | No landscape flash on phones at launch. The cover stays portrait. iOS-only code. Needs the UIScene lifecycle. Verified on the Duo simulator, see below |

Option B, checked on the iOS 27.1 simulator with Xcode 27.1 (2026-11-06):

- The scene method replaces the `Info.plist` orientations for that scene, so landscape does not need to be added to the iPhone list.
- `application(_:supportedInterfaceOrientationsFor:)` in the AppDelegate is deprecated in the iOS 27 SDK (`ios(6.0, 27.0)`). Use the scene method. Whether iOS 27 still calls the old one was not tested.
- Poses seen: open upright 669 x 951 portrait, open as a book 951 x 669, shut while turned 466 x 678 portrait (the cover kept portrait), opened again while turned 951 x 669.
- Regular iPhone, same build: iPhone 17 on iOS 27.0 (scene method) and on iOS 26.5 (`Info.plist` only) both stayed 402 x 874 portrait when the device was turned.
- Before iOS 27 the `Info.plist` list applies all the time. That is fine for the Duo, which needs iOS 27.

Android 16 ignores the orientation lock for apps targeting SDK 36 on screens with a shortest side of 600 dp or more, so Android tablets rotate either way.

Code: [references/flutter.md](references/flutter.md#orientation), [references/react-native.md](references/react-native.md#orientation).

## Layout bugs to look for

Each of these showed up in a real app. Search for all of them, then check each in every pose.

| Symptom | Usual cause | Fix |
|---|---|---|
| Content under the camera / clock column on the cover | Only top and bottom safe area applied, or the side safe area dropped by custom padding | Add the side insets to the page padding. Drawn tab bars keep their tabs out of the column. Full-window modals, overlays (onboarding, coach marks) and side menus pad it too |
| Mixed widths on the cover: a button narrower than the cards above it, a tab bar off to one side | Some widgets sit in a `SafeArea` (pushed in by 84), others use a padding helper that ignores side insets | Make the helper add the side insets, so every block lines up. Use the inset that is 0 inside a `SafeArea`, so nothing is counted twice |
| A max-width floating tab bar or bottom button off center on the open book, about 42 pt toward the side away from the column | The bar sits in a `SafeArea` and then centers, so it centers beside the 84 pt column, while page content centers on the whole window | `SafeArea` for the bottom only. Pad the sides with the page helper's rule and the bar's max width. See [references/flutter.md](references/flutter.md#floating-bars-with-a-max-width) |
| Floating action button or a Skip button in the column, or over iOS's own vertical tab capsule | `end: spacing` or a constant padding without the side inset | `end: spacing + (rtl ? insets.left : insets.right)`. Check on the simulator, where iOS draws the capsule |
| Content cut on the right, or a grid too wide | Width from the screen or window (`MediaQuery.size.width`, `useWindowDimensions().width`), which includes the 84 pt column and any side menu | Size from the room the widget gets: `LayoutBuilder` / `onLayout`, or the window width minus side insets |
| Full-width rows on the open book: a chat composer, an edge-to-edge list, a bottom bar running across the hinge and into the column | The component ignores side insets and the page structure | Pad by the side insets. In a two-page layout keep the row inside one page |
| A centered header title on the fold | A drawn header centers its title across the whole window | Put the title on the leading page on the book. iOS's own header still centers it |
| Overflow after fold, unfold or rotate (up to about 200 px), fine after a restart | A measured size (section height, item extent) cached by a key without the width | Add the width to the cache key, or clear the cache when the width changes |
| Bottom tab bar drawn over the side menu after rotating back | A flag reset on every size change while the side menu sends its "open" event only once | Reset the flag only when the layout mode really switches |
| "The app reloads" on fold: every image shows its placeholder for a second or more, then loads again | Image decode size follows the layout width, so a new width is a new cache key and the image goes back to loading. Or the image fades in again on every mount. The same happens on any width change: iPad Split View, desktop window resize | Keep the old image until the new decode is ready (Flutter `gaplessPlayback: true`). Draw an already loaded image at once, no fade |
| A pager or carousel shows half a page after fold | The scroll offset kept its pixels while the page width changed | Scroll back to the current page when the width changes |
| App portrait and sideways when open | Portrait-only `Info.plist` on iPhone, a lock measured on the screen, or lock-then-unlock | See Orientation |
| Column looks empty, "a blank strip" | Safe area respected, nothing placed there. Correct | Leave it. A drawn horizontal tab bar is fine (most apps do this). Build a vertical rail only if the user asks |

Before calling something a reload, check the logs for a new app start or the first page's init. In the observed case the app kept its state, scroll and pushed pages, and only the images flashed.

## Workflow

### 1. Decide the scope with the user

- **Check and fix** (default): make every pose correct, no new layout. Enough for most apps: the device is expensive and has few users at launch.
- **Design for the open book**: list and detail on two pages, grids that reflow. A design project per screen. Follow [references/design.md](references/design.md) and ask before starting.

Fix only what is visibly wrong. Do not apply guideline rules literally when they cost visible space: show before and after screenshots at Duo size first.

### 2. Map the project

- How the app decides phone or tablet layout (shortest side, width breakpoint, diagonal, landscape check).
- Every orientation call, `UISupportedInterfaceOrientations` (and `~ipad`) in `Info.plist`, any `supportedInterfaceOrientationsFor` in the AppDelegate or `supportedInterfaceOrientations(for:)` in the scene delegate, Expo's `orientation` in the app config.
- Where the app reads the screen or display size instead of the window.
- Safe area handling: which pages use only top and bottom, custom page padding helpers, which widgets sit inside a `SafeArea` and which do not, floating buttons, drawn tab bars, full-window modals and overlays.
- Caches keyed by layout or size: measured heights, image decode sizes, image fade-in.
- Handlers on size or dependency changes that reset state.

If the app has none of these patterns, say so: the check can be short.

### 3. Test every pose

On the Duo simulator in Device Hub ([references/simulator.md](references/simulator.md)):

- Shut upright, shut on its side, open upright, open as a book, partially open.
- Transitions: shut to open, open to shut, rotate on each screen, book to upright and back.
- Per state: window size, padding, layout mode, overflow errors, a screenshot of the main pages (home, a list, a detail page, a grid or carousel, a form, onboarding, a modal or side menu).
- For orientation questions, read the UIKit and SpringBoard orientation logs before guessing.

Write the results as a table (pose, size, safe area, layout mode, issues). It doubles as the report.

### 4. Separate system behavior from app bugs

- The orientation mode in the logs says who decides.
- Repeat a suspicious flow with a native app. Same result means the OS or the simulator.
- A real device beats the simulator for orientation: the sensor sends rotation events the simulator does not.

### 5. Fix, one commit per issue

Keep fixes separate so each can be checked and reverted alone. Add a test that fails on the old code where possible: a widget or component test that changes the width or the side insets, a unit test of the orientation rule.

Phones and tablets must look the same as before. Compare screenshots before and after on a phone and an iPad.

### 6. Write down what is not a bug

Put the inner screen orientation and the error 101 next to the orientation code (a doc comment) and in the PR description, so teammates do not investigate it again. State what was verified and what was not.

## Store

- App Store Connect shows an "iPhone Duo" screenshot tab. It was **not required** to submit (checked 2026-11-05). Upload Duo screenshots only if the app has something to show on the open screen. Its accepted sizes were not checked.
- A wide header image or video (3840 x 1646) shows almost in full on phones. On the Duo in landscape the App Store Connect device preview crops it to about y 325 to 1322. Keep text inside that band.
- A short support answer when asked, adjusted to what was verified: "The app runs on iPhone Duo and adapts its layout when you switch between the cover and the inner screen. Hinge-aware and two-pane layouts are not available yet."

## Tools and packages

Check these before writing custom code:

- Flutter `foldable` (1.0.5, 2026-09, MIT): a plugin for iOS that reads the posture (`closed`, `partiallyOpen`, `fullyOpen`), the hinge angle and the fold and camera regions through a platform channel. Works on the simulator. Runtime only: `isFoldable` is false on web and desktop, and it draws no frame. Not tried in an app yet: read its source before relying on it.
- Microsoft `dual_screen` (Flutter): Surface Duo and Android only, unmaintained since 2023.
- Expo / React Native: iOS's own tab bar (`NativeTabs`) moves into the column by itself. Drawn JS tab bars stay at the bottom.

## Pitfalls

- Reading the screen or display size for a lock or a layout. On the inner screen it reports the cover screen.
- Deriving points from Apple's pixel specs.
- A portrait-only `Info.plist` for iPhone with no runtime or scene delegate rule: the open book shows the app sideways.
- Adding the deprecated AppDelegate orientation method on the iOS 27 SDK. Use the scene delegate method.
- Lock portrait in `main()`, then unlock when the screen is large. iOS does not rotate on unlock.
- Fighting the inner screen orientation on unfold, or trying to silence error 101.
- Applying only top and bottom safe area. The cover's column is on the side.
- `left * 2` or symmetric side padding computed from one inset. Adding `viewPadding` inside a `SafeArea` (counts the inset twice).
- Caching measurements by config only. The width changes at runtime on this device.
- Concluding "the app restarts" from the screen. Check the logs.
- Panes, text or controls straddling the hinge in a two-page layout.
- Checking only at Duo sizes in a browser or a device preview: they draw none of iOS's own bars in the column.
- Trusting simulator orientation after a fold. Compare with a native app, then a real device.
- Taking over the mouse or the simulator while the user uses the machine, or creating or booting a new simulator unasked.

## Approval points

Ask before:
- Changing which devices can rotate (it changes phones and tablets too).
- Starting two-page or list-detail layouts, or a vertical rail (a design project).
- Native AppDelegate or scene delegate code, or adding a fold package.
- Driving Device Hub with clicks, keys or mouse moves, or creating, booting or resetting a simulator.
- Committing, pushing, or opening a PR, unless the user already asked for it.

## Output

1. The pose table with sizes, safe areas, layout mode and issues.
2. For each issue: root cause with file:line, the fix, the test, before and after screenshots.
3. What is system behavior, with the log lines that prove it.
4. What was verified (tests, simulator poses, native app comparison, real device) and what was not.

## Acceptance checks

- [ ] No overflow in any pose or transition.
- [ ] Nothing to read or press sits under the system column, on the cover upright, on its side (column on the left) and open as a book. Blocks on the cover line up.
- [ ] Folding and unfolding keep state, scroll position and pushed pages, and images do not flash to loading.
- [ ] Open as a book shows the app in landscape (the large layout), not portrait drawn sideways, after one rotation at most.
- [ ] The cover screen follows the intended orientation rule.
- [ ] Phones and tablets look and rotate as before, or the change was approved.
- [ ] Known system behavior (inner screen orientation on unfold, error 101) is written next to the code and in the PR, with what was and was not verified.
- [ ] Analyzer or type check clean, existing and new tests pass.
