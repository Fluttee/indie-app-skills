---
name: flutter-hide-bottom-bar-on-scroll
description: Hide a Flutter screen's bottom buttons while the user scrolls down and bring them back on a small scroll up, at the end of the list or on a tab change, as Facebook does. Covers a list inside a NestedScrollView with tabs, a bar that covers the last items or flickers at the end of the list, users left without buttons on a short list, screen readers, large text, and a banner ad above the buttons. Use when bottom buttons take too much room over a list, or when a bar that hides on scroll flickers or never comes back.
---

# Bottom buttons that hide on scroll in Flutter

Checked 2026-12-26 with Flutter 3.50.4 (widget tests, and an Android 17 phone). Not yet checked on iOS.

## The setup

- Keep a `ValueNotifier<bool> hidden` in the page state and listen to it only around the bar, so scrolling does not rebuild the list.
- `Scaffold(extendBody: true, bottomNavigationBar: bar)`: the bar lies over the list. Slide it with `FractionalTranslation` (offset `(0, 0..1)`), which keeps its layout height, so the list never changes size.
- The Scaffold puts the bar's height in the body's `MediaQuery` bottom padding. Give the list `bottom: gap + MediaQuery.paddingOf(context).bottom`, and put loading and error views in a `SafeArea`.
- Do not shrink the bar's height instead (`AnimatedAlign.heightFactor`, `SizeTransition`), see the first bug below.
- Hide the whole bar, not some of its buttons: one row left still takes the room.
- Wrap the bar in `ExcludeFocus(excluding: hide)`. Use a zero duration when `MediaQuery.disableAnimations` is on.

## When to show and hide

Listen to `ScrollUpdateNotification` and add up `scrollDelta`, starting again when the direction changes. Hide or show past about 12 px, so a shaky finger does nothing.

Always show:

- at the top of the page
- within about 16 px of the end of the list, so the room kept for the bar is already in view. Showing it one bar height earlier still covers the last items if the user stops there
- on a horizontal scroll, which means another tab is opening
- when `MediaQuery.accessibleNavigation` is on (never hide for a screen reader)

## Two bugs to avoid

**A bar that changes the list's height.** When the bar collapses, the list grows by its height; when it returns at the end, the list shrinks but the scroll position stays. The last items end up behind the bar and the user has to scroll a second time (reported by a user on a phone). It can also flicker: hiding moves the end closer, which shows the bar, which moves the end away again. The overlay above has neither problem. Still hide only when more than the bar's height is left, or it leaves just before it returns.

**No way back.** Collapsing an open item can leave a list that no longer scrolls, so no scroll update ever comes. Also listen to `ScrollMetricsNotification` and show the bar when nothing is left to scroll.

## Android: other apps can look like a screen reader

`accessibleNavigation` turns on as soon as any accessibility app reads the screen, not only TalkBack, and usually stays on until the app restarts (`AccessibilityBridge.createAccessibilityNodeInfo`, Flutter 3.50.4). For those users the bar may simply never hide. Nothing is lost, so this is accepted; remember it when someone reports that the bar does not hide.

## NestedScrollView

The outer and inner scroll views both send notifications, and the outer one reaches its end as soon as the header is gone. Read what is left from the inner list only: put a `GlobalKey<NestedScrollViewState>` on it and take the largest `extentAfter` of `innerController.positions`. The page is at the top when the outer view (`depth == 0`) has `extentBefore == 0`.

## Banner above the buttons

Slide the banner down with the buttons, by their height minus `MediaQuery.padding.bottom`, and put a solid strip under it, or it lands on the system navigation bar.

## Tests

- Scroll down, up, to the end, change tab, collapse the only item, screen reader on.
- End of the list: drag with one gesture until the bar returns, then check that the last item ends above it. A test that drags again first hides the bug.
- Flicker: 320x640 at 2x text, 5 px at a time with `pump(300 ms)` between moves, and count the changes: 2 expected (hide, then show at the end). With 16 ms pumps the finger outruns the slide.
- On an Android phone, do not find buttons with `adb shell uiautomator dump`: it makes the bar stay (see above). Restart the app and use fixed coordinates.
- The default test font is much wider than Roboto, so an overflow at 2x text may not exist on a phone.
