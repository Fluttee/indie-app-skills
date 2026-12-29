---
name: flutter-riverpod-3-gotchas
description: Traps of Riverpod 3's automatic retry of failed providers in a Flutter app. A FutureProvider whose read throws is retried for about 38 seconds, `ref.read(provider.future)` waits through all of it, and the UI shows loading with an error underneath. Use when a write path (delete, upload, send) awaits a settings provider, when a test hangs or times out after a provider read fails, when a screen shows "Loading…" forever after an error, or when moving from Riverpod 2 to 3. Also covers a ticking clock provider (countdowns, day rollover) on hidden tabs and in widget tests, per-user data that survives a sign-out, awaiting a stream in a widget test, using a widget's ref after an await once the screen is gone, a fake repository's fail-once flag missed by a provider that builds twice, and a mocktail trap when a method gains a named parameter with a default, and a widget test that pumps a `ProviderScope` again with new overrides that are not read. Also: a paused clock provider read by resume-time work (sync on return) still says yesterday, and running a one-time side effect (mark as read) when a provider first has data, and an autoDispose notifier override that returns one fake instance throwing "already associated with another provider". Also: why `asData` is null during some reloads while `.value` keeps the old value. Also: `container.read(p.future)` hanging because nothing listens to the provider, and a notifier field that keeps a "closed" flag across rebuilds, and a keep-alive provider that watches an autoDispose view model and keeps it (and its per-session work) alive after the screen closes or the user signs out. Also: starting a timer from an async setting without a race, and overriding a FutureProvider with a value in tests. Also: a notifier method that reads a provider built from that notifier throws `CircularDependencyError` in the app while tests that override the read provider pass.
---

# Riverpod 3 gotchas

Riverpod 3 retries a provider whose build throws. That is good for a screen that reads from the network. It is a trap for a write path that awaits a provider to read a setting, and for UI code written for Riverpod 2.

Checked on riverpod 3.4.3 and flutter_riverpod 3.4.3 (2026-11-07), against the source and in tests.

## Retry rules (verified in the source)

- `ProviderContainer.defaultRetry`: at most 10 retries, delays of 200 ms doubling up to 6.4 s. That is about 38 s in all before the provider settles on an error.
- No retry when the error is an `Error` (`TypeError`, `StateError`, ...) or a `ProviderException`. An `Exception` (I/O, platform channel, keychain) is retried.
- While retrying, the state is `AsyncLoading` that carries the error: `isLoading` and `hasError` are both true.
- Per provider: `FutureProvider(..., retry: (count, error) => null)` turns it off. Per container: `ProviderContainer(retry: ...)` or `ProviderScope(retry: ...)`.

## 1. A write path must not await `provider.future` for a setting

Seen: a delete use case read an on/off setting with `await ref.read(settingProvider.future)`. When the storage read threw an `Exception`, the delete waited about 38 s, and a test timed out at 30 s.

Fix, one of:

- Read the source directly in the closure the use case gets: `() => ref.read(storageProvider).getSetting()`, and treat a failure as the safe default (usually off). The provider stays for the settings screen, which invalidates it after a save.
- Or give that provider `retry: (_, _) => null`, if nothing else needs it retried.

Also check any `await ref.read(x.future)` in code that runs on a user action or in the background: upload, send, sync, dispose.

## 2. UI: check `hasError` before `isLoading`

A screen written as `if (isLoading) spinner else if (hasError) message` shows the spinner for the whole retry window, and again on each retry. Check the error first:

```dart
final value = async.asData?.value;
if (value != null) {
  // show it
} else if (async.hasError) {
  // "Not available right now", also while it is tried again
} else {
  // loading
}
```

A widget test that overrides the provider with a failing future sees this at once: it expects the error text and finds the loading text.

### `asData` while a provider reloads

Checked in the source of riverpod 3.4.3 (2026-11-26, `element.dart` `asyncTransition`, `async_value.dart` `copyWithPrevious`), not in a test:

