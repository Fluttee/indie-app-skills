---
name: synced-user-metadata
description: Sync small user-curated state (pins, favorites, names, folders, tags) between devices through a Postgres server with a rev cursor, a local send queue and patch RPCs, so offline edits on two devices merge instead of clobbering. Covers one sequence and a per-account lock for revs, insert-if-absent on the first sync, field patches sent by flag, a guard so an edit cannot resurrect an item removed elsewhere, delete-wins tombstones, duplicate-named containers merged on first sync, and a backoff per feature so an older server keeps the older features. Use when the user asks to "sync pins/favorites/folders across devices", "keep pins after sign-in again", "my rename undid a move on another device", or adds a second synced table next to a first.
---

# Sync user-curated metadata between devices

Checked 2026-12-19 in a Flutter app (sqflite, Riverpod) against Postgres 17 with RPCs as `security definer` functions (Supabase), with SQL tests and two- and three-install integration tests on real SQLite. **Not yet run between two real devices.**

## Activation triggers

- Pins, favorites, item names, folders or tags that live on each device and must survive a sign-in again or a new install.
- Edits made offline on two devices must both stay (a rename on one, a move on another).
- A second synced table (folders) is added next to a first (pins), and servers may have only the first.

## The shape

- Server: one row per item per account, written only through an RPC that takes a list of changes and answers a status per item (`ok`, `kept`, `limit`, `stale_key`, `invalid`). The table is select-only for the owner (RLS); no direct writes.
- Every change sets `rev = nextval(one_sequence)`. The client pulls `rev > last_seen` ordered by `rev`, page by page, and saves the cursor in the same local transaction as the rows.
- Each RPC first takes `pg_advisory_xact_lock(hashtextextended('<feature>:' || auth.uid(), 0))`. Without it, two concurrent calls can commit rev 11 before rev 10, and a pull that saw 11 never sees 10. Every RPC that writes those tables (pins and folders) takes the same lock and the same sequence.
- An unpin or delete keeps a tombstone (flag, no content) so other devices learn it. A cron job deletes tombstones after N days (90 here). A device offline longer than that keeps what others removed. Do not write a tombstone for an id the server never held, or a caller can fill the table.

## Client queue

- A local `pending_<table>` with the last change of each item (primary key on the item), `queued_at`, and flags. Each user action writes the queue in the same transaction as the local change.
- Remove sent entries matched on `queued_at` as well as the id: an entry queued again while the send was in flight stays for the next send.
- A pull skips items that are still queued here: the unsent local change wins and goes up next.
- Keep entries the server answered `stale_key` (sealed with a key the server no longer has); drop the rest after any answer.
- Send before pull in one serialized runner (a coalescing runner), and stop if the signed-in account changed during the run.

## Rules that prevent lost or resurrected edits

1. **First sync is insert-if-absent.** A device's existing items go up with `if_absent: true`. The server answers `kept` when it holds the item or its tombstone, so an unpin made on another device wins.
2. **Patch by key presence; send only flagged fields.** In the RPC, a key that is present sets its field and a missing key keeps it (`item ? 'name'` in plpgsql). On the client, queue flags (`send_name`, `send_folder`) and send only those fields. Sending every non-null local field makes a rename on device A undo a move made on device B (found in review, covered by a test).
3. **A field-only edit must not resurrect.** A rename queues the item as `only_if_pinned`. The server answers `kept` when it holds no live row. Otherwise a rename made before the device pulled an unpin pins the item again everywhere.
4. **Delete wins.** A write to a tombstoned container answers `kept`, and a pulled tombstone is applied even when an edit is queued here (drop that queue entry). Otherwise the editing device keeps a ghost folder forever, because its cursor already moved past the tombstone.
5. **A container delete clears the references on the server too** (the pins' `folder_id`, with new revs), so every device pulls the change.

## Several features, older servers

- Give each feature its own "unsupported" backoff (missing table or function: PostgREST `PGRST205`, `PGRST202`, Postgres `42P01`, `42883`). One shared flag lets a server that has pins but not folders stop pin sync too.
- When the newer feature is missing, do not send the newer fields or the field-only changes to the older RPC: it ignores the unknown keys but treats the item as a full pin, which can resurrect an unpinned item.
- Each table gets its own cursor (`pin_rev`, `folder_rev`). One cursor across two paged tables skips rows when one page is full.

## Duplicate containers on the first sync

- Two devices that each made "Work" offline should end with one. With end-to-end encrypted names the server cannot compare them, so the client does it: pull the server's containers first, open the names, and for each local container never sent whose name matches (trimmed, case-insensitive), move its items into the server's container and delete the local one without sending it.
- Keep the server's id (the smallest when the server has two), so devices already in sync change nothing.

## Limits

- Count live rows inside the locked RPC (the lock makes the count hold). Keep the numbers in a server table (free and paid rows) so they change without a release; null turns a limit off.
- An item refused for the limit stays on the device, marked `kept_here`, and the app says so once. Do not retry it on every field edit: only a new pin retries.

## Tests worth having

- SQL: patch semantics (missing key keeps, null clears), rev moves only on a real change, `if_absent` kept, `only_if_pinned` kept on no live row, delete wins over a later write, limit, RLS for another user and anon.
- Integration with two or three real local databases and a fake server that mirrors the SQL: rename here and move there both stay; a rename after an unpin elsewhere does not re-pin; a pulled delete wins over a queued edit; same-name merge on the first sync; a server without the second table still syncs the first.
