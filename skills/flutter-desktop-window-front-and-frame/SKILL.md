---
name: flutter-desktop-window-front-and-frame
description: Two desktop window problems in a Flutter app with a tray icon. The macOS window opens or stays behind other apps when the Dock icon is hidden (accessory activation policy), and the window forgets its size and position between launches on macOS, Windows and Linux. Use when "the window is covered by other windows", "the window does not come to the front", or "remember window size and position".
---

# Desktop window: in front, and where it was

Written 2026-12-29 with Flutter 3.50, nativeapi 0.6.3, win32 6.4. The macOS parts were checked with small AppKit probe apps on macOS 26.6. The Windows and Linux parts are unit tested only, **not verified** on those systems.

## macOS: hiding the Dock icon sends the window behind

- `NSApp.setActivationPolicy(.accessory)` deactivates the app. Its open window then goes behind the next app's window. An app that applies a saved "hide the Dock icon" setting right after launch hits this on every start.
- Fix: before the switch, note whether the window is visible and focused. After it, order the window front and activate the app again. Do it only when it was in use, or a background start steals the focus.
- Reproduce it with a 30-line AppKit app (window, activate, switch policy, print `NSApp.isActive`), not with the real app.

## Remember the frame

- **macOS**: `setFrameAutosaveName("MainWindow")` in the runner's window class, after the default frame is set. It restores the frame and moves an off-screen one back onto a screen. No Dart code.
- **Windows**: save `GetWindowPlacement`'s normal rectangle, restore with `SetWindowPlacement` before the window is shown.
  - Call it twice when the target screen has another scale: the first call moves the window and changes its DPI, the second sets the size
  - Called on the UI thread before the first frame, it can wait on Flutter's own resize handling. Running it in `Isolate.run` avoids that
  - Clamp to the work area of a screen that is still there
- **Linux**: save the content size and the position. Wayland ignores the position, only the size comes back.
- Save after moves and resizes with a debounce (500 ms), not only on quit: a crash or a shutdown skips the quit path.
- `Rectangle` exists in dart:math, win32 and nativeapi: import one with a prefix.
