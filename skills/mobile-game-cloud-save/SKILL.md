---
name: mobile-game-cloud-save
description: Decide how an offline mobile game (Flutter, Android and iOS, no accounts, no server) keeps player progress after an uninstall, a reinstall or a new phone, and when to build it. Covers what OS backup already gives (Android Auto Backup, iOS device backup), what other casual games do, the games_services package (Play Games Saved Games and Game Center GKSavedGame) and its gaps, iCloud key-value, own accounts, and the traps: consumable balances with their delivery ledger, merging per field instead of last-write-wins, optional sign-in. Use when the owner asks "if a user uninstalls, is progress kept", "back up progress", "cloud save", "Play Games saved games", "iCloud save", "đổi máy có mất tiến độ không", or before adding leaderboards to an offline game.
---

# Cloud save for an offline mobile game

Checked 2026-12-11: `games_services` 5.4.2 source (`SaveGame.kt`, `SaveGame.swift`, docs), Google and Apple docs, publisher help centers. Market rows marked unverified came from reviews or third-party posts.

## 1. What the app already has with no code

| Platform | Kept | Lost |
|---|---|---|
| Android, Auto Backup on (default for apps targeting 23+) | Files and prefs the backup rules do not exclude, restored on reinstall from the store and on a new phone. shared_preferences' async API writes DataStore (`files/datastore`), which is backed up | Anything since the last backup (runs about daily, idle, charging, Wi-Fi). Everything when the user turned Google backup off. 25 MB cap |
| iOS | Not verified: NSUserDefaults and app files come back when the whole device is restored from an iCloud or Finder backup, or moved to a new iPhone | Everything on delete and reinstall. iCloud never restores one app |
| Both | | Nothing moves between Android and iOS without your own server |

Test it once on a real device before trusting it: `adb shell bmgr backupnow <package>`, uninstall, install the same build, check every key comes back.

## 2. What other games do (2026-12-11)

| Kind of game | Mechanism | Example |
|---|---|---|
| Offline puzzle with ads, closest to this case | Link Google Play Games or Game Center, support desk as fallback | Sudoku.com (Easybrain), from its help center |
| Live-ops (coins, lives, events) | Own account with Facebook, Google or Apple sign-in, own server | Wordscapes, Candy Crush (King account). Royal Match unverified |
| Premium, Apple-only | iCloud sync | Alto's Odyssey Remastered. Monument Valley unverified |
| Block and hyper-casual puzzles | No public restore path found | Block Blast, Woodoku (unverified) |

Google's "seamless restore" guidance (developer.android.com/games/pgs/seamless-restore): give a returning player their progress without a login screen, and ask before overwriting local progress. Its Recall API links a Play Games player to your own account id, so it only fits games with a server. For no server, use Saved Games (Snapshots).

## 3. Options

| Option | Fit |
|---|---|
| OS backup only | Default for an MVP. Retention is low early (D30 of a few percent), so few players change phones before the game proves itself |
| `games_services` Saved Games | Best no-server option on both platforms. The same sign-in gives leaderboards and achievements |
| iCloud key-value (`NSUbiquitousKeyValueStore`, 1 MB, 1024 keys) | iOS only, no Game Center needed. Plugins are small or abandoned (`icloud_kv_storage` 0.0.1 is about 3 years old, `flutter_cloud_preferences` 0.3.0 is new): read the source first |
| Own account and server | Only when the game already needs a server (live-ops, multiplayer) |
| Manual transfer code or export file | Rarely used, and still needs a place to keep the data |

## 4. games_services Saved Games, from the 5.4.2 source

- API: `SaveGame.saveGame(data: String, name:)`, `loadGame(name:)`, `getSavedGames()`, `deleteGame(name:)`. Name: 1 to 100 of `a-z A-Z 0-9 - . _ ~`. Store one JSON string.
- Android: Snapshots API, `open(name, create, RESOLUTION_POLICY_MOST_RECENTLY_MODIFIED)`, so conflicts resolve to the newest write automatically. Needs a Play Games Services project, its `APP_ID` meta-data in the manifest, an OAuth client with the SHA-1 of both the upload key and the Play App Signing key, and Saved Games turned on in the Play Console. A cover image is optional in the API but required by the Play Games quality checklist (item 6.1). PGS v2 signs in automatically at launch when the device has a Play Games profile.
- iOS: `GKLocalPlayer.saveGameData` / `fetchSavedGames`. Needs the Game Center capability, iCloud Documents with a container, and the player signed in to both Game Center and iCloud (iCloud Drive). If either is off, saving fails. Cover, description and played time are ignored.
- Gap: on iOS `loadGame` takes `savedGames.first(where: name)` and never calls `resolveConflictingSavedGames`. After two devices write, it may read an old copy. Fixing it needs a fork or a native patch: ask the owner first.
- Sign-in on iOS shows the Game Center banner, and a player who dismissed it must turn it on in Settings. Call `GameAuth.signIn()` from a "Back up" button rather than at launch if the banner is unwanted.

## 5. Traps when building it

- **Consumables travel with their ledger.** If the app grants consumables from store transactions with a delivered-ids ledger (see `revenuecat-iap-launch/references/consumables-without-server.md`), the balance and the ledger must sit in the same saved blob. If only one comes back, packs are lost or granted twice. Stores never restore consumed purchases.
- **Merge per field, not last-write-wins.** Best scores and game counts take the max. Unlocked items, daily history and ledger ids take the union. Only the in-progress board and balances need "newest" or a prompt. Keep the merge as pure functions in the domain layer, so the cloud vendor is one adapter.
- **Add `schemaVersion` and `savedAt` to the blob** when cloud save is built. Treat a missing value as version 0.
- **Local stays the source of truth.** Sign-in is optional, and a failed sign-in or save never blocks play. Write on game end or on going to background, not on every move.
- **Store forms.** Play: update Data safety for Play Games sign-in. A non-consumable still needs a Restore button: cloud save does not replace it.

## 6. Recommended order

1. MVP: OS backup plus the paywall's Restore. Test the Android reinstall once. Say in the FAQ that progress and consumables live on the device.
2. After the game passes its retention gate and reviews mention lost progress: `games_services` Saved Games with per-field merge, together with leaderboards if wanted.
