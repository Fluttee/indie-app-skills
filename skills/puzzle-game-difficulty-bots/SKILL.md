---
name: puzzle-game-difficulty-bots
description: Tune the difficulty of a tile, merge or match puzzle game (endless mode that ends when no move is left, or levels with goals and a move limit) with simple bots instead of guesses. Covers which bots to run, what to measure (moves to the end, first close call, moves left on the board), turning moves into minutes, why a difficulty ramp tied to the level can feel easy forever, and picking move limits and stars for goal levels. Use when the owner says the game is too easy, "never gets stuck", "never needed a booster", "chơi mãi không kẹt", "quá dễ", or before changing spawn odds, board size or a difficulty ramp.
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

Run the rules headless (plain Dart: `dart run tool/<sim>.dart` from the
app's root), 20 to 30 seeded games per board size (8 for the slow careful
bot). Keep the bot script in the app's repo with its results in a comment:
a script left in a scratch folder is lost, and the next tuning starts from
nothing.

| Bot | Plays | Stands for |
|---|---|---|
| weak | a random legal move of the shortest kind | a new player |
| casual | a random legal move up to a middle length | most players |
| greedy | the longest or best move, a few tiles deep | a strong player |
| careful | the move that leaves the most moves on the board it can see (new tiles count as unseen), one move deep | a player who plays to survive, like the owner testing |

One greedy bot alone misleads: in the test it ended at level 26, the casual
one at level 12, both after about 450 moves. Moves to the end varied less
across bots than the level reached.

**Always run the careful bot** (added 2026-12-12). Greedy and random bots
die, so the game looked tuned, but the owner played long and never got
stuck once. The careful bot showed why: on 5×8 with the ramp ending at
level 14, 7 of 8 games were still going after 1,500 moves (level 25). It
is slow (it plays out every candidate move): about a minute a game.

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

## A ramp that stops, or follows the score only, never ends a careful game

Checked 2026-12-12 on the same game, careful bot, 8 games on 5×8:

- **The ramp must not stop.** Once it reaches its last level, the game
  stays at one fixed difficulty, and a careful player can survive that one
  for good. Keep adding difficulty past it, slowly, up to a cap (here: one
  more spawn value and a wider floor gap every level).
- **Tie difficulty to moves too, not only the score's level.** Careful
  players merge short chains, so their score, and so their level, climbs
  about 3 times slower than a greedy bot's (Lv 16 after ~800 moves against
  ~270). Use the higher of the score's level and one level every N moves.
  The level shown on screen stays the score's.
- **More spread stops helping.** Past about 16 spawn values (floor gap 20),
  a wider gap (24, 28) did not end careful games any sooner. The rest is
  noise between 8-game runs (±100 moves).

| Change on 5×8 | Careful bot stuck (median move) |
|---|---|
| ramp ends at level 14, then flat | 1 of 8 within 1,500 |
| ramp goes on past 14, score level only | ~1,150 to 1,340 |
| ramp ends at level 10, then goes on, score level only | ~840 |
| as above, plus one level every 30 moves (picked) | ~640 (4×6: ~460, was ~870) |

In the picked setting greedy ended at ~210 moves (was ~265) and random at
~260 (unchanged). 640 moves is still long (30 to 50 minutes by the guess
below). How real players feel it is not measured yet.

A shorter ramp makes the game end sooner but leaves the first 50 moves just
as easy. Tension from the start needs fewer moves on the board, for example
more spawn values or no diagonals. That changes seeded daily boards, so it
needs a rules version bump. Not tried yet.

## Obstacles (tiles that do not merge)

Checked 2026-12-14 on the same game: wood (falls, two hits to break), thick
ice (a number frozen for two hits) and stone (never moves, tiles fall past
it), 8 careful games and 30 greedy and random games a board size.

- **Teach the bots first.** A bot that ignores obstacles leaves them alone
  until the board locks. Score a move that hits one above a pair kept
  (here 150 against 100 a pair), then measure.
- **A low drop chance changes nothing.** Wood or ice in about 1 in 15
  merges (once allowed, under a cap) gave the same results as none. About 1
  in 4 brought the careful bot on 5×8 from ~800 to ~650 moves, with greedy
  and random within 10% and 4×6 within 5%.
