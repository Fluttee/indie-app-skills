---
name: flutter-windows-second-engine
description: A second Flutter engine on Windows (desktop_multi_window, a second FlutterViewController for a popup, picker or overlay window) can freeze or crash the app, with "EGL Error: Context Lost (12302)" or 0xC0000005 when both engines draw. Covers why (unsupported by the Windows embedder, one ANGLE display per process), what the renderer choice changes, how to lower the odds when an engine is made ahead of time (delay it past the first render, route every prewarm through one helper) and the fix that removes it (one engine). Use when adding a second window to a Flutter Windows app, debugging an intermittent Windows freeze with EGL errors, or reviewing code that creates engines.
---

# A second Flutter engine on Windows

## What is known

- Checked 2026-11-16: flutter/flutter#138248 ("[Windows] Desktop application crashes when second Flutter view is created") is closed `r: invalid`. Desktop triage: "we don't currently support multiple engines in the windows embedder, so this use case is unsupported." Its repro: a main window repainting often, a second `FlutterViewController` created from the platform thread, an intermittent crash inside ANGLE.
- Seen 2026-11 on Flutter 3.50 with `desktop_multi_window` 0.3.1: the app freezes at times, with the log full of `[ERROR:...windows/egl/egl.cc(57)] EGL Error: Context Lost (12302)` (12302 is `0x300E`, `EGL_CONTEXT_LOST`). It happened with both Impeller and Skia.
- `desktop_multi_window` 0.3.1 builds the second `FlutterViewController` inside `WindowController.create`, on the platform thread (per a source read, 2026-11-16).
- Each engine has its own EGL context on the same default EGL display (per a read of the 3.50 embedder's `egl/manager.cc`, not checked again). So write "loses its context", not "the shared context".

- Each engine creates its own `egl::Manager`, but ANGLE caches the EGL display per process (3.50 `egl/manager.cc`, comment "ANGLE caches displays per process"), so all engines share one ANGLE display and one D3D11 device. `EGL_PLATFORM_ANGLE_DISPLAY_KEY_ANGLE` is part of that cache key; a key per engine might give each its own display (source read only, not tried).

### Measured with a repro (2026-11-17)

A runner with two `FlutterViewController`s and no plugins (https://github.com/chungxon/flutter_windows_multi_engine_repro), Flutter 3.50.0 stable, Windows 10, one Intel iGPU, Release, 5 to 8 runs per cell, so the counts are rough:

- Both engines drawing at once: every run failed, for skia/skia, skia/impeller and impeller/impeller. Mostly `0xC0000005` in `flutter_windows.dll`, a few in the GPU driver, otherwise `Context Lost`.
- Not only the start: a second engine running for 4 s failed about 2 s after the first began drawing.
- Starting the second engine while the first draws fails too, even when the second stays hidden and idle (skia/skia 2 of 6, the others 6 of 6).
- A hidden idle second engine made before the first starts drawing: skia/skia and skia/impeller 0 of 5, impeller/impeller 3 of 5.
- Both idle: no failure. Two processes with one engine each, both drawing: no failure, so it is not the driver alone.
- The second engine's UI thread policy (separate or platform) made no difference.

So Skia lowers the odds in the "hidden, idle second engine" case only. It does not make two engines drawing at once safe. The renderer is per engine: `project.set_impeller_switch(flutter::ImpellerSwitch::Disabled)` in the runner, and a plugin that makes its own `DartProject` (desktop_multi_window) needs the same line in its code (a fork) for the second engine. Flutter plans to remove the Impeller opt-out, so this holds only until then.

Not verified: the exact faulting code (no symbolized stack), and other GPUs.

## Lower the odds (a mitigation, not a fix)

Keep the second window hidden and idle until it is needed, keep both engines on Skia while the opt-out exists, and make it after the main screen's first render:

An app that makes the second window ahead of time, hidden, so the first open is fast, usually starts it while the main screen does its heaviest render (first list, thumbnails). Move that start later:

1. Find every place that makes the window ahead of time. They are often several (for example a tray click handler and a shortcut registration, both set when `<HomeScreen>` opens). Delaying only one does nothing when another runs first and the creation is memoized (`_creation ??= _create()`).
2. Route them all through one helper. On Windows, start a `Timer` there instead of creating at once:

```dart
void _prewarmSecondWindow() {
  if (!Platform.isWindows) {
    unawaited(_secondWindowOrCreate());
    return;
  }
  if (_secondWindowCreation != null) return;
  // Restart on each call: a screen opened again is in its own first render.
  _warmupTimer?.cancel();
  _warmupTimer = Timer(const Duration(seconds: 3), () {
    _warmupTimer = null;
    // Skip when the screen that wanted it closed meanwhile.
    if (_stillWanted) unawaited(_secondWindowOrCreate());
  });
}
```

3. An open before the timer fires still creates the window on demand, so the delay costs only a slower first open in that case.
4. Do not stop at "the next frame ended" (`endOfFrame`): the raster thread can lag the UI thread by a frame. A fixed delay or an idle check (re-arm while `SchedulerBinding.instance.hasScheduledFrame`, with a cap) are both heuristics. The idle check is an untested idea.
5. In the changelog and docs, say "makes this rarer". It is not checked on a device until it is. Count freezes before and after on a real Windows machine.

## The fix that removes it

Use one engine: Flutter's multi-view or multi-window support where the Flutter version offers it on Windows, or show the popup inside the main engine's window. Check what the current Flutter release supports on Windows before choosing, since the multi-window API was still moving as of this check.

## Testing on Windows

- With a single-instance plugin (`windows_single_instance`), `flutter run -d windows` was seen to exit by itself (2026-11, reason not checked). Run the built `build/windows/x64/runner/<Debug|Release>/<app>.exe` directly instead.
- Opening and closing the second window many times does not test the start, because the engine is made once and kept. Restart the app many times and vary when the first open happens (before and after the delay).
- Also test the second window open while the main window redraws (new data arriving, an animation), since that is the case that fails most.
- Over SSH a GUI app has no desktop session. Start it with `schtasks /create /it` and `schtasks /run`, and read crashes from the Application event log (id 1000, Windows Error Reporting names the faulting module).