- `ref.invalidate(p)` and `ref.refresh(p)` (`asReload: false`, the default) keep the old value as an `AsyncData` with `isLoading` true. `asData?.value` still has it, so a row shown from it (for example re-read on app resume) does not blink.
- A rebuild because a watched provider changed, or `ref.invalidate(p, asReload: true)`, gives an `AsyncLoading` that carries the old value. `asData` is null there, while `.value` still has it. Use `.value` when the widget must keep showing the old value through that kind of reload.

## 3. Tests

- A test that hangs right after a provider read fails: look for an awaited `.future` (rule 1) before raising the timeout.
- Not verified: a retry timer left pending when a widget test ends may fail it with "A Timer is still pending". Override providers that touch platform channels (secure storage, preferences) in widget tests, so they do not throw and retry in the first place.

## 5. A ticking clock provider (countdown, "resets in", day rollover)

Checked on riverpod 3.5.0 (2026-11-10): `flutter_riverpod` pauses a widget's subscriptions while the widget is not visible (`consumer.dart`, `sub.pause()`), for example a tab kept alive by an indexed stack.

- The same holds under a route pushed over the screen (its `TickerMode` turns off): a `ConsumerWidget` there does not rebuild for a provider change until the route on top is popped. Checked on flutter_riverpod 3.5.0 (2026-11-20) in a widget test: a change made while covered reached the widget only after `pop`. Work started from a rebuild (a delayed "done" step) therefore starts on return. A dialog likely leaves the route below visible and its `TickerMode` on (not verified): there, check `ModalRoute.of(context)?.isCurrent`.
- Build the stream with `Stream.periodic`, which stops its timer while paused. Do not add from a `Timer.periodic` inside `Stream.multi` or a `StreamController`: the timer keeps running and the paused stream buffers every tick (read from the source, not measured in a run).

```dart
final clockProvider = StreamProvider<DateTime>((ref) async* {
  yield DateTime.now();
  yield* Stream.periodic(const Duration(seconds: 1), (_) => DateTime.now());
});
```

- Day rollover: derive the day with `select`, so data providers reload once a day, not every second: `ref.watch(clockProvider.select((n) => n.value?.<day>))`, and `ref.watch` that day provider in the data provider. Without it a stream that emits once keeps showing yesterday until a restart.
- The same applies when the server returns "today" in the payload (a day N of M, a "tested today" count). A tab in a stateful shell keeps its autoDispose provider alive all night, so the screen shows the server's day from the last load, while screens that use the clock provider show the new day. Watch the day provider there too, and invalidate the provider in pull to refresh. Seen 2026-11-28 on flutter_riverpod 3.5.0, on an Android phone left open overnight.
- Widget tests: a periodic timer means `pumpAndSettle` never settles. Override the clock in every test that builds the screen: `clockProvider.overrideWith((ref) => Stream.value(fixedNow))`, or a `StreamController` to step the time.
- Do not read this provider's value in work that runs on resume (sync, upload, a report for "today"). Checked on flutter_riverpod 3.5.0 (2026-11-13), in a widget test that failed before the fix: after a night in the background the paused stream still holds yesterday, so `ref.read(clockProvider).value` and the derived day are stale until a widget listens again. Give that work the real time through an overridable provider, and override it with the fixed time in tests:

```dart
final nowProvider = Provider<DateTime Function()>((ref) => DateTime.now);
// in the sync: final now = ref.read(nowProvider)();
```

  Also reload a day-keyed provider in that work when its day is older than the real one: `ref.invalidate(planProvider)`, then read it again.
- A load error with its own Try again button: set `retry: (_, _) => null` on that provider, or the error card shows while retries run in the background (section "Retry rules"). Test it by pumping a minute after the error and checking the repository was not called again.

## 6. Per-user data must reload when the user changes

