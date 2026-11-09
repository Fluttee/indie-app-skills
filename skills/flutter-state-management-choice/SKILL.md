---
name: flutter-state-management-choice
description: Evaluate and propose a state management and architecture choice (Riverpod, Bloc/Cubit, or a mix) for a new or young Flutter app, scored against that app's real needs, then hand the decision to the user. Covers listing the app's needs from its spec, gathering verified facts (versions, release cadence, features read from source), checking what the owner already uses, a weighted scoring table, and the conditions that make each option safe. Use when a user asks "Bloc or Riverpod", "which state management for this app", "set up the app architecture", or before scaffolding any Flutter app that has no state library yet.
---

# Choosing state management for a Flutter app

The choice shapes every screen, so it is the owner's decision. The agent's job is to make it an informed one: needs, facts, options, a recommendation with its reasons. Never pick one silently while scaffolding.

Facts in [references/riverpod-vs-bloc.md](references/riverpod-vs-bloc.md) were checked on 2026-11-09.

## Activation triggers

- "Bloc or Riverpod?", "which state management should we use".
- Scaffolding a Flutter app, or adding the first screen that needs shared state.
- A request to "make the architecture flexible / swappable".

Not for: migrating a large existing app (the cost of moving dominates; evaluate that separately), or Provider/GetX/MobX comparisons (not covered yet).

## Workflow

1. **List the app's needs from its own docs** (spec, screen list), with a weight each (3 high, 2 medium, 1 low). Typical rows:
   - async server data with cache, refresh and per-id lookups;
   - realtime streams;
   - swapping vendors and faking them in tests;
   - multi-step flows driven by events (checkout, setup wizards);
   - timers and countdowns;
   - offline cache and cold-start time;
   - who writes the code (owner, AI agents) and who reviews it.
2. **Check what the owner already uses.** Look at their recent apps' `pubspec.yaml` and `lib/` (count Cubits/Blocs vs providers, how DI is done). Familiarity is a real factor, but report it as a fact, not as the decision.
3. **Gather current facts, do not rely on memory.**
   - Versions and dates from the pub.dev API: `https://pub.dev/api/packages/<name>`.
   - Popularity from `.../score`.
   - Features you plan to cite, read from the package source in `~/.pub-cache`.
   - Mark experimental APIs. Riverpod puts them under `package:riverpod/experimental/`, and they may break without a major version.
4. **Score each option** on the needs table and show the weighted total. Say plainly when the gap is small and which weight would flip it.
5. **Write the options with the conditions that make them safe.** For example, Riverpod: manual providers or codegen, `riverpod_lint`, no experimental APIs. For example, Bloc: `RepositoryProvider` or `get_it` for DI, where caching lives.
6. **Recommend, then stop.** Save the evaluation in the project repo (for example `docs/STATE_MANAGEMENT.md`) with a "to decide" list, and ask the owner. Do not scaffold with either library until they answer. If a scaffold already exists, keep `domain/` and `data/` free of the state library so switching stays cheap, and say which files would change.

## Rules of thumb (opinions, not verified facts)

- **Lean towards Riverpod** when most screens read server data, realtime or per-id data, and vendor swapping matters. Caching, refresh, per-id providers, pause-when-hidden and overrides all come built in.
- **Lean towards Bloc/Cubit** when the app is mostly local or offline, has many event-driven flows, or the team values a slow-moving API and explicit events. `hydrated_bloc` gives stable state persistence.
- Codegen (`riverpod_generator`, `injectable`) is a cost when AI agents write most of the code: every provider edit needs a `build_runner` run before analyze and tests pass, which slows the edit loop. One owner chose manual providers for this reason (2026-11-09). Ask the owner; do not assume either way.
- Avoid mixing both in one app. Two patterns double the review load, and AI agents blend them wrongly.
- Whatever is chosen, put caching and offline storage in the data layer, not in the state library. Then it survives a later switch.
