---
name: flutter-notify-from-dispose
description: Fix "setState() or markNeedsBuild() called when widget tree was locked" thrown when a widget's dispose() notifies a shared ValueNotifier, ChangeNotifier or singleton whose listeners live in other widgets. Defer the notify to the end of the frame when dispose runs inside the build phase. Use when that error appears on a screen switch, template switch, route replace or any swap that disposes one widget while another stays.
---

# Notifying listeners from dispose()

Verified 2026-11-29, Flutter 3.50.1, macOS desktop and web debug.

## Cause

When a widget leaves the tree during a frame (a parent swaps one child for another), its `dispose()` runs inside `BuildOwner.finalizeTree`. The tree is locked there. If `dispose()` changes a notifier that a still-mounted widget listens to (a "visible" counter, a "revealed" flag, a shared singleton), that listener calls `setState` and Flutter throws:

```
setState() or markNeedsBuild() called when widget tree was locked.
```

The stack shows `State.dispose` → `<your notify>` → `ValueNotifier.notifyListeners` → `setState`, under `BuildOwner.finalizeTree`. It happens only when another listener is still mounted, so it can show on the first switch and never on a plain close.

## Fix

Notify right away when it is safe, and after the frame when dispose runs inside the build phase:

```dart
import 'package:flutter/scheduler.dart';

static void _notifyDisposed() {
  final binding = SchedulerBinding.instance;
  if (binding.schedulerPhase == SchedulerPhase.persistentCallbacks) {
    binding.addPostFrameCallback((_) => <shared>.markDisposed());
  } else {
    <shared>.markDisposed();
  }
}

@override
void dispose() {
  _notifyDisposed();
  super.dispose();
}
```

- `finalizeTree` runs in `drawFrame`, that is the `persistentCallbacks` phase. A post-frame callback added there runs at the end of the same frame, with no extra `scheduleFrame`.
- Keep per-instance flags (for example "did I count myself") cleared synchronously in `dispose`, so the deferred call cannot run twice for one widget.
- A counter shared by the old and the new widget can now see `+1` (new widget) before `-1` (old). Make sure a short "both counted" moment is harmless, or guard the decrement with `> 0`.
- `flutter/foundation.dart` does not export `SchedulerBinding`; import `flutter/scheduler.dart` (or `widgets.dart`).

## Do not

- Call `setState` guarded by `mounted` in the listener as the fix: the listener is mounted, so the error stays.
