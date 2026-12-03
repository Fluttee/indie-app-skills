---
name: quiz-answer-shuffle
description: Add a "shuffle answers" option to a multiple-choice quiz or exam-prep app without breaking saved answers, stats, explanations or resume. Use when adding answer shuffling, a "hard mode" that reorders choices, or when learners complain they memorize answer positions.
---

# Shuffle answers in a quiz app

Verified 2026-12 in a Flutter exam-prep app (600-question official bank, learn and timed exam modes).

## Decide first

- Learners memorizing answer positions is a real complaint, but an official exam may keep the bank order. Ship it as an opt-in switch on the screen before a session, default off, not a separate mode.
- Not persisting the switch (off each time the selector screen opens) is the safe default: a learner never lands in a shuffled real-exam rehearsal without choosing it.
- Ship it behind a remote kill switch (one bool in the app's remote config, default on) that only hides the switch. With the switch not persisted, hiding it is enough: every new session uses the bank order. Do not touch saved attempts or a resumable exam already started shuffled: they keep the order the learner saw. The value applies from the next launch when the config is read once at startup.

## Shuffle only at display time

Answers usually have no id, so everything is saved by index (progress, history, in-progress exam, result page). Keep every saved index in **bank order**:

- At session start build a per-question permutation `order[shownIndex] = bankIndex` and hand the session a copy of each question with answers reordered.
- Session state may hold shown indices (the UI and scoring then need no change, since scoring reads `isCorrect` from the reordered answers). Convert to the bank index at every write: saved progress, history, in-progress save.
- Convert bank to shown when reading a saved answer back into a shuffled session.
- Save the permutation with each finished attempt too (a nullable list per question in the history record), and apply it again on the result and history review pages. Showing the bank order there is still correct by text, but a learner who picked the first answer then sees it marked in another slot and reads it as "the app changed my answer", a top 1-star complaint against quiz apps. Old records without the list show the bank order.
- A new nullable field on a stored record (for example a new Hive field index) reads as null from old data, so no migration is needed.
- An exam that can be resumed must save the permutation with it, or the answers move under the learner. Validate a saved permutation against the current answer count before using it (the bank may change between versions).
- Make the permutation once per session (`late final` in the controller), so a retried load does not reshuffle.

## Questions that must not move

Scan the real bank, do not guess. Patterns found in a Vietnamese bank:

- An answer naming other answers by number ("Ý 1 và ý 2"): keep the whole question in bank order.
- An explanation or tip naming an answer by position ("đáp án 3", "đáp án đúng là câu 2", "the answers are 1, 2, 3, 4 from fastest to slowest"): keep the question in bank order.
- Summing-up answers ("Cả hai ý trên", "Cả bốn hướng", "Tất cả ..."; in English "All of the above", "Both A and B"): pin them in place and shuffle the others around them.
- Strip inline markup (`<b>`, `<s>`) before matching.
- Numbers that label figure parts ("Biển 1", "Hướng 2") are fine to shuffle.

Write a test that runs the shuffle over the real bank file: every order is a permutation, every summing-up answer stays put, and known position-naming questions are skipped. A reviewer caught two misses ("câu 2", "Cả bốn") that only showed up in the real data.

## Analytics

Add a `shuffle_answers` 0/1 parameter to the session start and finish events to learn whether anyone uses it.