- **Turning a tile into an obstacle can end the game at once.** One tile
  can sit in up to 8 pairs (diagonals), so "at least N pairs before" is not
  enough: count again after the change and undo it below a floor (2 pairs
  here). Found by review, not by the bots.
- **Fixed blockers need more pairs back.** Four stones on a 40-cell board
  raised the worst bot's early dead boards from 20 to 73 in 300 seeded
  dailies. Fewer stones (3: 54, 2: 42) or stones on the edge only (52)
  helped little. One fewer spawn value on those boards (5 instead of 6)
  brought it to 28; scores dropped about 25%, so the day still reads as
  harder.
- **Print what blocked the board at the end** (tiles that cannot chain): on
  5×8 the careful bot ended with about 2 of them, so the obstacles take part
  in ending games without filling the board.
- Every place that refills the board (a merge, a booster that removes a
  tile) must use the same spawn odds, or a seeded day drifts. Route them
  through one helper.

How real players feel these settings is not measured yet.

## Levels with goals and a move limit

Checked 2026-12-14 on the same game: 30 levels with a fixed starting board,
1 or 2 goals (make a tile, break N crates, thaw N ice, N chains of L+),
a new random drop sequence each try, 60 careful and 200 greedy and random
games a level. A tool picks each level's move limit and star thresholds
from the bots and writes the level data.

- **Compare the bots before trusting one.** A careful bot that added up
  pairs kept, hits and goal progress in one score played worse than greedy
  on every goal kind. Move limits were set from it, so levels got up to 60
  moves and the goals looked fine. A bot that plays greedy (goal progress,
  then longest chain, then biggest tile), counts obstacle hits before
  length and keeps pairs only on a tie beat both. It then won most levels
  in 4 to 8 moves: the goals were far too easy. Use the strongest bot as
  the reference.
- **Give the player a lot of slack over the strong bot.** It sees every
  chain. A limit of its count plus a fifth gave 4 and 6 moves on early
  levels, and the owner got stuck on levels 2 and 3. Now: its count times
  1.5 plus 3, a floor per band (10 moves for levels 1 to 5, 14 for 6 to
  15), and on levels 1 to 5 more moves until the random bot wins half the
  time. Skip that floor when the random bot cannot win at all (here it
  never plays chains of 5). A 20% random floor up to level 15 pushed
  tile-goal levels to 60 moves, so it was dropped. How this compares with
  more real players is not measured yet.
- **Stars from the strong bot's slower runs.** 3 stars at its 30th
  percentile of moves left, 2 stars at half that. Its median asked a
  player to match the bot.
- **An obstacle goal above what is on the board waits on the last drop.**
  With goal 8 ice and 6 on the board plus drops at moves 10 and 20, every
  bot won right after move 20, so the win rate jumped from 0 to 100% at
  one move. Ask for the obstacles on the board, and let drops only get in
  the way.
- **Some goals have no spread.** One long chain hits many obstacles at
  once, and a chain-count goal gives about one chain per move. These levels
  end near the same move every try, so a target win rate cannot make them
  hard. Pair them with a tile goal (wide spread), or use them as easy
  levels.
- **Check the limits with a bot that misses moves.** (2026-12-25, 100
  levels.) The strong bot won 98% of tries, but the same greedy bot shown a
  random quarter of the chains each move won only 7 to 20% on three levels.
  Two were meant to be easy: break 12 to 18 obstacles in 14 to 20 moves.
  They got 6 more moves, with the 3 star mark at the same move as before.
  Compare two weak bots: once the weak one also aimed at obstacles it won
  85 to 98% there, so the low number was mostly about not aiming.
- **Use fresh seeds for that check**, not the tries that set the limits.
- **Long chain goals need extra moves.** A bot finds a chain of 7 or 8
  every move, a player does not: add moves and ease the 3 star mark by hand.
- **Score moves without playing them.** Playing every legal chain took 172 s
  on one 6x9 level. Computing the score from the chain and playing only the
  tied best ones brought the slow levels to about 10 s, with the 30 older
  levels unchanged. Compile the tool too (`dart compile exe`).
- **Placing obstacles "not touching" can loop forever.** With diagonal
  neighbours, at most 12 cells on a 5×8 board can avoid touching each
  other (every other row and column). A spec with 14 obstacles retried new
  boards without end. Loosen to "not side by side" after some tries.
- Print a line per level as it finishes, with its time. A run that prints
  only at the end looks the same whether it is slow or stuck.
