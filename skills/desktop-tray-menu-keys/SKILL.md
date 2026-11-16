---
name: desktop-tray-menu-keys
description: Keys that run tray (system tray, menu bar status item) menu items while the menu is open, on macOS and Windows, and reading Option/Alt on a tray icon click. Covers why an accelerator set through a cross-platform menu API (nativeapi / cnativeapi) does nothing in a Win32 popup menu, why Ctrl+letter cannot work there without a hook, and the fix that needs no native code (Win32 access keys in the label), with localized labels and `&` escaping. Use when adding shortcuts to a tray or context menu in a Flutter (or other) desktop app, or when menu keys show but do not run on Windows.
---

# Tray menu keys on macOS and Windows

## What is known

- macOS: a status item menu (`NSMenu`) runs an item from its key equivalent while the menu is open. Cmd+letter set as the item's accelerator works (checked 2026-11-16, macOS, nativeapi 0.6.0: Cmd+O and Cmd+Q ran their items). A plain letter there only jumps to the item that starts with it (type select), so keep Cmd on macOS.
- nativeapi 0.6.0 (cnativeapi, Win32 backend): `MenuItem::SetAccelerator` only stores the value. It draws nothing and runs nothing (source read 2026-11-16, `menu_windows.cpp`). The WinUI3 backend is off unless built with `NATIVEAPI_ENABLE_WINUI3`.
- The Win32 popup menu (`TrackPopupMenu`) runs its own modal loop. In that loop the keys are arrows, Enter, Esc and access keys. Ctrl+letter is not handled, and nativeapi adds no hook (source read, 2026-11-16). Making Ctrl+letter work would need a `WH_MSGFILTER` hook (`MSGF_MENU`) in the runner, then `EndMenu` and a call back to Dart. This was not built or tested.
- Access keys work: a `&` before a letter in the item's label. Typed alone while the menu is open, the letter runs the only item that has it and closes the menu (checked 2026-11-17, Windows 10, Flutter 3.50, nativeapi 0.6.0, with O, R and Q).
- nativeapi passes the label straight into `MENUITEMINFOW.dwTypeData`, so `&` in the label is read by Windows (source read, `MenuItem::SetLabel`).

## The fix: access keys on Windows, Cmd on macOS

1. Keep one map from command to letter, for example `open: 'o', refresh: 'r', quit: 'q'`. Pick letters that no other item in the same menu uses.
2. On macOS, set the accelerator with Cmd only.
3. On Windows, build the label:
   - double every `&` in the words first, so a literal `&` (for example in a status or error line) shows as one and is not read as an access key;
   - put `&` before the first match of the letter in either case;
   - Windows underlines access keys only when the user turned on "Underline access keys" or opened the menu by keyboard. So also add `\t` and the letter: text after a tab shows at the item's right edge, and a tab part is not read for access keys;
   - when the translated words lack the letter (Japanese, or Vietnamese "Thoát" for Quit), add ` (&Q)` after the words, as Windows apps in those languages do, and no tab part (it would repeat the key).

```dart
String windowsMenuLabel(String words, String? key) {
  final label = words.replaceAll('&', '&&');
  if (key == null) return label;
  final upper = key.toUpperCase();
  final at = label.indexOf(RegExp('[$key$upper]'));
  if (at < 0) return '$label (&$upper)';
  return '${label.substring(0, at)}&${label.substring(at)}\t$upper';
}
```

Use the same label when an open menu's items are updated in place, or the access key goes away on the first update.

Test it in plain Dart: English, a translation with the letter, one without it, and a label with `&` before the letter (`R&D Quit` gives `R&&D &Quit\tQ`).

## Option/Alt on a tray icon click

nativeapi's tray click event carries no modifier keys. Read them when the click arrives:

- macOS: `NSEvent.modifierFlags.contains(.option)`, through a method channel.
- Windows: `GetAsyncKeyState(VK_MENU) & 0x8000` (package `win32`). Do not use `GetKeyState`: the app is in the background, so the state its own messages saw can be old.

Checked 2026-11-16 on macOS and 2026-11-17 on Windows 10 (Option or Alt plus a left click opened the app window).

## Not verified

- Whether Windows also matches an item without `&` by its first letter. If it does, a key shared with such an item (R and "Resume Sync") would only select, not run. Choose letters that avoid that.
- With a layout that has no Latin letters (Russian), a Latin access key is not typed. That user needs the mouse or the arrow keys.
- That the WinUI3 backend would show `&` and `\t` as plain text, so this label would be wrong there.
