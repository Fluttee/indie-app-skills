---
name: sqlite-index-choice-hints
description: SQLite picks one index per table, and a schema change (a new column or index) can flip which one it picks for an existing query. Unary `+` on a column keeps that column out of the choice. Use when a SQLite / sqflite query got slow after a migration, an EXPLAIN QUERY PLAN test broke after adding a column, or a query mixes a rowid range with an indexed column.
---

# SQLite index choice and the unary `+` hint

SQLite uses at most one index per table in a simple query. When the `WHERE` matches more than one index, the planner picks by its cost guess, and that guess can change after a migration even though the query text did not.

## What was seen

Verified on 2026-11-11 with the sqlite3 CLI 3.45.1 and in a Flutter app on sqflite_common_ffi 2.4.5.

Table with indexes on `(user_id)`, `(user_id, content_hash)` and `(user_id, created_at)`. The query counts old rows above a known rowid:

```sql
SELECT COUNT(*) FROM t WHERE user_id = ? AND created_at < ? AND rowid > ?;
-- SEARCH t USING COVERING INDEX i_user_created (user_id=? AND created_at<?)
```

The rowid bound was there to read only the newest rows. The planner prefers the `(user_id, created_at)` index and walks every old row of the user instead. In the app this only showed after a migration added a column and a partial index: before that, the plan used the rowid range, and a plan test caught the flip.

## The fix: `+column`

A unary `+` makes the term an expression, so no index on that column is considered for it. The filter still applies:

```sql
SELECT COUNT(*) FROM t WHERE user_id = ? AND +created_at < ? AND rowid > ?;
-- SEARCH t USING INDEX i_user (user_id=? AND rowid>?)
```

- Add it only on the query shape that has the better bound (here, when the rowid bound exists). Keep the plain column where that index is the right one, for example `created_at < ?` with no rowid bound.
- `+` on a TEXT column works for comparisons. For an INTEGER column it is also a no-op on the value. It does not change the result, only the plan.
- Other hints: `INDEXED BY name` fails the query if the index is gone (brittle across migrations); `NOT INDEXED` turns off every index. `+column` is the narrowest.

## Guard it with a plan test

Read `EXPLAIN QUERY PLAN` in a test against the real schema, created through the app's migration code, and assert on the `detail` text, for example that it contains `rowid>?` and does not contain `SCAN`. A later migration that flips the plan then fails the test instead of slowing the app.

```dart
Future<String> plan(Database db, String sql, List<Object?> args) async => [
  for (final row in await db.rawQuery('EXPLAIN QUERY PLAN $sql', args))
    row['detail'],
].join(' | ');
```

Not verified: whether `ANALYZE` (sqlite_stat1) data would have kept the old plan. Apps rarely run `ANALYZE`, so do not rely on it.
