---
name: puzzle-game-difficulty-bots
description: Tune the difficulty of a tile, merge or match puzzle game (endless mode that ends when no move is left) with simple bots instead of guesses. Covers which bots to run, what to measure (moves to the end, first close call, moves left on the board), turning moves into minutes, and why a difficulty ramp tied to the level can feel easy forever. Use when the owner says the game is too easy, "never gets stuck", "chơi mãi không kẹt", "quá dễ", or before changing spawn odds, board size or a difficulty ramp.
---

# Puzzle game difficulty with bots

Checked 2026-12-11 on an endless merge game (diagonal chains on a 5×8 board,
a Flutter app with the rules in plain Dart).

## Why a game "never gets stuck"

- **Many moves on the board.** Count the moves a board offers (for a merge
  game: touching pairs). With 8 neighbours per cell and 6 spawn values, a
  40-cell board kept 18 to 23 pairs at the start and 8 to 15 mid-game. A
  player only feels pressure at 0 to 2 left.
- **A ramp that ends too late.** The ramp went from easy at level 1 to hard
  at level 26. Casual bots ended around level 8 to 12, so they never saw
  more than 40% of it. The end of a ramp has to sit where real players get
  to, not where the best bot gets to.
- **Rescues.** Undo, boosters and rewarded ads keep a game alive after it
  should end. Tune with no boosters first, then look at how many rescues a
  player starts with.

## Bots to run

Run the rules headless (plain Dart: `dart --packages=.dart_tool/package_config.json bot.dart`
from the app's root, with the bot script outside the repo), 20 to 30 seeded
games per board size:

| Bot | Plays | Stands for |
|---|---|---|
| weak | a random legal move of the shortest kind | a new player |
| casual | a random legal move up to a middle length | most players |
| greedy | the longest or best move, a few tiles deep | a strong player |

One greedy bot alone misleads: in the test it ended at level 26, the casual
one at level 12, both after about 450 moves. Moves to the end varied less
across bots than the level reached.

## What to measure

- Moves to the end: median, p10, p90.
- The first move with at most one move left (the first close call).
- Moves left on the board, averaged per level.
- The level and the biggest tile at the end, for thresholds (celebrations,
  rating prompts, a win tile) that depend on them.

Turn moves into time with a guess of 3 to 5 s a move (not measured on
players yet): 450 moves is 25 to 40 minutes, too long for one sitting.

## Result in the checked game

Only the ramp's last level changed. Spawn odds and the gap at the end stayed
the same, and the daily puzzle (always at step 0) stayed the same. On 5×8:

| Ramp ends at | Moves to the end (greedy / casual) | First close call | Greedy games reaching 128K |
|---|---|---|---|
| level 26 (before) | ~450 / ~460 | ~320 to 420 | most |
| level 16 | ~260 / ~315 | ~235 to 255 | 21/30 |
| level 12 | ~220 / ~250 | ~185 to 215 | 7/30 |
| level 14, with the spawn cap below (picked) | ~260 / ~300 | ~180 to 255 | 17/30 |

A bigger ramp level means an easier game: owners may read "12 to 16" as
harder, so say which way it goes.

## Widen the spawn range from the biggest tile, not only the floor

A ramp that adds spawn values by widening the floor gap breaks before the
floor first rises: the floor stays at the smallest tile, so each extra value
reaches higher. In the test a 128 dropped beside a 1K (1.4% of new tiles at
level 5 and up). Allow a value past the base ones only while it stays a set
factor under the biggest tile (16 times here). Keep the base values as they
are, so the first level and a seeded daily board do not change.

Smaller drops made the game longer, not harder: the fix alone added about
40 moves on 5×8, so the ramp went from level 16 to 14 to keep the length.
Rerun the bots after any spawn change.

Players notice mid-size tiles (64 beside a 1K) more than their share of
drops: most of them on the board were made by merges (11% of the board,
6.6% of drops). Side effect at both: the win tile (2^30)
no longer came in 90 bot games. Recheck every threshold that was picked
from bot results (celebrations, a rating prompt, a win tile). How it feels
to real players is not measured yet.

A shorter ramp makes the game end sooner but leaves the first 50 moves just
as easy. Tension from the start needs fewer moves on the board, for example
more spawn values or no diagonals. That changes seeded daily boards, so it
needs a rules version bump. Not tried yet.
