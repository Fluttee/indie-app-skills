---
name: flutter-defer-first-frame-work
description: Deferring Flutter work until after the first frame of a heavy screen (home, dashboard) to cut open jank. Covers why SchedulerBinding.scheduleTask with Priority.idle can stall forever, how a staged reveal can remount the whole tree, ref-counting a singleton "screen revealed" flag, and instant (zero-duration) routes. Use when splitting a first paint into stages, delaying popups/ads/dialogs until a screen is shown, or reviewing such code.
---

# Defer first-frame work in Flutter

Checked 2026-11-09 against Flutter 3.47.7 SDK source (`scheduler/binding.dart`, `animation/animation_controller.dart`). Patterns below were reviewed in code, not measured with a profiler.

## Do not use `Priority.idle` tasks for UI reveal

`SchedulerBinding.instance.scheduleTask(fn, Priority.idle)` looks like "run when the app is idle", but:

- `defaultSchedulingStrategy` refuses any task below `Priority.animation` while `transientCallbackCount > 0`, i.e. while **any** ticker runs (skeleton shimmer, `AnimationController.repeat()`, progress spinner, auto-play banner).
- `handleEventLoopCallback` then returns `true`, so `_runTasks` re-arms itself with `Timer.run` again and again. The task waits as long as an animation is live and the loop keeps the UI isolate busy.
- A screen with a never-ending animation never runs the task: content gated on it never shows.

Reveal on the next frame instead:

```dart
@override
void initState() {
  super.initState();
  // initState runs during a frame: endOfFrame completes after it,
  // so this setState lands on frame 2.
  WidgetsBinding.instance.endOfFrame.then((_) {
    if (!mounted || _fullyShown) return;
    setState(() => _fullyShown = true);
  });
}
```

Use `Future.delayed` when a longer gap is wanted. Keep `Priority.idle` for work that can safely never run.

## A staged reveal must keep the same widget types

Switching the root type between stages (for example `CustomScrollView` on frame 1, `NestedScrollView` after reveal) disposes and rebuilds every child: duplicate API calls, image flicker, lost scroll offset. Keep the final container from frame 1 and defer only the leaf:

```dart
NestedScrollView(
  headerSliverBuilder: (_, __) => headerSlivers,
  body: _fullyShown ? heavyBody : const SizedBox.shrink(),
)
```

Also note: a `SliverList` with a builder delegate is already lazy, so capping `childCount` mostly saves cache-extent builds, not visible ones.

## Singleton "screen revealed" flag: ref-count it

A global `ValueNotifier<bool>` that a screen sets `true` when shown and `false` in `dispose` breaks when the same route can be on the stack twice (pushed again from cart/login, `pushReplacement` of itself): closing one copy sets `false` while another copy is still shown, and listeners that waited for `true` stay off.

```dart
var _revealed = 0;
void markRevealed() { _revealed++; revealed.value = true; }
void markDisposed() {
  if (_revealed > 0) _revealed--;
  revealed.value = _revealed > 0;
}
// In the screen: only call markDisposed() if this instance called markRevealed().
```

## Instant route

`PageRouteBuilder(transitionDuration: Duration.zero, reverseTransitionDuration: Duration.zero, ...)` gives a no-animation route. With a zero duration `AnimationController` sets status `completed` synchronously, so code that waits for `ModalRoute.of(context)?.animation` to complete should check `status == completed` first and run in a post-frame callback; a status listener would never fire.

If the route name is also in `MaterialApp.routes`, that map wins and `onGenerateRoute` is never called for it: remove the entry there when moving the route to `onGenerateRoute`.

## Lazy tab stacks

With a lazy indexed stack, a tab's `Navigator` does not exist until it is first selected and built (next frame). Any `navigatorKey.currentState!` for the selected tab can be `null` in that window: use `?.`. A push made right after switching to an unbuilt tab falls back to whatever navigator the code uses when the tab one is `null`. Not verified on device.
