---
name: flutter-ad-banner-room
description: Stop a Flutter screen from jumping when a bottom ad banner loads (or fails), and stop the banner strip from showing a different color than the screen. Covers keeping the banner's height reserved while ads are on, giving it back only when ads are removed (Pro) while keeping the bottom inset, and putting the screen's background under the Scaffold so bottomNavigationBar matches. Use when a game or content screen shifts as the banner arrives, or the strip under a banner looks off.
---

# Ad banner room in Flutter

Checked 2026-12-10 with Flutter 3.50.1 and google_mobile_ads on an iOS simulator.

## The jump

A banner slot that takes no room until an ad fills (`SizedBox.shrink()` until loaded) moves the whole body up when the ad arrives, about 1 to 2 s after the screen opens. In a game, the board moves under the player's finger, and anything that measured positions (a tutorial overlay) is now wrong.

Keep the room instead:

- While ads are on (not removed and the ads feature on), reserve the banner's height from the first frame, filled or not. A standard banner (`AdSize.banner`) is 50 pt; add the bottom safe area with `SafeArea(top: false)`.
- Decide "ads on" from "not removed and the ads feature is enabled", not only from the SDK status. The status is often still "off" before the ads start, so a screen opened first (from a notification or link) would otherwise reserve late and jump anyway.
- When ads are removed (Pro), give the room back, but return `SafeArea(top: false, child: SizedBox.shrink())`. Otherwise a body using `SafeArea(bottom: false)` ends up under the home indicator.
- Trade-off: when ads cannot load all session (no network, consent refused), the strip stays empty. That is the price of a layout that never moves.

## The strip color

With `Scaffold(body: Background(child: ...), bottomNavigationBar: slot)`, the slot area paints the Scaffold's background color, not the screen's gradient. An empty or partly filled banner strip then looks like a different color. Put the background around the Scaffold:

```dart
Background(
  child: Scaffold(
    backgroundColor: Colors.transparent,
    body: SafeArea(bottom: false, child: content),
    bottomNavigationBar: const AdBannerSlot(),
  ),
)
```

## Tests

A reserved 50 pt makes a small test screen shorter. Buttons near the bottom may then be only partly on screen, which gives "tap() would not hit test" warnings and missed taps. Use `tester.ensureVisible(finder)` and `pumpAndSettle` before tapping.