Checked on flutter_riverpod 3.5.0 (2026-11-10), in a test that failed before the fix: a plain `StreamProvider` or `FutureProvider` is not auto-dispose, so under the app's root `ProviderScope` it keeps its value across sign-out and sign-in. If its repository provider does not watch auth, the next account sees the previous account's list until something re-listens.

- In each provider that loads the signed-in user's data, watch only the user id: `ref.watch(currentUserProvider.select((u) => u.value?.id))`. A token refresh then does not reload anything.
- Make per-item providers (`.family`, keyed by id) `autoDispose`, so they do not pile up and they load fresh each time the detail screen opens.
- Test it with a `ProviderContainer`: listen to the provider, sign out on the fake auth, `pumpEventQueue()`, and check that the repository was listened to again.

## 7. Awaiting a stream inside `testWidgets` can hang

Seen 2026-11-10 with flutter_test on Flutter 3.47.7: `await repo.watchAll().first` in a `testWidgets` body (a fake repository whose stream is built with `Stream.multi`) never finished, and the test hit the 10 minute timeout. The test body runs in fake async, so that delivery waits for a pump that never comes.

- Wrap the read: `await tester.runAsync(() => repo.watchAll().first)` (it returns a nullable value).
- Or check the screen instead of the repository.
- Run new widget tests with `flutter test --timeout 60s`, so a hang fails in a minute, not ten.

## 8. `ref` after an `await` in a `ConsumerState` throws once the screen is gone

Checked in the source of flutter_riverpod 3.5.0 (2026-11-10, `consumer.dart`, `_assertNotDisposed`): `ref.read`, `ref.watch`, `ref.refresh` and `ref.invalidate` on a widget's `ref` throw a `StateError` when `context.mounted` is false. Not reproduced in a run.

- Typical case: a button calls a write, the user leaves the screen while it runs, then `ref.invalidate(listProvider)` after the `await` throws. A `try` that only catches the repository's exception does not catch it.
- Fix: take the container before the `await` and use it after: `final container = ProviderScope.containerOf(context, listen: false);` then `container.invalidate(listProvider);`. It stays valid after the screen is gone, so the list still reloads.
- Anything that needs `context` (snack bar, navigation) still goes after `if (!mounted) return;`.
- A confirm dialog before the write: set the busy flag before `showDialog`, not after it closes. Otherwise two quick taps open two dialogs and the second write fails on the server.

## 9. A "fail the next call" flag in a fake repository can miss

Seen 2026-11-10 on flutter_riverpod 3.5.0, Flutter 3.47.7: a screen's `FutureProvider` (watching the user id with `select`) ran twice when the screen first opened, a mount and then a rebuild. A fake with `failNext` threw on the first run, the rebuild succeeded, and the test never saw the error card. Why it rebuilt was not confirmed.

- Make the failure stay until the test clears it, keyed by method: `fake.failing['loadItems'] = Failure.unknown;` then `fake.failing.clear();` before tapping Try again.
- A single `failNext` shared by all methods also hits whichever call runs first (a side provider on the same screen), not the one under test.
- The same rebuild drops state. Seen 2026-11-13 on flutter_riverpod 3.5.0: a `Notifier` holding a status ("last send failed") and a `Provider` holding an object with a "sent once" flag both watched the user id, and both were built again right after the first screen's work set them, so the banner never showed and the flag was lost. Do not watch the user id in a provider that only holds state the app sets. Key such a flag by the user id read at use time instead: `(ref.read(userIdProvider), day)`.
- Per-user state set by async work (a list the first sync finds) without leaking to the next account: store `(userId, value)` in a `Notifier` that watches nothing, and expose it through a `Provider` that watches both and returns the value only when the ids match. Read the user id when the work finishes, not when it starts: on the first screen's first sync it was still null. Checked 2026-11-28 on flutter_riverpod 3.5.0 in a widget test: watching the user id in the `Notifier`, or reading the id at the start, both lost the value.

## 10. Pumping a `ProviderScope` again keeps the first overrides

