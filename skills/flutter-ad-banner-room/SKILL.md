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
- An adaptive banner's height depends on the phone: see the next section for the room to keep.
- Decide "ads on" from "not removed and the ads feature is enabled", not only from the SDK status. The status is often still "off" before the ads start, so a screen opened first (from a notification or link) would otherwise reserve late and jump anyway.
- When ads are removed (Pro), give the room back, but return `SafeArea(top: false, child: SizedBox.shrink())`. Otherwise a body using `SafeArea(bottom: false)` ends up under the home indicator.
- Trade-off: when ads cannot load all session (no network, consent refused), the strip stays empty. That is the price of a layout that never moves.

## Adaptive banners

Read from google_mobile_ads 9.2.0 and 9.3.0 on 2026-12-31, covered by widget tests with fake ads only.

- `AdSize.getCurrentOrientationAnchoredAdaptiveBannerAdSize(width)` gives the standard height. It is marked deprecated; the large anchored one that replaces it takes much more of the screen, too much under a game or a list.
- Its size comes from an async call, so the first frame needs an estimate: about `width * 50 / 320`, at least 50 (360 wide: 56, 412 wide: 64). Reserve `max(estimate, loaded height)`, so a taller banner is never cut. **The estimate is not checked on a device yet.**
- Cap the width by how much the screen can give up: 360 for a content app (about 56 tall), 480 for a game that wants the whole phone's width.
- The banner keeps the width it was loaded for. When the window gets narrower than it (split screen, a fold), drop it and load one that fits: read the width in `didChangeDependencies`. A load that was running then can also come back too wide, so check it on arrival.
- Fall back to `AdSize.banner` when the size is null and the room is at least 320.

## A switch per placement

To compare placements, use one JSON Remote Config value for all of them, not a key per placement: a new placement then needs no new key, and every app of one owner is set the same way.

```json
{"global_enabled": true,
 "banner": {"enabled": true, "placements": {"play": true}},
 "native": {"enabled": true, "placements": {"home": true, "result": true}}}
```

- Everything is on by default: a missing field, a wrong type or malformed JSON leaves the ad on. The value can only hide what the reviewed build shows.
- Decide and write down what `global_enabled: false` does to rewarded ads: it takes hints and rewards away too.
- Keep ad unit ids out of it: they stay in the build.
- Read it once per screen, so a new value cannot move the layout. Switched off means no request and no room kept.

## Native ads next to the banner

Covered by widget tests with fake ads on 2027-01-01, not checked with live ads or on a device yet.

- At the bottom of a screen: the native ad takes the banner's place, never both. Fix the room at the native height, and when none fills show the banner at the bottom of that same room. Google's small template needs about 100 to 120 in height, so keep the banner on short phones (under 700).
- On a result or a dialog: load the ad while the user plays and show it only if it is ready when the result opens. One that comes late would move the buttons under a finger: keep it for the next result.
- One loaded ad is for one place in the tree. Give it away with a `take()`, let the slot that shows it dispose it after the frame that removed it, and load the next one when that result closes.
- Google reloads precached ads after one hour, so drop an ad older than that instead of showing it. After no fill, wait about a minute before the next try.
- Template colors are set at load: load it again when the theme changes, also for an ad still waiting to be shown.
- A native ad does not refresh by itself, a banner does. To compare them, compare revenue per user, not eCPM.
- Give each placement its own ad unit, falling back to a shared one when its id is missing, or reports cannot tell them apart.
- A full-screen result drawn over the game covers the ad below, which must not count as seen. Hide it with `Visibility.maintain`: its room and the loaded ad stay, and no new ad is asked for.
- An ad loaded ahead also counts in tests: count loads by placement, not in total.

## Which placement or format earns more

Checked 2027-01-01 in GA4 and AdMob on several apps. The experiment itself has not been run yet.

- Revenue per screen needs no extra ad units: GA4, Explore, Free form, rows "Ad format" and "Page title and screen name", values "Event count" and "Total ad revenue". It needs the app to log screen views, and AdMob linked to Firebase (AdMob, Settings, Linked services).
- **Not linked means no `ad_impression` and $0 in GA4**, while AdMob still shows revenue. A Firebase A/B test then has no ad revenue to compare. Check the link for each platform before planning one.
- A low eCPM is no reason to switch a placement off: the ad still adds money. Switch it off when it costs retention, purchases, accidental taps or room.
- A/B test banner against native only where one replaces the other. Where both show in different places they add up, so compare with and without one of them instead.
- Use a random split at the same time (Firebase A/B Testing on the JSON value), not one week each: the mix of users and countries moves more than the format does. At least two weeks; Firebase stops at 90 days.
- Goal: estimated ad revenue per user, with retention next to it.
- Estimate the users first: about `16 * CV^2 / d^2` per group, where `d` is the relative difference to detect and `CV` is standard deviation over mean of revenue per user. With an assumed CV of 3, a 50% difference needs about 600 per group, 10% about 14,000.
- When fetched values apply from the next launch, the first launch is the default in both groups, which hides part of the difference.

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
