---
name: flutter-whats-new-sheet
description: Show a "What's new" sheet once after an app update, with its items in the app's existing remote config (bundled defaults plus a remote override) and each item able to open its feature through the app's deep link allowlist. Covers when to show it (never on a new install, once per version, not for bug-fix releases), users updating from a version before the sheet existed, skipped versions, downgrades, sharing the Home popup slot with Firebase In-App Messaging campaigns, and tests that guard the JSON file. Use when the user asks for a release notes, changelog, "có gì mới" or "tính năng mới" screen in a Flutter app.
---

# "What's new" sheet after an update

Checked on a Flutter app (iOS simulator, Flutter 3.50, go_router, Hive, Firebase Remote Config) on 2026-12-09. The server-table and multilingual parts are built the same day but not yet checked on a device.

## Name and content

- Call it "What's new" in the app's language, the same words the App Store and Play use for release notes (Vietnamese: "Có gì mới"). It also covers improvements, not only new features, unlike "New features".
- Keep it short: at most 3 items, each an icon, a 1 to 4 word title and one sentence. A release with nothing the user should try (bug fixes only) has no items, and no sheet shows.
- Put the content in the config the app already overrides remotely, as one more group, not in code and not in a new file (decided 2026-12-09). A separate bundled file can only change with a new build, and a second file next to the config is one more place to forget:
  - Firebase Remote Config apps: a group (for example `whats_new_config`) in the bundled config defaults, overridden by a JSON parameter of the same name. Publish the parameter only when it differs from the bundled value.
  - Apps reading a server config table (for example a Supabase `remote_config` row): one more key, seeded by a migration, read through the same request and offline cache as the other keys.
- Format of the group:

```json
{
  "releases": [
    {
      "version": "1.2.0",
      "items": [
        { "icon": "<icon key>", "title": "<1-4 words>", "body": "<one sentence>", "route": "<allowlisted route>" }
      ]
    }
  ]
}
```

- `version` is the marketing version (`PackageInfo.version`, the part of `pubspec.yaml` before `+`). Compare versions numerically per part: `1.0.10 > 1.0.9`.
- `icon` names a key in a fixed map of `IconData` in the app. An icon cannot be looked up by name at runtime without breaking icon tree shaking. Unknown keys get a default icon.
- Parse leniently: skip a release or item that does not parse instead of dropping the whole list, and never let a bad value block startup.
- The remote value replaces the whole `releases` list (not a merge), so an override must carry every release still wanted. A remote value that is not an object, or whose `releases` is not a list, falls back to the bundled one.
- Multilingual apps: `title` and `body` are maps from language code to text (`{"en": "...", "vi": "..."}`), shown in the app's current language, then `en`, then any. Accept a plain string too. The sheet title and close button come from the app's own translations. A test fails when an item has no `en` text.

### When a remote edit reaches users

- Firebase Remote Config set up the usual way (activate the values fetched last launch, fetch the newest for the next one) applies an edit from the launch after it is fetched. A server table read at every start applies it at once.
- Once a user has seen a version's sheet it does not show again, so a remote edit only helps users who have not opened the update yet: fix a typo on release day, or add items for a version nobody has seen. It is not a way to re-announce.
- If the content cannot be read at all (server table, offline, nothing cached), show nothing and save nothing, so a later start can still show it.

## When to show it

Store the last version whose sheet the user has had (one key in local storage).

| Case | What happens |
| --- | --- |
| New install, or onboarding not finished | Save the current version, show nothing. Everything is new to them |
| No stored version, app launched before (updated from a release without this sheet) | Show only the current release's items |
| Stored version older than current | Show items of every release after it up to current, newest first, cut to the maximum (a user going from 1.0.1 to 1.0.10 sees the newest 3 items across those releases, older ones drop) |
| No items to show | Save the current version at once |
| Stored version newer than current (downgrade, test builds) | Show nothing and keep the newer stored version, or going back up shows its items twice |
| Sheet shows | Save the version when it shows, not when it closes, so killing the app with the sheet open does not repeat it |

- Read the "launched before" signal once, at the very start of preparing, before any other await. If startup stops waiting (a timeout) and Home then saves its first-run flags, a late read turns a new install into an update.
- "Launched before" needs a launch counter that already existed in the old release (a review prompt or session counter). Without one, the first release with the sheet cannot tell an update from a new install. Then pick one: show nothing on that release, or show it to everyone once.
- Show it only after the session reaches Home, not over splash, onboarding or a deep-linked page. A blocking dialog (required update) drops it for the session without saving, so it shows next launch.

## Sharing the slot with campaign popups

If the app also shows Firebase In-App Messaging campaigns on Home, give the app's own sheet the slot first: just before firing the campaign trigger, ask the sheet whether it showed. If it did, keep campaigns suppressed for the session, so two layers never stack. The sheet presenter returns a bool synchronously and shows the sheet unawaited.

- Keep the turn for the whole session, not only while the sheet is open. A Home that reruns its popup chain whenever a page above it pops (`RouteAware.didPopNext`) also reruns it when the modal sheet closes, so without a session flag a review prompt or campaign opens right after the sheet.
- If the trigger runs after an await (reading remote content first), check again that Home is still the top page before firing the campaign: the user may have left during the wait, and the campaign would show on another screen.

## Tapping an item

- Close the sheet first (`Navigator.pop(route)`), then open the route through the same coordinator that push notifications and app links use. It checks the allowlist and pushes the page on top of Home, so back returns to Home.
- Run each item's route through the allowlist when the items are prepared. An item whose route is refused stays in the list but shows no chevron and is not tappable.

## Analytics

One event with `action` (`shown`/`open`), `version`, and `route` on `open`. Dismissals are `shown` minus `open`.

## Tests

- Parser: lenient skipping, version compare with a build suffix, the rules of the table above.
- A test that reads the real bundled config and fails when a release does not parse, a release has more items than the sheet shows, an icon key is unknown, or a route is refused by the real allowlist. Otherwise a typo silently hides a release.
- The popup trigger: the own sheet takes the turn, a campaign fires when it does not show, a blocking dialog and the first session give it no turn.
- The config pipeline: the bundled group parses, a remote value replaces it, an invalid remote value keeps the bundled one, a patch of another group leaves it alone, and the group is in the remote parameter list and its defaults.
- To check on a device without a real update: put a sample release for the installed version in the bundled config, run a build where the app has launched before, then hot restart to confirm it does not show again. Remove the sample before committing.
- To show it again in a running debug build, delete the saved version through the VM service and flush the store (Hive: `box.delete(key).then((_) => box.flush())`) before a hot restart. A hot restart right after the delete can drop the write, so the sheet seems not to show (seen 2026-12-09, Hive CE).
- A screen behind sign-in cannot be reached on a simulator without an account. Opening the sheet by hand over another screen only shows its look: say so with the screenshot, or it reads as the sheet showing there.
