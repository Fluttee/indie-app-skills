---
name: flutter-milestone-celebration
description: Celebrate big milestones in a Flutter app with a once-only confetti dialog, and animate small progress (count-up numbers, filling bars) without making users wait. Use when adding confetti, a congrats dialog, count-up numbers or progress motion.
---

# Milestone celebrations and small motion (Flutter)

Checked 2026-11-29 with Flutter 3.50 and `flutter_confetti` 0.9.2, in two production apps.

## Pick the moments

- Confetti only for rare, big milestones the user worked for (a course finished, an app released, a long goal reached). Never for daily progress: it gets annoying fast.
- Small progress gets small motion: a check scaling in once, a bar growing, a number counting to its new value, 150 to 250 ms ease-out.
- Write the rule into the design system so later screens do not add more.

## Confetti dialog

- Package: `flutter_confetti` (pure Dart, small). `ConfettiController` + `Confetti(controller, options, instant)` widgets in a `Stack` over the dialog, each wrapped in `IgnorePointer` so taps reach the button.
- Three bursts read well: one straight (`instant: true`, about 100 particles, spread 70, `y: 0.6`), then one leaning left (angle 95 to 125) and one leaning right (55 to 85) after 250 ms gaps via `Timer`s. Cancel the timers in `dispose`. Controllers need no dispose (the widget unloads them).
- Pass `ConfettiOptions.colors` from the app palette, bright enough on the dark scrim.
- Reduced motion: when `MediaQuery.disableAnimationsOf(context)` is true, do not build the `Confetti` widgets; the dialog still shows. Launching a controller whose widget is not built does nothing.
- Dialog body: icon in a circle, a 1 to 4 word title, one short sentence with the next step, one close button.

## Once per milestone

- A small store behind an interface: `Future<bool> claimOnce(String milestone)`, true only the first time. Keys like `kind:id` (`circle-done:42`, `live:<appId>`).
- SharedPreferences string list, capped (for example the latest 50). Return false on any error, so a failure never repeats a celebration. A reinstall or a second phone forgets it.
- Bound it by the date of the event, for example 7 days after the end. Without that, every old milestone celebrates again after a reinstall, one dialog per milestone, weeks late: an owner reported it as a bug (2026-12-29). Compare in UTC with an injected clock, and skip the claim too when it is too late. Only a store on the server also covers a reinstall inside the window.
- Claim right before showing, and check `mounted` after the await.

## Order with other prompts

- A store rating prompt or an interstitial ad must not open on top of the dialog. Await the dialog's `Future`, then ask for the rating: right after a celebration is a good moment. Ask only when the store prompt's own thresholds hold (early milestones such as a 3-day streak come before them), and let its "Later" pause every review prompt for a few days (store-listing-aso, "Review prompt rules").
- Read providers or services you need after the dialog (for example the review prompter) before the first await: the widget may leave the tree while the dialog is open, and `ref` cannot be used after dispose.

## Count to a new value, not from 0

- `TweenAnimationBuilder<int>(tween: IntTween(end: value), ...)` with no `begin`: the first build shows `end` at once, and later changes animate from the current value. Same with `Tween<double>(end: v)` around `FractionallySizedBox(widthFactor:)` for a growing bar.
- Counting up from 0 every time a screen opens makes users wait to read the number and replays on every refresh. Avoid it.
- Duration `Duration.zero` when `MediaQuery.disableAnimationsOf(context)` is true.
- Seats or segments changing state: `AnimatedContainer` (it lerps color and a null to non-null `Border`).
- Keep `Text.rich` spans as text (wrap the whole `Text.rich` in the count builder). Putting the number in a `WidgetSpan` breaks `find.text` in widget tests.

## Tests

- Inject the store; tests that open the milestone screen for other reasons pass a store with the key already claimed, so the dialog does not cover taps.
- Test: the dialog shows, the rating prompt is asked only after it closes, the second visit shows nothing, an old milestone with an empty store shows nothing (both sides of the limit), and reduced motion builds no `Confetti`.
- A finder like `find.byType(TweenAnimationBuilder<double>)` breaks once bars animate too: match on a property instead (for example `curve == Curves.easeOutBack`).
