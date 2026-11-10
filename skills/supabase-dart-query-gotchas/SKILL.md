---
name: supabase-dart-query-gotchas
description: Traps in supabase_flutter / postgrest-dart queries that pass tests on a fake repository but show up on a real device. First item, order() sorts newest or Z to A by default. Use when a Flutter list from Supabase shows in reverse, "order by name shows Z to A", "list is upside down", or when reviewing a Supabase repository in Dart.
---

# Supabase Dart query gotchas

Repository tests often run against a fake that sorts in Dart, so these only appear against a real Supabase project. Check them when writing or reviewing a Dart repository that calls `from(...).select(...)`.

## 1. `order()` is descending unless you say otherwise

Verified on 2026-11-10 in the postgrest-dart 2.9.1 source (`lib/src/postgrest_transform_builder.dart`):

```dart
PostgrestTransformBuilder<T> order(
  String column, {
  bool ascending = false,
  bool nullsFirst = false,
  String? referencedTable,
})
```

So `.order('display_name')` sends `display_name.desc.nullslast` and the list shows Z to A. `.order('id')` gives the newest row first.

- Always pass `ascending:` explicitly, both ways, so a reader does not have to remember the default:
  ```dart
  .order('display_name', ascending: true)
  .order('created_at', ascending: false)
  ```
- When reviewing, search the repo for every `.order(` without `ascending:` and check each one against what the screen expects.
- Not verified here: supabase-js is said to default to ascending, so code ported from JS may flip. Check that library's source before relying on it.
- A unit test with a fake repository will not catch this. Either check on a device against real data, or assert the request URL (`order=<column>.asc`) with a mocked HTTP client.
