---
name: flutter-layer-import-rules
description: Enforce layer boundaries in a Flutter or Dart app with an analyzer plugin, so vendor SDKs (backend, push, payments, attestation) stay inside one data layer and can be swapped later. Covers choosing a plugin, rule patterns for domain / data / presentation, the fact that `flutter analyze` does not run analyzer plugins, and how to prove the rules fire. Use when a user asks "keep the domain layer pure", "stop screens importing Supabase / Firebase", "make the backend swappable", "import lint", or "my analyzer plugin reports nothing".
---

# Flutter layer import rules

A folder convention (domain / data / presentation) erodes quietly: one screen imports the backend SDK and the vendor is locked in again. An analyzer plugin turns the convention into an error.

Verified on 2026-11-09 with Flutter 3.47.7 (Dart 3.13) and `import_rules` 0.0.8. Rechecked on 2026-11-30 with Flutter 3.50.1 (Dart 3.14) and `import_rules` 0.0.9.

## Activation triggers

- "Keep vendors swappable", "don't hardcode Supabase / Firebase everywhere".
- "Domain layer must not import Flutter", "screens must not import the data layer".
- "Analyzer plugin / import lint shows nothing".

Not for: choosing a state management library, or package-level dependency checks (use `dependency_validator`).

## Options (checked 2026-11-09)

| Package | Type | Notes |
|---|---|---|
| `import_rules` 0.0.8 | New analyzer plugin (Dart 3.10+) | Rules in `analysis_options.yaml` or `import_rules.yaml`; `target`, `exclude_target`, `disallow`, `exclude_disallow`, severity. Used here |
| `import_lint` 2.0.0 | New analyzer plugin + CLI | `target` / `from` / `except` globs, also has `dart run import_lint` |
| `import_guard` | New analyzer plugin | One `import_guard.yaml` per folder with `deny` list |
| `import_guard_custom_lint` | `custom_lint` | For Dart older than 3.10 |

## Setup

```yaml
# analysis_options.yaml
plugins:
  import_rules: ^0.0.8

import_rules:
  severity: error
  rules:
    - reason: Domain is plain Dart.
      target: lib/src/domain/**
      disallow: "**"
      exclude_disallow: [lib/src/domain/**, dart:async, dart:collection, dart:math]
    - reason: Vendor SDKs live only in lib/src/data.
      target: lib/**
      exclude_target: lib/src/data/**
      disallow: [package:supabase_flutter/**, package:google_sign_in/**]   # list each vendor
    - reason: Screens use domain interfaces; only the provider wiring file picks adapters.
      target: lib/src/presentation/**
      exclude_target: lib/src/presentation/providers/<wiring_file>.dart
      disallow: lib/src/data/**
```

`target` must be a file path glob, never `package:` (the parser rejects it). Relative and `package:<self>/` imports are both normalized to `lib/...`.

## Gotchas (verified)

- **`flutter analyze` does not run analyzer plugins.** The same tree reported 0 issues with `flutter analyze` and 3 rule violations with `dart analyze`. Use `dart analyze` locally and in CI.
- **An invalid rules file fails silently:** the plugin swallows the `FormatException` and loads no rules. Always run a mutation check after editing rules.
- **Only `import` directives are checked, not `export`** (`import_rules` 0.0.8 registers `addImportDirective` only). A file can still re-export a vendor SDK or a data file; catch that in review.
- **Cover every layer, not only screens.** Target `lib/**` for the "no data imports" rule (excluding `data/` and the wiring file), otherwise `main.dart` and `core/` slip through; add `data -> presentation` and `core -> data/presentation` rules too.
- **Files in `analyzer: exclude` are not checked either.** Old templates exclude `**/*_state.dart`, `**/*_event.dart`, `**/config/*` and `**/di/*` as "generated"; a hand-written `domain/x_state.dart` importing Flutter got no violation until the pattern was removed, and a file under an excluded `l10n/` folder still gets none. Keep `exclude` to generated suffixes (`*.g.dart`, `*.freezed.dart`, `*.config.dart`, ...) and generated folders.
- **Imports of packages not in pubspec are not checked** by the rule (the analyzer still reports `uri_does_not_exist`). To test a vendor rule before the vendor is installed, temporarily add an installed package to `disallow`.
- The first analysis after adding the plugin took about 110s (plugin build); later runs are normal.
- After editing the `plugins:` section, restart the IDE analysis server.

## Mutation check

Add a throwaway file per rule that breaks it (domain importing `package:flutter/material.dart`, a screen importing `data/`, a screen importing a disallowed installed package), run `dart analyze`, expect one `import_rule_violation` per line, then delete the files.

Not verified: glob wildcards inside a package name such as `package:firebase_*/**`.
