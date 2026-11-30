# Serialising async calls without hanging the next test

Checked 2026-11-30 with Flutter 3.50.1 in widget tests.

## The trap

A class runs its changes one at a time with a chain of futures. When the chain is a `static Future` shared by every instance (so a second instance made at start waits for the first), the next `testWidgets` hangs or times out: the stored future was made in the previous test's fake-async zone, and that zone's timers and microtasks never run again.

## The fix

Key the chain by the object the instances share (the injected service), not by the class, with an `Expando`:

```dart
static final _last = Expando<Future<void>>();

Future<T> _queue<T>(Future<T> Function() change) {
  final run = (_last[_service] ?? Future.value()).then((_) => change());
  _last[_service] = run.then((_) {}, onError: (_) {});
  return run;
}
```

- Each test builds new services, so it gets a new chain.
- In the app, every instance made with the same service still waits on one chain.
- The `Expando` holds no strong reference, so the entry goes with the service.
- Swallow errors in the stored link only (`onError`), and return `run` so the caller still sees its own error.

The same applies to a one-time setup future (`initialize`) cached across instances: key it by the plugin instance with an `Expando`.
