---
name: supabase-dart-query-gotchas
description: Traps in supabase_flutter / postgrest-dart queries that pass tests on a fake repository but show up on a real device. order() sorts newest or Z to A by default; a read stops at the API row cap; a one-to-one embed comes back as an object; text length differs between Dart and Postgres; a filter on an RPC runs after the function's LIMIT; an upsert's on_conflict breaks (400, 42P10) after the primary key changes; a PostgrestException code can be the HTTP status with PostgREST's own code only in the message. Use when a Flutter list from Supabase shows in reverse, "order by name shows Z to A", "list is upside down", a history list looks cut off, a length check passes in the app but fails on the server, or when reviewing a Supabase repository in Dart.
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

## 2. A read stops at the API row cap

Supabase limits rows per request (Settings, API, "Max rows"; the docs give 1000 as the default; not re-checked on a project here). Past the cap the response is cut with no error.

- A list that is grouped or summed in Dart (for example many ledger rows per day shown as one line) can lose part of a group at the cut.
- Group on the server instead: a view with `security_invoker = true` so the table's RLS still applies to the caller, `revoke all ... from anon, authenticated` then `grant select ... to authenticated`. Then read it with `.order(...)` and `.limit(n)`.
- Or page with `.range(from, to)` when the screen needs every row.

## 3. A one-to-one embed comes back as an object

Not verified against a server here; written from PostgREST behavior and handled defensively (2026-11-13).

When the foreign key on the embedded table is unique (one child per parent), `select('id, child(col)')` returns `child` as one object or null, not a list. Write the row mapper to accept both:

```dart
final embedded = row['child'];
final child = switch (embedded) {
  final Map<String, dynamic> one => one,
  final List<dynamic> list when list.isNotEmpty => list.first as Map<String, dynamic>,
  _ => null,
};
```

Unit-test both shapes.

## 4. Text length: Dart, Flutter and Postgres count differently

- Postgres `char_length` / `length` count characters (code points in a UTF-8 database). A check like `char_length(reason) between 10 and 1000` uses that count (Postgres docs; not re-run here).
- Dart `String.length` counts UTF-16 code units: one emoji is 2.
- Flutter `TextField(maxLength:)` counts grapheme clusters (`characters`): a family emoji is 1 but several code points.

To match a server check, count `text.trim().runes.length`, trim the same way before sending, and show your own counter instead of relying on `maxLength`. Checked on the Dart side with unit tests (Dart 3.14, 2026-11-13).

When the server normalizes before counting (for example `char_length(regexp_replace(btrim(t), '\s+', ' ', 'g'))`, so a run of spaces or new lines counts once), the client counter must do the same: `text.trim().replaceAll(RegExp(r'\s+'), ' ').runes.length`. Otherwise an answer with blank lines reaches the minimum in the app and the server refuses it. Found in review 2026-11-30, unit-tested in Dart.

## 5. An upsert's `on_conflict` after the primary key changes

Checked on 2026-11-19 against a Supabase project (PostgREST), with a hand-built REST request from a Swift app extension.

- `POST /rest/v1/<table>?on_conflict=id` with `Prefer: resolution=ignore-duplicates` needs a unique key on exactly `(id)`. After the primary key became `(user_id, id)`, every request failed with 400, Postgres error 42P10 ("there is no unique or exclusion constraint matching the ON CONFLICT specification").
- Without `on_conflict`, PostgREST uses the primary key. postgrest-dart's `upsert(..., ignoreDuplicates: true)` without `onConflict` sends no `on_conflict`, so the Dart side kept working while the native client broke.
- When a migration changes a primary key or unique key, search every client for `on_conflict` / `onConflict` on that table, native extensions and hand-built URLs included, and drop it or name the new columns.

## 6. A filter on an RPC runs after the function's own LIMIT

`rpc('list_fn').eq('id', x)` does not pass `x` into the function: PostgREST runs the function, then filters its result. A set-returning function that ends in `order by created_at desc limit 300` returns the newest 300 rows first, so an older row never matches and the detail screen says "not found". Nothing fails in tests with a small data set.

- Give the function an optional parameter and filter inside, before the limit: `create function list_fn(p_id bigint default null)` with `where (p_id is null or t.id = p_id)`. Call it with `rpc('list_fn', params: {'p_id': x})`; the board call without params keeps working.
- Revoke and grant use the new signature (`list_fn(bigint)`).
- Written from PostgREST's documented behavior (filters apply to the function's output); the fix checked in a SQL schema test on 2026-11-30, not reproduced on a large table.

## 7. `PostgrestException.code` can be the HTTP status

Checked on 2026-12-09 with postgrest-dart 2.9.1, against a real project and in its source.

- A `.maybeSingle()` read of a table the schema cache does not have yet (a migration not run on that project) threw `PostgrestException(message: {"code":"PGRST205",...}, code: 404)`: the whole JSON body sat in `message` and `code` was the HTTP status. A check `missingTableCodes.contains(error.code)` for `PGRST205` / `42P01` missed it, so a read meant to fall back to "not there yet" failed the whole screen.
- The source builds the code as `json['code'] ?? '$statusCode'`, and a body with no code (a plain text answer, a gateway status such as 540 for a paused project) also gives the status. So match PostgREST and Postgres codes in both `code` and `message`, and HTTP statuses in `code`.
- Test it with a real `SupabaseClient(url, key, httpClient: MockClient(...))` that answers what the server answered, not a mocked repository. Each `http.Response` needs `request: request`, or the client fails with "Null check operator used on a null value" before your code runs.

