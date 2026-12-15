---
name: flutter-windows-second-engine
description: A second Flutter engine on Windows (desktop_multi_window, a second FlutterViewController for a popup, picker or overlay window) can freeze or crash the app, with "EGL Error: Context Lost (12302)" or 0xC0000005 when both engines draw. Covers why (unsupported by the Windows embedder, one ANGLE display per process), what the renderer choice changes, the fix on stable (a second view on the same engine via FlutterDesktopEngineCreateViewController, with its teardown, focus, start-hidden and threading pitfalls, a popup kept hidden and revealed without a stale frame, and the same on macOS through a private flag), how to lower the odds when an engine is made ahead of time (delay it past the first render, route every prewarm through one helper) and the fix that removes it (one engine). Use when adding a second window to a Flutter Windows app, debugging an intermittent Windows freeze with EGL errors, or reviewing code that creates engines.
---

# A second Flutter engine on Windows

## What is known

- Checked 2026-11-16: flutter/flutter#138248 ("[Windows] Desktop application crashes when second Flutter view is created") is closed `r: invalid`. Desktop triage: "we don't currently support multiple engines in the windows embedder, so this use case is unsupported." Its repro: a main window repainting often, a second `FlutterViewController` created from the platform thread, an intermittent crash inside ANGLE.
- Seen 2026-11 on Flutter 3.50 with `desktop_multi_window` 0.3.1: the app freezes at times, with the log full of `[ERROR:...windows/egl/egl.cc(57)] EGL Error: Context Lost (12302)` (12302 is `0x300E`, `EGL_CONTEXT_LOST`). It happened with both Impeller and Skia.
- `desktop_multi_window` 0.3.1 builds the second `FlutterViewController` inside `WindowController.create`, on the platform thread (per a source read, 2026-11-16).
- Each engine has its own EGL context on the same default EGL display (per a read of the 3.50 embedder's `egl/manager.cc`, not checked again). So write "loses its context", not "the shared context".

- Each engine creates its own `egl::Manager`, but ANGLE caches the EGL display per process (3.50 `egl/manager.cc`, comment "ANGLE caches displays per process"), so all engines share one ANGLE display and one D3D11 device. `EGL_PLATFORM_ANGLE_DISPLAY_KEY_ANGLE` is part of that cache key; a key per engine might give each its own display (source read only, not tried).

### Measured with a repro (2026-11-17)

A runner with two `FlutterViewController`s and no plugins (a minimal repro project, not published), Flutter 3.50.0 stable, Windows 10, one Intel iGPU, Release, 5 to 8 runs per cell, so the counts are rough:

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

Use one engine with two views. Measured 2026-11-17, Flutter 3.50.0 stable, same repro and machine: a second view on the main engine failed in 0 of 92 runs across every row above, Skia and Impeller, while the same build with two engines failed 8 of 8 right after.

Options as of that date:

- Flutter's windowing API (`RegularWindowController`, `PopupWindowController`, one widget tree): only on the master channel behind `flutter config --enable-windowing` (`features.dart` on master, beta and stable checked). Its Dart code ships in the stable SDK but is `@internal` and "will make breaking changes even in patch versions". Not for production yet.
  - Flutter 3.50 renamed it: `RegularWindowController` to `WindowController`, `RegularWindowControllerDelegate` to `WindowControllerDelegate`, `RegularWindow` to `Window`. The platform controllers (`WindowControllerMacOS` / `Win32` / `Linux`) still give `windowHandle` (analyzed 2026-11-29, Flutter 3.50.1).
- `desktop_multi_window` (0.3.1, Aug 2026, still the latest): one engine per window, so it has this problem.
- Single-engine packages, source read only, not tried: `multiview_desktop` (Windows, macOS, Linux) and `multiwindow_view` (Windows only). Both take over the runner's main view controller.
- In your own runner, on stable:
  - `flutter_windows.dll` exports `FlutterDesktopEngineCreateViewController(engine, &props)`. Its header (`flutter_windows_internal.h`) is not shipped, so declare it yourself. `props` is `{int width; int height;}` in physical pixels.
  - It adds a view (id 1, 2, ...) with its own child HWND to a running engine. Host that HWND in a top-level window with `SetChildContent`, and forward messages with `FlutterDesktopViewControllerHandleTopLevelWindowProc`.
  - To get the engine ref while keeping the template's `FlutterViewController`: send `PlatformDispatcher.instance.engineId` from Dart on a method channel, then call `FlutterDesktopEngineForId(id)` in the handler, which runs on the platform thread.
  - Dart: `runWidget(ViewCollection(views: [View(view: implicitView, child: app), View(view: second, child: popup)]))`, rebuilt from `didChangeMetrics`, which fires when a view is added. Text input follows the view (`view_id` in the text input client config), so a search field in the second view works.
  - Closing the second view: unparent its HWND (`ShowWindow(SW_HIDE)`, `SetParent(view, nullptr)`) before `FlutterDesktopViewControllerDestroy`, and do not pass `WM_CLOSE` to the engine, which treats it as a quit request. Without both, closing the view crashed the app (`0xC000041D` in `flutter_windows.dll`). Which of the two is needed was not narrowed down.
  - Destroy the view's controller before the main window destroys the engine, for example from a callback in the main window's `OnDestroy`. `~Win32Window` calls `Destroy()` after the subclass is gone, so destroy in the subclass destructor.
  - Main window first, or second first: both exited with code 0 after the steps above.
- Moving a popup from a second engine to a second view changes the app: one isolate, so the popup is a widget tree in the app's isolate, not a separate `main` with channels between engines. Plan that refactor, and move macOS too (below), so there is one Dart path.

### In a real app (2026-11-17, Flutter 3.50.0 stable)

A popup window moved from `desktop_multi_window` to a second view, Windows on Impeller, one machine: Release and Debug, 6 opens each while the clipboard changed every 250 ms and the main view redrew, plus 8 plain opens and 3 hidden starts. No crash, no `Context Lost`. Small counts, one GPU.

Pitfalls met on the way:

- The template's `Win32Window::SetChildContent` calls `SetFocus` on the child, even when the window is hidden. Made ahead of time and hidden, the popup then took the keyboard from the main window. Guard it with `if (IsWindowVisible(window_handle_))`.
- Focus between views: wrap the view not in use in `ExcludeFocus`, so keys go to the window in front. On close, the main view did not get focus back by itself; call `FocusManager.instance.rootScope.requestScopeFocus()` (on macOS from a post-frame callback, after the view is back in the focus tree). On Windows a text field that had focus in the main view before the popup opened is not focused again, only its view (not fixed).
- The engine keeps one `AppLifecycleState` for all its windows on Windows (3.50 `windows_lifecycle_manager.cc`: `hidden` when none is visible, `inactive` when none has focus, else `resumed`). So the popup open while the main window is hidden makes the app `resumed`. Check code that pauses work or skips notifications on it (source read, not logged at runtime).
- Impeller draws the first frame later than Skia. A runner that shows its window after the first frame (the template's `SetNextFrameCallback` then `Show()`) and Dart code that hides it for a start at login (`--hidden`) race: the Dart hide ran while the window was not yet shown and was lost, then the runner showed it. Seen on Impeller, not on Skia. Fix used: poll until the window is visible (every 200 ms, with a cap) and hide it then, stopping if a show is asked meanwhile. It can still flash for about 300 ms. Not tried: skip `Show()` in the runner when the argument is there (a window lookup that lists only visible windows would then not find it).

### macOS: a second view on stable (checked 2026-11-17, Flutter 3.50.0)

- `FlutterViewController(engine: engine, nibName: nil, bundle: nil)` adds a view to the running engine, but only with multi-view on. The switch, `-[FlutterEngine enableMultiView]`, is in `FlutterEngine_Internal.h`, not the public header, and must come before the first view; the main window's view is then no longer the implicit view (id 0). Plugins that take the implicit view as the app's view break (one force-unwraps it).
- What worked: keep the template's main view as the implicit view, then set the private flag after it, through KVC, guarded: `class_getInstanceVariable(FlutterEngine.self, "_multiViewEnabled")`, check its type encoding is `B` or `c`, `engine.setValue(true, forKey: "multiViewEnabled")`, then read it back. Setting a key the class lacks raises an Objective-C exception Swift cannot catch, hence the check first. Then check the new controller's `viewIdentifier` is not 0 before using it; if it is, give up (log it) instead of replacing the main view.
- A Flutter that renames the ivar leaves the app without the popup, not a crash. Mark it as a private entry point and move to Flutter's windowing API once it is stable.
- Keep a strong reference to the `NSWindow` you make for the popup: nothing else holds it.
- Make the view from a later run loop turn (`DispatchQueue.main.async`), not inside the method channel call that asks for it.
- Release and Debug: 3 opens each, typing reached the popup, focus back to the main window after the close.
- Screen readers (reported, not checked): a post on one-engine multi-window (Ferret, r/FlutterDev, read 2026-12-15) says VoiceOver reads only the implicit view. If true, it is one more reason to keep the main window implicit, and the second view is silent to VoiceOver. Check with VoiceOver on before relying on the popup for anything a user needs.

### A popup made once and kept hidden (both platforms, in a real app since 2026-11, Flutter 3.50)

- A hidden window draws nothing. Shown again, it displays its last frame for a moment (the previous open's content) before the new one.
- Before hiding: clear the popup's content and wait for that frame (with a cap, 300 ms used), so the next show does not start on old data.
- macOS: show the window at `alphaValue = 0`, have Dart signal once the new open is drawn (two frames after the content changed), then set `alphaValue = 1`. Keep two fallbacks so a lost signal never leaves it invisible: Dart reveals after 500 ms, native after 1 s. On Windows the app shows it at once, relying on the clear before hiding (whether a stale frame flashes there was not checked).
- Number each open and pass the number with show, reveal and blur. Drop a reveal or blur whose number is not the current open, so a late event from one open cannot close or reveal the next.

### Threading rules for the second window (both platforms)

- Never call an FFI plugin (nativeapi and similar) that moves, shows or focuses the second window. The Dart code waits inside the FFI call, and the window event the move or focus causes reaches the engine right there. With a second engine this corrupted the Dart heap and crashed later in a GC (seen 2026-10-30). Use a method channel instead.
- macOS: a channel handler runs after the Dart code returns, so window calls there are safe. Still post calls from native to Dart with `DispatchQueue.main.async`, not from inside a window notification.
- Windows: the UI and platform threads are merged, so a channel handler can run while the app's isolate is entered. Post every create, show, hide, move and focus of the second window to the message loop (a `PostMessage` of a private `WM_APP + n` that runs a queued task) and reply to the channel from there. Native calls to Dart are posted the same way.

## Several full windows on one engine (reported, not tried)

From the Ferret post above (a macOS menu bar app with a popover, a full window and panels, all views of one engine, read 2026-12-15). Not tried here:

- Each window gets its own `Navigator`. An app-wide `GlobalKey` forwards to the navigator of the window in front, so a page opens where the user looks.
- Drags pass `View.of(context).viewId`, so the native side knows which window they start from.
- `ViewAnchor(view: ViewCollection(...), child: app)` hangs extra windows off the main tree, so they inherit every provider without lifting them above `runWidget`.
- Before a window closes, pop its navigator to the first route. Otherwise code awaiting a dialog shown in it waits forever.

## Testing on Windows

- With a single-instance plugin (`windows_single_instance`), `flutter run -d windows` was seen to exit by itself (2026-11, reason not checked). Run the built `build/windows/x64/runner/<Debug|Release>/<app>.exe` directly instead.
- Opening and closing the second window many times does not test the start, because the engine is made once and kept. Restart the app many times and vary when the first open happens (before and after the delay).
- Also test the second window open while the main window redraws (new data arriving, an animation), since that is the case that fails most.
- Over SSH a GUI app has no desktop session. Start it with `schtasks /create /it` and `schtasks /run`, and read crashes from the Application event log (id 1000, Windows Error Reporting names the faulting module).
