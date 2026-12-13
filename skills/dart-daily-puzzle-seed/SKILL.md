---
name: dart-daily-puzzle-seed
description: Make a daily puzzle or seeded game in Dart/Flutter give every player the same board on every app version and platform (Android, iOS, web). Covers why dart:math Random is not enough, a web-safe Mulberry32 and FNV-1a, seeding from the UTC date plus a rules version, changing the daily rules later without a server (a compiled-in start date, rules of the day by weekday), saving the random state so undo cannot reroll, and pinning tests against a JavaScript reference. Use when building a daily challenge, a shared-seed level, a replay, or any "same puzzle for everyone" feature.
---

# Same daily puzzle for everyone (Dart)

Checked 2026-12-10 with Flutter 3.50.1 and Dart 3.14, VM and Chrome (`flutter test --platform chrome`).

## Why not `dart:math` Random

- `Random(seed)` makes no promise that the sequence stays the same across Dart versions or between the VM and the web [inference from its docs: it promises nothing about the algorithm]. A daily puzzle must give the same board to an old app, a new app, Android, iOS and web.
- Use your own small generator, written once and pinned by tests. Mulberry32 (32-bit state) and FNV-1a (string to seed) take about 30 lines. Before writing them, check the app's dependencies and pub.dev for a maintained package that pins its algorithm (rule: do not reinvent). Checked 2026-12-10: none was needed for this size.

## Web-safe 32-bit math

- On the web, Dart ints are JavaScript doubles, exact only up to 2^53. A 32 × 32-bit multiply can reach 2^64 and lose bits.
- Write `imul` (low 32 bits of a product) from 16-bit halves, so no intermediate goes past about 2^34:

```dart
static int _imul(int a, int b) {
  final aHi = (a >>> 16) & 0xffff, aLo = a & 0xffff;
  final bHi = (b >>> 16) & 0xffff, bLo = b & 0xffff;
  final cross = ((aHi * bLo + aLo * bHi) & 0xffff) << 16;
  return (aLo * bLo + cross) & 0xffffffff;
}
```

- Keep every state value in `[0, 2^32)` with `& 0xffffffff`, and use `>>>`.
- Bit operators (`<<`, `>>`, `&`, `|`) work on 32 bits on the web. Checked 2026-12-11 with `dart compile js` and Node: `1 << 31` is 2147483648, but `1 << 32` is 0, and so is `(1 << 32).bitLength`. A tile or score stored as a power and read with `1 << exp` breaks from 2^32 on the web only. Either cap the power at 30 (sums of a few such values still fit in 32 bits) or compute values without shifts, which stay exact up to 2^53.
- `nextInt(max)`: `nextUint32() * max ~/ 0x100000000` stays exact while `max` is under about 2^21.

## Seed and versions

- Seed from the UTC date, not the local date: `'<app>-daily-v<rulesVersion>-YYYY-MM-DD'` hashed with FNV-1a. Everyone switches at the same moment (midnight UTC is 7:00 in Vietnam, for example).
- Put the rules' version in the seed. Any change to spawn weights, board size or chain rules changes the boards. Bump the version so a day never has two different boards. Keep the old rules if old saves must replay.
- A rule that only the endless mode needs (for example harder spawns as its level rises) can skip the bump: make the daily mode always take the old path (step 0), and pin it with the play-out test below.
- Build the date key from `DateTime.utc(y, m, d)`. `DateTime.utc(y, m, d - 1)` rolls over months and years correctly, so it works for "yesterday" when counting streaks.

## Change the daily rules later, without a server

Decided and built 2026-12-13 (Flutter 3.50), with a second opinion. Not yet seen in the stores: how many players stay on the old build is not measured.

- Without a server and without forced updates, players on an old build keep the old rules. Two builds on the same day show different boards, and shared results stop matching. It cannot be avoided, only kept small:
  - Days whose rule does not change keep the old seed string for good, so old and new builds agree on them. Only the days that get a new rule use a new seed (`'<app>-daily-v2-<rule>-YYYY-MM-DD'`).
  - Compile a start date into the build (`rulesFrom`, a UTC day) and switch on the puzzle's UTC day, never on local time. Before it, every day is the old rules.
  - Once a build with that date is public, the date can never move: two builds would then disagree on the days between. Put it about 4 weeks after submission, hold both stores on manual release (App Store manual release, Play managed publishing) and release them together. If review runs late, change the date and resubmit before anything goes public. A second release that "turns the date on" never reaches the players who only got the first one.
  - Decide the whole weekly table at once: every rule added later is one more cutover with the same old-build problem.
  - Put the rule name in the share text, so a mismatch shows instead of looking like the same board.
  - Remote Config is no carrier for the date: clients that have not fetched yet disagree with ones that have. A kill switch that falls back to the old rules is fine, since old builds already show those boards.
- Keep the rule in the saved game state (a field written only when it is not the plain rule, so old saves stay byte-identical), not in a per-day rules object: a rules object read from a static constant in many places silently gives the wrong board at the one site that was missed.
- Drop special pieces by move count (after moves 10 and 20), not by chance: everyone gets them at the same move and no extra random draw is needed. Plain days must make no extra draw at all, or their boards change.
- A try saved by an older build on a day that now has a rule: start it again on the day's board without using a try, keep the best result.
- Check every rule with bots before release: zero tries stuck before the move limit for players who play normally, and a worst-case bot (leaves the fewest pairs) no worse than on plain days (skill `puzzle-game-difficulty-bots`).
- Pin tests: the old boards of a few days before the start date, one board per rule after it, and a plain day after it that still uses the old seed.

## Undo and saves

- Keep the generator's state inside the immutable game state, and start a new generator from that state for each move. Undo then restores the same upcoming tiles, so a player cannot undo to reroll.
- Parse saves with Dart 3 map and list patterns (`if (json case {'random': final int r, ...})`) and validate them (cell count, value range, unique ids). Throw `FormatException` so the app can drop a broken save. Linters flag `on TypeError` catches (`avoid_catching_errors`).

## Tests that protect it

- Pin the generator's first outputs and a few hashes to values computed in JavaScript with `Math.imul` (Node one-liner). If a test changes, every past daily board changed.
- Pin one real daily seed (a fixed date key and its hash) and check that two times on the same UTC day give the same board.
- Pin a whole daily play-out: a fixed bot (for example always the longest chain, lowest on the board) plays a fixed date to the end, and the test checks the move count, the final score and a hash of the board. Record the numbers with the old rules (put the old rules file back for one run, then restore it) before changing any rule code.
- Run the pinned tests on the web once: `flutter test --platform chrome test/<path>` (32 tests passed on VM and Chrome, 2026-12-10).
