---
name: flutter-try-without-account-demo
description: A "Try It First" demo mode for a Flutter app that needs an account: the real screens and repositories run with no sign-in, in memory, for one session, and features that need an account ask to sign in. Use when reviews or funnel data show people leave at the login screen, when adding a guest or demo mode to a Riverpod app, or when testing such a mode. Covers a separate ProviderContainer per session, in-memory backends, a sign-in gate, a remote kill switch, a platform where auto-capture starts off, and widget-test traps (fake time vs. a real in-memory database, a Completer made in setUp).
---

# Try without an account: a demo mode

Checked on Flutter 3.50.1, flutter_riverpod 3.4.3, sqflite_common_ffi 2.4.5 (2026-11-23), in an app whose data is synced and end-to-end encrypted, so it needed an account before anything showed.

## When

- A review says "not willing to log in to test", or analytics show most installs stop at the login screen.
- Prefer a demo (nothing persists, nothing to migrate at sign-in) over a local-only mode, until the demo's numbers say people want to keep data with no account.

## Design that worked

1. **Reuse the real stack.** Use the real repositories, view models and screens over in-memory parts. Do not write a second implementation of search, pins or delete.
2. **One parentless `ProviderContainer` per session.**
   - Swap it in above the app with `UncontrolledProviderScope(key: ValueKey(sessionNumber), container: ...)`.
   - A new key per session makes nothing from one session reach the next.
   - A nested `ProviderScope` does not work unless every provider declares `dependencies`: the ones you did not override resolve in the root container.
   - Dispose the container first, wait a short settle for work the screens left running, then close the database.
3. **Overrides in that container:**
   - The local database: `sqflite` `inMemoryDatabasePath`. Native sqflite never shares `:memory:` with the real file database. It is one per process, so the next session must wait for the previous one to close.
   - Secure storage and preferences: map-backed fakes, seeded read-only from the real theme and language.
   - The blob or image cache: a map with a cap (for example 20 images).
   - Remote data sources: reads answer empty, writes throw.
   - Auth: signed in and unlocked at once. Sign-out, PIN reset and account delete leave the demo.
   - Deep links, widget or shortcut actions, push, the notification plugin, the update check: inert. They stay with the real app; one plugin instance per app means its tap handler is the real container's.
   - An `isDemoProvider` that is true only there.
4. **Sync starts paused.** What the user copies or creates is kept here and shown as not synced, which is true. No in-memory server is needed.
5. **A sign-in gate.** One function shows a dialog (Not Now, Sign In) when the container is a demo. Call it at each entry point that needs an account.
   - For a settings section that needs an account, keep it visible but wrap it in:
     - `AbsorbPointer` + `ExcludeFocus` + `ExcludeSemantics` for the child,
     - and one `Semantics(button: true, label: ..., onTap: gate)` + `GestureDetector(onTap: gate)` around it.
   - Without `ExcludeSemantics`, a screen reader still reaches the controls under the absorber.
   - A row that only explains (what encryption means, a help dialog) can stay open in a gated section (done 2026-11-27, Flutter 3.50.1, checked on an Android phone). Let the section gate its own rows instead of being wrapped whole: the open row as it is, and the account rows in one gated `Column` with dividers drawn between them, so a screen reader still finds one sign-in button, not one per row.
6. **A note on Home** says it is a demo and nothing is saved or synced, with Sign In.
7. **A kill switch.** Combine a build constant with a remote config value that can only turn it off. Show the entry only on platforms where the demo is supported (desktop tray and hotkey code usually belongs to the real container).
8. **Analytics.** Log "demo started" and "demo ended for sign-in" from the real container. The demo container's analytics are no-ops.

## Trap: a platform where auto-capture starts off

If the app captures input automatically (clipboard watching, a sensor, an import) and that default is off on one platform, a paused demo there may have no way to add anything once manual "send" actions are gated.

- Fix: let the manual actions run in the demo, routed through the same "kept here only" path that a paused capture uses, with no push after.
- Test the demo smoke test on each platform: `variant: const TargetPlatformVariant({TargetPlatform.android, TargetPlatform.iOS})`.

## Trap: a dedupe claim that outlives a delete

If the engine remembers the last item it kept (to skip repeats) and only a history reload clears that memory, then "keep X, delete it, keep X again" saves nothing and still reports success. A demo hits this all the time.

- Clear the claim of a kept item when the reloaded history is empty, or when its id is no longer the newest row.
- Check first that the capture source has its own last-seen memory. Otherwise, clearing the claim makes the unchanged source get captured again.

## Widget-test traps (verified)

- **A real in-memory database answers outside fake time.** `sqflite_common_ffi` work does not complete under `pump`. Pump the real app in a loop until the screen shows and nothing is scheduled:

```dart
Future<void> settle(Finder shown) async {
  bool busy() => shown.evaluate().isEmpty || tester.binding.hasScheduledFrame;
  for (var i = 0; i < 100 && busy(); i++) {
    await tester.runAsync(() => Future<void>.delayed(const Duration(milliseconds: 20)));
    // Advance fake time too: pump() with no duration never ends an animation.
    await tester.pump(const Duration(milliseconds: 20));
  }
}
```

- `pumpAndSettle` after a scroll that builds sections reading the database can time out for the same reason. Use the loop above instead.
- **A `Completer` created in `setUp` does not complete inside `testWidgets`' `pump`.** It belongs to a different zone than the test's fake async. Create the fake that owns it inside the test or inside the override closure.
- **The clipboard in a widget test:** mock `SystemChannels.platform` and answer `Clipboard.getData` with `{'text': ...}`. Reset it in `addTearDown`.
- **Plugins with no test side** (for example a connectivity event channel) throw `MissingPluginException`. Mock the stream handler with `MockStreamHandler.inline(onListen: (_, _) {})`.
- **Tapping a gated section:** tap its gate ancestor (`find.ancestor(of: find.byType(Section), matching: find.byType(Gate))`), not the absorbed child. The absorbed child gives a "would not hit test" warning. When the section gates its own rows, find the gate as a descendant of the section instead.

## Not verified

- How the demo changes store review outcomes, or how many demo users then sign in. Read the analytics events after a release.