Checked on flutter_riverpod 3.4.3 (2026-11-11), in a widget test that failed before the fix.

- A test helper that calls `tester.pumpWidget(ProviderScope(overrides: [...], child: ...))` twice in one test, with different `overrideWith` factories, gets the same scope element both times. The providers already built keep the first state, so the second pump tests the first setup and an `expect(findsNothing)` passes for the wrong reason.
- Fix: `ProviderScope(key: UniqueKey(), overrides: [...])` in the helper, so each pump makes a new container.

## 11. A one-time side effect when a provider first has data

For example "mark as read" when a detail screen opens. Checked on flutter_riverpod 3.5.0 (2026-11-13), in widget tests.

- Do not schedule it from `build()` with `addPostFrameCallback` behind an "already sent" flag. It adds a callback on every rebuild (each keystroke in a text field on that screen).
- Listen once in `initState`:

```dart
ref.listenManual(detailProvider(id), (_, next) {
  if (next.value case final item?) {
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (mounted) _markRead(item);
    });
  }
}, fireImmediately: true);
```

- `fireImmediately` covers a provider that already has data (still cached from a list), where no change would come.
- The post-frame step is there because `_markRead` invalidates other providers. Not verified that invalidating inside the listener itself would fail.

## 12. A cached list goes stale when a push says it changed

A keep-alive `FutureProvider` list (no realtime) keeps the value it read at start. When the server changes that data and sends a push, the screen still shows the old state, and a detail page that picks its item from the list says the item does not exist. Seen on a phone and fixed on flutter_riverpod 3.5.0 (2026-11-24), checked with widget tests and on the phone.

