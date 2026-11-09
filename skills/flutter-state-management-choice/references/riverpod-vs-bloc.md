# Riverpod vs Bloc: verified facts (2026-11-09)

Sources: the pub.dev API, and the package source in `~/.pub-cache` for flutter_riverpod 3.5.0, riverpod 3.5.0 and flutter_bloc 9.1.1.

| | Riverpod | Bloc |
|---|---|---|
| Latest | `flutter_riverpod` / `riverpod` 3.5.0 (2026-11-06); `riverpod_generator` 4.0.10, `riverpod_lint` 3.2.0 | `flutter_bloc` 9.1.1 (2025-05-02), `bloc` 9.2.1 (2026-05-12), `bloc_test` 10.0.0, `bloc_concurrency` 0.3.0, `hydrated_bloc` 11.0.0 |
| Release cadence | Frequent minors (3.1 in 2025-12 up to 3.5 in 2026-11) | Slow. The 9.x API has been stable since 2025-01 |
| Downloads (30 days) / likes | 4.22M / 2,920 | 2.22M / 8,089 |
| Async data | `FutureProvider`, `StreamProvider`, `AsyncValue`, `family`, `autoDispose`, `invalidate` | Hand-written in a Cubit or repository |
| Automatic retry | Yes, about 38s by default for `Exception`s (see skill `flutter-riverpod-3-gotchas`) | No |
| Pause when hidden | Yes. Consumers under `TickerMode` off pause their subscriptions (`consumer.dart`); `Ref.isPaused` | No |
| DI / swapping | Providers plus `ProviderScope(overrides: ...)`, `overrideWithBuild` | `RepositoryProvider` / `MultiRepositoryProvider` in `flutter_bloc`, or `get_it` 9.3.0 (+ `injectable` 3.0.0, which needs build_runner) |
| Events | `Notifier` methods, no event queue | `Bloc` events with transformers (`bloc_concurrency`) |
| Persistence | `persist` and mutations live under `package:riverpod/experimental/`, so they are not stable | `hydrated_bloc`, stable |
| Lint | `riverpod_lint` 3.2.0 is an `analysis_server_plugin` (top-level `plugins:` in `analysis_options.yaml`). It runs under `dart analyze`, not `flutter analyze`, and coexists with other analyzer plugins such as `import_rules` (checked 2026-11-09: `missing_provider_scope` fired) | `bloc_lint` (not checked) |
| Testing | `ProviderContainer.test()` | `bloc_test` |
| Known traps | Riverpod 3 removed `StateProvider`, `StateNotifierProvider` and `ChangeNotifierProvider` from the main import (moved to `legacy.dart`), and `AsyncValue.valueOrNull`. AI agents trained on v2 still write them | Boilerplate. Data logic drifts into Cubits |

Re-check versions before reusing this table. Riverpod moves fast.
