---
name: flutter-pause-hidden-animations
description: Flutter carousels, sliders and other auto-play widgets that keep running while hidden (inactive tab, screen under a pushed route, app in background). Covers which containers mute tickers, why a Timer.periodic ignores them, and a pause pattern with TickerMode and AppLifecycleListener. Use when auto-play wastes CPU or battery off screen, or when a profiler shows frames or timers firing on a hidden screen.
---

# Pause hidden animations in Flutter

Checked 2026-11-09 with Flutter 3.47.2 (SDK source read, widget tests run).

## Which containers mute tickers

`TickerMode(enabled: false)` stops every `Ticker` below it (`AnimationController`, `PageController.animateToPage`, scroll animations). It does **not** stop a `Timer`.

| Hidden by | Tickers muted? |
| --- | --- |
| `Offstage(offstage: true)` alone | **no** |
| `IndexedStack` (and packages built on it, e.g. a lazy indexed stack) | **no**: each child is `Visibility.maintain`, which sets `maintainAnimation: true` |
| `Visibility(maintainState: true, maintainAnimation: false)` | yes |
| Route under an opaque pushed route (`Navigator` / `Overlay`) | yes |
| Explicit `TickerMode(enabled: isActive, child: tab)` | yes |

So a tab bar built on `IndexedStack` or `Offstage` keeps animating hidden tabs. Wrap each tab:

```dart
IndexedStack(
  index: current,
  children: [
    for (var i = 0; i < tabs.length; i++)
      TickerMode(enabled: i == current, child: tabs[i]),
  ],
)
```

Wrapping does not change the tree shape between rebuilds, so tab state is kept. A hidden tab awaiting `controller.forward()` pauses until shown.

## Timer-driven auto-play

A carousel that calls `animateToPage` from `Timer.periodic` keeps waking the CPU while hidden. When tickers are muted the page animation stalls, then completes as soon as the screen is shown again, so a slide "jumps" on return. Gate the timer itself:

```dart
late final AppLifecycleListener _lifecycle;
bool _tickerEnabled = true;
bool _appVisible = true;
Timer? _timer;

bool get _canPlay => widget.autoPlay && _tickerEnabled && _appVisible;

static bool _visible(AppLifecycleState? s) =>
    s == null || s == AppLifecycleState.resumed || s == AppLifecycleState.inactive;

@override
void initState() {
  super.initState();
  _appVisible = _visible(WidgetsBinding.instance.lifecycleState);
  _lifecycle = AppLifecycleListener(onStateChange: (s) {
    _appVisible = _visible(s);
    _sync();
  });
}

@override
void didChangeDependencies() {
  super.didChangeDependencies();
  // Registers a dependency: runs again whenever an ancestor TickerMode flips,
  // and after a GlobalKey reparent.
  _tickerEnabled = TickerMode.valuesOf(context).enabled;
  _sync();
}

@override
void didUpdateWidget(covariant MyCarousel old) {
  super.didUpdateWidget(old);
  _sync(); // autoPlay / interval changed
}

void _sync() {
  if (!_canPlay) { _timer?.cancel(); _timer = null; return; }
  _timer ??= Timer.periodic(widget.interval, (_) => _next());
}

@override
void dispose() {
  _timer?.cancel();
  _lifecycle.dispose();
  super.dispose();
}
```

Notes:
- `TickerMode.valuesOf` replaced `TickerMode.of` / `getNotifier` (deprecated after 3.35). `getValuesNotifier` avoids the rebuild but needs manual resubscribe in `activate`.
- Count `inactive` as visible: desktop windows go `inactive` on focus loss, mobile during the app switcher. `hidden` / `paused` mean not visible.
- `lifecycleState` can be `null` at start (web, desktop, early mobile): treat as visible.
- Restart the timer when the interval changes (store the interval used, compare in `_sync`).
- Do not sync the timer from `build()`: easy to start a second timer or, with a tear-off like `() => start`, never restart it.
- Third-party carousels with their own `Timer` (e.g. swiper packages) need the same gating passed in through their `autoplay` flag. Not verified for a specific package.

## Testing

`flutter_test` stops frames while the app is `hidden`, so an "app hidden" test passes even for a buggy timer. Add a check right after resume: pump a little less than one interval and expect the page unchanged (a buggy timer leaves a queued animation that finishes at once).

```dart
tester.binding
  ..handleAppLifecycleStateChanged(AppLifecycleState.inactive)
  ..handleAppLifecycleStateChanged(AppLifecycleState.hidden);
await tester.pump(const Duration(seconds: 4));
tester.binding
  ..handleAppLifecycleStateChanged(AppLifecycleState.inactive)
  ..handleAppLifecycleStateChanged(AppLifecycleState.resumed);
await tester.pump(const Duration(milliseconds: 1100));
expect(controller.page, 0);
```

Wrap the widget in `TickerMode(enabled: false)` in a test to simulate a hidden tab. Run new tests against the old code once to confirm they fail.