- In the provider that receives pushes, invalidate the lists the push is about: on a push while the app is open (by the push's kind), and on every tapped push before navigating (a tap payload often has only an id and a route, and the push may have come while the app was in the background).
- Share the list of providers between widgets and providers with one helper: `void _reload(void Function(ProviderOrFamily) invalidate)`, called with `ref.invalidate` from a `WidgetRef` or a `Ref` (`ProviderOrFamily` comes from `package:flutter_riverpod/misc.dart`). An autoDispose family in that list only reloads where a screen still watches it.
- Invalidate before `router.push`: the new page's autoDispose provider then awaits `.future` of the rebuilt list, not the cached one.
- Test: load the list, add an item to the fake repository, then send the push or the tap, and check the new item shows. Check the test fails without the fix.

## 13. An autoDispose notifier override that hands back one instance

A widget test overrides an autoDispose `NotifierProvider` with a fake it keeps in a variable: `myViewModelProvider.overrideWith(() => fake)`. A sheet or dialog then calls `ref.read(myViewModelProvider.notifier)` in `initState` (to load data), and nothing watches the provider yet. The provider is disposed after that read, built again on the next watch, and the factory returns the same `fake`: Riverpod throws "Notifier instance already associated with another provider". Seen with flutter_riverpod 3.5.0 (2026-11-25), in widget tests.

- In the test, keep the provider alive as the app does: make the test's home a `Consumer` that watches the provider (the screen that opens the sheet watches it in the app).
- Or return a new fake from the factory each time, and reach it through `container.read(provider.notifier)` (not tried yet).

## 14. A provider nobody listens to: `container.read(p.future)` can hang

Checked on riverpod 3.4.3 (2026-12-03), in a `ProviderContainer` test that timed out before the fix.

- An `AsyncNotifier` whose `build` watches other providers was read with `await c.read(p.future)` and nothing listening. A watched provider changed (a stream emitted), the rebuild did not run while unlistened, and the future never completed: 30 s timeout, then "disposed during loading state" on teardown.
- In tests, listen first, as the widget that shows it does in the app: `c.listen(p, (_, _) {}); await c.read(p.future);`.
- An async `build` that returns early while a watched provider is still loading (`if (other.isLoading) return null;`) completes `.future` with that early value. A test that wants the real answer awaits the other provider's `.future` first.

## 15. A notifier's own fields survive its rebuilds

Checked on riverpod 3.4.3 (2026-12-03), in a test that failed without the field.

- A rebuild runs `build` again on the same `Notifier` / `AsyncNotifier` instance, so a field set outside `build` stays. Fields `build` should clear, it clears at its start.
- Use it for a "closed" flag saved to storage: `dismiss()` sets the state to null and then awaits the write. A rebuild that lands before the write (a watched plan or entitlement changes) reads the old stored value and brings the notice back. Keep the closed key in a field too, and check it in `build` before storage.

## 16. A keep-alive provider that watches an autoDispose one keeps it alive

Checked on flutter_riverpod 3.4.3 (2026-12-06), in `ProviderContainer` tests that failed before the fix and from a server log in the app.

- Riverpod 3 no longer stops a plain `Provider` or `FutureProvider` from watching an `autoDispose` one. Once something builds the plain provider, it listens to the autoDispose one for the rest of the app's life, so the autoDispose provider is never disposed.
- Seen: a screen's autoDispose view model started per-session work in `build` (registering the device for the signed-in account). Two helper providers watched it: a history lock that the list watched, and a value a review prompt read once with `ref.read`. Both were plain providers, so the view model outlived the screen. After a sign-out and a sign-in in the same run, the screen reused the old view model, and its registration never ran for the new account.
- Fix: make every provider that watches an autoDispose provider autoDispose too. `ref.read` of an autoDispose provider from a keep-alive notifier is fine: it builds, returns the value and disposes once nothing listens.
- Find them: `rg -n 'watch\(\s*<name>Provider' lib` (also `.select(` forms), then check each match's declaration for `.autoDispose`.
- Test: override the autoDispose provider with a subclass whose `build` registers `ref.onDispose(counter)`. Listen to the helper provider (or read it), close the listener, `await container.pump()`, and expect the counter at 1.

## 17. Optimistic toggles (like, follow, save) kept in a notifier map

Done on flutter_riverpod 3.4.3 (2026-12-08), with `ProviderContainer` tests on a repository whose calls finish only when the test completes them.

- Pattern: a keep-alive `Notifier<Map<id, ({bool on, int count, bool pending})>>` beside autoDispose list providers. Rows call `apply(item)` to show the tap; the toggle sets the guess, saves, then sets the server count or puts the old value back and rethrows.
- Two quick taps race: both calls run, can land out of order, and the first failure's rollback overwrites the second guess. Ignore a tap while that id is `pending`.
- Clearing the map only on pull-to-refresh leaves old counts: an autoDispose list read again when the screen reopens still shows the count from the tap. Clearing it whenever one list loads is wrong too, because another list still cached (another sort, a home section) loses the tap. Rule that works without timestamps: a settled tap applies only while the row disagrees with it; once a read agrees (same `on`), the row's own count is newer and wins.
- Left open by that rule: a change made on another device shows only after a refresh.
- Run the save through the notifier's own `ref`, and in sheet helpers read the repository from `ProviderScope.containerOf(context)` before the first `await`, not from a row's `WidgetRef` (see 8).

## 4. Related mocktail trap: a new named parameter with a default

Not Riverpod, but it bites in the same change. When a repository method gains `{bool flag = false}`, mocktail records each call with the default filled in. So:

- An old stub `when(() => repo.delete(any()))` still matches calls that pass `flag: false`, but not `flag: true`. Calls with `true` then return null and fail in odd ways.
- Stub with `flag: any(named: 'flag')` where the value does not matter, and verify with the exact value where it does: `verify(() => repo.delete('id', flag: true))`.

Checked with mocktail 1.x (2026-11-07).

## 18. Sync code that needs an async setting (a timer's length)

Checked on flutter_riverpod 3.4.3 (2026-12-09), in `ProviderContainer` tests.

- A notifier that must start a `Timer` from a `FutureProvider` setting (an Undo window) can read it without waiting when it is loaded: `if (ref.read(p) case AsyncData(:final value)) { start(value); return; }`. Otherwise await `.future` once, with `.catchError` to the default.
- Guard the late answer with a counter: bump it on each call, and in the `.then` act only when `ref.mounted` and the counter is unchanged, so an older read does not restart a newer wait. Keep what the calls hand over (counts to report) in a field until the read lands, not in the closure, or the last call's value replaces the others.
- Give that provider (and any provider it watches) `retry: (_, _) => null`, so a failed read falls back at once (see "Retry rules").
- In tests, `FutureProvider.overrideWithValue` takes an `AsyncValue` in Riverpod 3: `p.overrideWithValue(AsyncData(x))` gives the sync path; `p.overrideWith((ref) => completer.future)` tests the late read, the fallback and the counter.

## 19. A notifier that reads a provider built from it: a cycle tests can hide

Checked on riverpod 3.4.3 (2026-12-20), on an iOS simulator (the app logged it) and in a `ProviderContainer` test that failed before the fix.

- Seen: a server-choice `AsyncNotifier` needed, in a method run on a user action, the repository of the server being left. It called `ref.read(repositoryProvider)`, but that provider watches the server notifier (its data source depends on the server). Riverpod threw `CircularDependencyError` at that `ref.read`, a `try` around the work swallowed it, and the step never ran on any device.
- Unit tests passed: they overrode `repositoryProvider` with `overrideWithValue(mock)`, which has no dependencies, so no cycle existed in the test container.
- Fix: a small holder provider that depends on nothing (`class Current { Repo? value; }`). The repository provider sets `ref.read(currentProvider).value = repo` when it builds and clears it in `ref.onDispose` (only if it still holds that instance). The notifier reads the holder, not the repository provider.
- Test the real shape: override the repository provider with `overrideWith((ref) { ref.watch(notifierProvider); holder.value = mock; return mock; })`, listen to it, then call the notifier method. Check that the test fails with the old `ref.read(repositoryProvider)`.
- Also log the caught error in such best-effort steps. Here the log line was how the bug was found.

## 20. `ref.exists(p)` is deprecated in flutter_riverpod 3.5.0

Checked 2026-12-24. The replacement is `ref.read(p.exists)` (same on a container). The deprecation message and the API comment say `provider.exist`, which is not the name: the getter is `exists`. It also works with `watch` and `listen`. Raise the constraint to `^3.5.0` in the same change.

## 21. A headless engine reads a provider before its async choice is known

Checked on flutter_riverpod 3.5.0 (2026-12-29), on an Android 13 phone, release build.

- Seen: a share handled by a background engine with the app closed was only queued the first time and went out with the next share. The app itself was fine.
- Cause: the repository depends on an `AsyncNotifier` that picks the server, and uses a "pending" data source that throws until it is known. The screens waited for that choice; the headless code read the repository right after start.
- Fix: in the headless entry, `await container.read(choiceProvider.future).timeout(limit)` before reading the repository. End the wait early enough that the work is still saved when the choice stays unknown.
- Test: give the choice from a `Completer`, expect no call before it completes and one after. Mocking the repository alone hides the bug.

## 22. A "5 minutes ago" clock that is late after the app comes back

Checked on flutter_riverpod 3.5.0 (2026-12-29), widget tests. The late label itself was reported on an iPad, not reproduced.

- A minute `StreamProvider` made with `Stream.periodic` stops while the system suspends the app, and Riverpod pauses it while its listeners are paused. Both leave the old time until the next tick, and reloading the rows does not refresh it.
- Fix: a `StreamController` that emits in `onListen` and `onResume`, on a `Timer.periodic`, and from `AppLifecycleListener(onShow, onResume)`. Skip the tick while `controller.isPaused`, or the ticks pile up.
- `timeago` 3.7.1 in Vietnamese says "một phút trước" (one minute ago) from the first second. Handle times under a minute yourself.
