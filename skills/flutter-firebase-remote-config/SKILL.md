---
name: flutter-firebase-remote-config
description: Add or extend Firebase Remote Config in a Flutter app so links, switches, minimum versions, update text and in-app purchase sales change without a release. Covers typed JSON groups with the build's values as defaults, rules that can only turn things off, a session that never changes under the user, fetching at a new install's first launch, a defaults file written from the Dart code for the console, a dev-tools fetch, minimum versions by name for the App Store and desktop, and Remote Config on macOS (Dart options reusing the iOS app) and Windows (C++ SDK caveats). Use when the user asks to "add Remote Config", "change X without a release", "force update", "kill switch", "move links to Remote Config", or "Remote Config on desktop".
---

# Firebase Remote Config: change it without a release

Checked 2026-12-04 with `firebase_core` 5.1.0 and `firebase_remote_config` 7.0.1, Flutter 3.50, in an app on Android, iOS, macOS, Windows and Linux. Unit and widget tests ran; a signed macOS debug build fetched from the live console (no parameters set, so nothing was active). Windows is **not run** (see `references/desktop.md`).

## Activation triggers

- "Add Remote Config", "change it without a release", "don't make me ship a build for this".
- "Force update", "minimum version", "kill switch", "turn off sales", "move the links".
- "Remote Config on macOS / Windows / desktop".

## Shape

- One parameter per group, each a JSON object (`app_update`, `links`, `iap`, `ads`...), parsed into an immutable class whose constructor defaults are the build's values. A missing parameter, a value that is not an object or a field of the wrong type keeps the default.
- Switches for features can only turn them off (`defaults.enabled && remote`): the console cannot turn on what a build has off and was not tested with. Numbers that protect users or costs (review prompt timing, ad spacing, poll intervals) are clamped to the build's floor. Turning a switch back on works: set it true or delete the parameter.
- Validate every value of a kind (https links only, email shape, `owner/name` repo, version `^\d+(\.\d+){0,3}$`). Values that belong together (a form id and its field ids) change all at once or not at all.
- Read once at start into a provider that is overridden with a fixed value: a session keeps its values, so nothing changes under the user. Widgets `watch`, callbacks `read`.
- Delete the old constants when moving them to a group, so a forgotten call site fails to compile instead of silently using the build value.

## Loading

1. Configure (fetch timeout ~10 s, minimum interval 12 h in release, ~5 min in debug) and `activate()` what the last launch fetched, under a short timeout (~2 s, it is a disk read).
2. No fetch has worked yet (a new install, or every fetch so far failed): `fetch()` with a short timeout (~3 s, behind the splash), then `activate()`. Too slow or offline: run on the defaults once; the fetch still lands for the next launch. Never activate after a timed-out fetch.
   - Test it with `lastFetchTime.millisecondsSinceEpoch > 0` (last successful fetch; 0 on iOS, -1 on Android when none), **not** "no active remote value". A console with no parameter (the owner removed them all to go back to the build's values) leaves nothing active forever, so every launch past the fetch interval waited on the network. A fetch of an empty console counts as a success: checked 2026-12-04 on an Android phone and the iOS simulator, `firebase_remote_config` 7.0.1 (6.7.0 has the same native code).
3. Then, unawaited, fetch for the next launch (skip it if step 2 ran) and listen to `onConfigUpdated` only so Firebase keeps the latest pending; do not activate mid-session.
4. Every failure returns the defaults; Remote Config must never stop the app from starting.

A console change reaches an existing install at its second launch after the change; a new install at its first (mobile).

## Defaults file for the console

- Give each group `toJson()` and the root `toParameters()`. A test writes `remote_config/defaults.json` from the defaults when run with `flutter test --update-goldens` (`autoUpdateGoldenFiles`), fails when the file and the code differ, reads the file back to the defaults, and round-trips an instance with every field off its default (catches a field `toJson` forgot).
- Tell the owner to add only the groups they change: a parameter in the console overrides the build's value even after a later build changes its default. Publishing the whole file pins every value.

## Dev tools fetch

A debug-only button: configure with `minimumFetchInterval: Duration.zero`, fetch, activate, restore the interval in `finally`, show the parameter names. The values apply from the next launch (the session keeps its own). Firebase's own server-side throttle still applies.

## Update gate

- Android: minimum by version code. iOS: prefer a minimum by **version name**; the App Store tells versions apart by name only, so a build-number minimum with the same name finds no update and locks users on "Update required".
- Desktop: minimum by version name; Update opens the release page and waits for a tap (a browser opening by itself at each start surprises).
- Let the console replace the screen's text per language code (`pt_BR`, `pt`, `en`, then one text for all).

## Ad switches: one shape in every app

One JSON parameter, `ads_config`, with the same shape in all of an owner's apps, so one value is learned once (five apps moved to it 2027-01, checked by tests, not yet with a value published in a live console):

```json
{"global_enabled": true,
 "banner": {"enabled": true, "placements": {"home": true}},
 "native": {"enabled": true, "placements": {"home": true}},
 "interstitial": {"enabled": true}}
```

- It only hides what the build shows. Missing, mistyped or malformed is on (`map[key] != false`). Ad unit ids stay out of it.
- Each slot takes its place as a required argument (an enum with the JSON key), so a new screen cannot forget its switch.
- `global_enabled: false` takes the same path as the ads feature being off: no SDK, no consent form. Turning off every kind one by one still starts both.
- Off means no request and no room kept. Check the layout around each slot too: a button row that pads by the bottom inset "when ads are off", above a slot that adds the inset itself, counted it twice (68 instead of 34).
- An interstitial needs its switch in the loader, not only where it is shown, or it is still requested.
- An app already released with another ads key: keep that key for old builds and read `ads_config` on top, an ad showing only when both allow it. Turning something off for every version then needs the old key.

## Purchases switch

`iap.enabled` false hides every "Get Pro" entry and makes the paywall say it cannot be bought now, with no prices. Keep **Restore** visible (a purchase made before must still reach the account) and keep Pro for those who have it (the server decides). Prices and plans belong in RevenueCat and the stores, not Remote Config.

Never let a generic feature kill switch (`off_<feature>`) reach the purchase service. In a shipped app (fixed 2026-12) such a switch swapped in a no-op purchase service: it reported "not Pro", so payers lost Pro, ads came back and Restore was gone. The purchase service always starts; only selling entry points may hide. To stop selling for good, remove the product in the store.

## Desktop

macOS works with the iOS app's options passed from Dart; Windows needs a Web app and the C++ SDK, which Google marks development-only; Linux has no FlutterFire. Details, keys and the reasons: `references/desktop.md`.

## Pitfalls

- `dart format` on a whole folder can reformat files the task did not touch (older formatter output in the repo): format only the files you changed.
- Changing a value only for builds already shipped (checked 2026-12-14 in the console): add a condition with App = the Android app and Build number `<=` the last old version code (the console warns that this needs Remote Config Android SDK 20.0.4 or later), then give the parameter "Use in-app default" as its default value and a partial JSON as the conditional value. Apps that merge a group key by key keep every other key. Condition names reject non-ASCII letters ("contains invalid characters").
- Fetch % on the parameter list restarts from 0% on every publish, for every parameter, and fills in over the next hours: 0% right after a publish is not an error.
- Long-running desktop apps get new values only at their next launch; a minimum version reaches them late. Re-reading when the window shows again changes values mid-session: decide with the owner.
