---
name: windows-clipboard-sequence-number
description: On Windows, GetClipboardSequenceNumber returns 0 while the process has no clipboard access, so a clipboard watcher must not take one 0 as "this platform has no change count" for good. Ask again later. Use when a desktop app (Flutter plugin or native) watches the clipboard with a change count and copies stop being detected on Windows until restart.
---

# Windows clipboard sequence number can be 0 for a while

Checked on 2026-11-21 against the Win32 documentation and a Flutter clipboard watcher's unit tests. Not reproduced on a Windows PC yet: which events take the access away (lock screen, a secure desktop such as UAC, a remote session) is not verified.

## What happens

- `GetClipboardSequenceNumber()` (winuser.h) returns the clipboard's change count, and 0 when the window station has no `WINSTA_ACCESSCLIPBOARD` access (Microsoft Learn, "GetClipboardSequenceNumber").
- A plugin that maps 0 to "not supported" (for example a Flutter method channel answering `NotImplemented`, seen in Dart as `MissingPluginException`) makes the watcher latch into its fallback mode for the rest of the session.
- In that fallback, a watcher that reads only text on each tick still syncs text, but anything that needs the count (image detection, skipping reads when nothing changed) stops for good.

## Fix

Treat a missing count as temporary: keep the fallback (read text every tick), and ask for the count again after a delay.

```dart
DateTime? _askCountAgainAt; // set while the count is missing

Future<void> _checkOnce() async {
  int? count;
  final askAgainAt = _askCountAgainAt;
  if (askAgainAt == null || !clock.now().isBefore(askAgainAt)) {
    try {
      count = await native.changeCount();
      _askCountAgainAt = null;
    } on MissingPluginException {
      _askCountAgainAt = clock.now().add(const Duration(seconds: 60));
      await pollTextOnly();
      return;
    }
  }
  // ... the usual count-based check
}
```

- A platform with no count at all then makes one failing channel call per delay, which is cheap.
- After the count returns, the first counted tick has no previous count: take its content as already seen, so an old clip is not sent again.

## Tests

- With `package:clock` and `testWidgets` (`tester.pump` moves the fake clock), answer the channel with `MissingPluginException`, then with a count, and check that the count is asked again only after the delay.
- Check that an image copied after the count returns is emitted. Both tests should fail on the latched version.
