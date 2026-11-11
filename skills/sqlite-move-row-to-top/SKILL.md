---
name: sqlite-move-row-to-top
description: Move an existing SQLite row to the top of a list ordered by rowid without deleting it, by updating its rowid. Use when a local history or feed is sorted by `rowid DESC` and a row must become "newest" again (re-sent, re-copied, bumped) while keeping its id, child rows or pins, and any in-memory cache keyed by that id.
---

# Move a SQLite row to the top of a rowid-ordered list

A list sorted by `rowid DESC` treats the highest rowid as newest. Changing a time column alone does not move the row; deleting and inserting it again does, but can fire `ON DELETE CASCADE`, delete triggers or tombstone logic.

## What was verified

Checked on 2026-11-11 with sqflite_common_ffi 2.4.5 (SQLite 3.x) in unit tests against the real schema.

On a rowid table whose primary key is not `INTEGER PRIMARY KEY` (for example `id TEXT PRIMARY KEY`), `rowid` is a separate, writable column:

```sql
UPDATE events
SET created_at = ?,
    rowid = (SELECT MAX(rowid) + 1 FROM events)
WHERE id = ?;
```

- The subquery is read before the update, so `MAX + 1` is free even when the row is already the newest.
- The id, and rows in other tables that point at it by id, stay as they are.
- Run it in the same transaction as whatever else marks the row (a queue insert, a flag), so both happen or neither.

## Limits

- Not for `WITHOUT ROWID` tables, and not when the table has `INTEGER PRIMARY KEY` (then rowid is that key: changing it changes the id). With `AUTOINCREMENT`, updating rowid does not update `sqlite_sequence` (not checked here).
- Code that uses rowid bounds ("rows above rowid N are new", offset paging, "keep the newest N") now sees the row as new. Check each place: usually that is what you want, but a reader that remembers the ids of the rows below N must drop the moved id from that set.
- A version stamp built from `MAX(rowid)` and `COUNT(*)` changes, so reload logic based on it fires.

## Caches keyed by id

A cache of decoded or decrypted rows that assumes "rows never change" now serves the old time. Check a field that changed (the time) on each hit, not only the id. A read in flight during the update can still put the old version in the cache. The check then misses on the next read and reloads, so the cache fixes itself.
