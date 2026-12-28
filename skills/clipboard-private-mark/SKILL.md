---
name: clipboard-private-mark
description: How password managers mark a clipboard copy private on Android, iOS, macOS, Windows and Linux, how to read that mark without reading the data, and how to write a text with it in one write so clipboard history and managers skip it. Use when a clipboard sync, history or manager app should respect or carry the "private"/"concealed"/"sensitive" flag of a copy.
---

# The private mark of a clipboard copy

Written 2026-11-27. "Verified" means checked in code that built and ran on that date; the rest is from platform docs and conventions, not checked on a device.

## The marks

| Platform | Mark | Read without the data |
|---|---|---|
| Android | `ClipDescription` extras `android.content.extra.IS_SENSITIVE` = true | `clipboard.primaryClipDescription?.extras` |
| macOS | type `org.nspasteboard.ConcealedType` (nspasteboard.org) | `NSPasteboard.general.types` |
| iOS | same type | `UIPasteboard.general.types` (ObjC `pasteboardTypes`) |
| Windows | format `ExcludeClipboardContentFromMonitorProcessing` present, or `CanIncludeInClipboardHistory` with a DWORD 0 (also `CanUploadToCloudClipboard` 0) | `IsClipboardFormatAvailable`; open the clipboard only to read the DWORD |
| Linux (X11/Wayland, GTK) | target `x-kde-passwordManagerHint` with data `secret` (KDE convention, KeePassXC sets it) | `gtk_clipboard_request_contents` on that target; length 6 and `secret` |

- Android: the constant is named only from API 33, but extras exist from API 24. Use the string literal: code running below API 33 cannot name the constant, and apps set the mark on older versions too. Verified in Robolectric at SDK 24 and 33.
- In the background Android hides the clip: `primaryClipDescription` is null, so the mark reads as false, not "unknown".
- iOS: reading types should not show the "Allow Paste" prompt (only data reads do). Not verified on a device. Read the mark right before the text, so the worst case is no extra prompt.
- The mark is a hint, not a lock: Samsung Keyboard (One UI, Android 13) ignores the Android one and keeps the text in its clipboard history (checked 2026-11-27).

## Checking it on devices (2026-11-27)

- macOS: write a text with the concealed type from a script (`declareTypes` as below) and see the app pick it up as private.
- iOS simulator: `xcrun simctl pbinfo <udid>` lists the types of the simulator's pasteboard. The Simulator can also copy the Mac's pasteboard over, so before reading anything into the result, close the app on the simulator, copy on the Mac, and check the simulator's pasteboard stays the same (in the run checked it did, Xcode 27.1).
- Android: no adb command shows clip extras (`dumpsys clipboard` prints nothing on Samsung). Ask the app itself, for example by calling its "is private" method through the Dart VM service (`flutter-vm-drive`, "Call a method without expression evaluation"), and compare with a plain copy.

## Read order

Read the mark first, then the text, then the change count again. If the count moved, a copy landed in between and the mark may belong to the old one: read again on the next tick. For a one-shot read that cannot wait, take it as private (fails safe).

## Writing a text with the mark

One write, never "text first, mark after": a clipboard manager may grab the text in between.

- Android (verified, Robolectric, and on a Galaxy A22 with Android 13): `ClipData.newPlainText(label, text)` and set `clip.description.extras = PersistableBundle().apply { putBoolean("android.content.extra.IS_SENSITIVE", true) }` before `setPrimaryClip`.
- macOS (verified on macOS 26 with a named pasteboard): `declareTypes([.string, concealed], owner: nil)`, `setString(text, forType: .string)`, `setData(Data(), forType: concealed)`. Empty data returns true and keeps the type; a later plain write (`declareTypes([.string])`) drops it.
- iOS (checked on the simulator, Xcode 27.1: both types show in `simctl pbinfo`; not on a device): `UIPasteboard.general.setItems([[UTType.utf8PlainText.identifier: text, concealed: Data()]])`. Consider `options: [.localOnly: true]` to keep it off Universal Clipboard. Not verified: that a later `UIPasteboard.string = plain` drops the type.
- Windows (run 2026-12-28 on GitHub Actions, `windows-2022`): `OpenClipboard(hwnd)` with a real window (with `NULL`, `SetClipboardData` fails after `EmptyClipboard`), `EmptyClipboard`, `CF_UNICODETEXT`, then each marker as a real `GMEM_MOVEABLE` DWORD 0 block (a `NULL` handle means delayed rendering), `CloseClipboard`. Free a block only when `SetClipboardData` fails. Retry `OpenClipboard` a few times; another app may hold it.
- Linux GTK3 (not compiled or run yet): `gtk_clipboard_set_with_data` with `gtk_target_list_add_text_targets` plus the hint atom; the get callback serves `secret` (8-bit, typed with the hint atom) for the hint and `gtk_selection_data_set_text` for the rest; free the text in the clear callback, or yourself when `set_with_data` returns false.

## Rules

- Never mark an ordinary copy: Android keyboards show a sensitive one as dots (see `android-clipboard-sensitive-flag`).
- When the marked write fails, decide on purpose: write plain (the copy still arrives) or not at all. Say which in the docs.
- If the mark travels between devices, put it inside the authenticated encryption (for example its own AAD context, see `encrypted-row-binding`) so a server cannot add or drop it.
- Dedupe by text loses the mark when the same text was copied plain just before. Rare, and it fails toward "not marked".
- A plugin method that only some platforms implement: cache a `MissingPluginException` and stop asking, instead of throwing on every poll.

## Test the Windows part without a Windows PC

Checked 2026-12-28 on a GitHub-hosted `windows-2022` runner: `flutter test integration_test/<name>_test.dart -d windows` has a working clipboard there, so the real plugin can be tested.

- Copy from another process, as a password manager does: `powershell.exe -STA` with a small C# `Add-Type` that builds a WinForms `DataObject`, adds each mark as `SetData(name, false, new MemoryStream(BitConverter.GetBytes(value)))`, then `Clipboard.SetDataObject(data, true, 10, 100)`. A `MemoryStream` lands as raw bytes, so the DWORD reads back right
- Read the marks back from that process first, so a mark that was never written cannot pass for one that was not read
- Cover both ways: each mark alone, `CanIncludeInClipboardHistory` = 1 (not private) and a plain copy
- `GetClipboardSequenceNumber` is 0 until something is copied after boot. Copy once before the tests, and let the app handle 0 as "no count"
- On a Mac, the same check: an `NSPasteboardItem` with the text plus an empty `org.nspasteboard.ConcealedType`
