---
name: postgres-skip-locked-queue
description: Take rows from a Postgres queue table with FOR UPDATE SKIP LOCKED when the pick needs DISTINCT, DISTINCT ON, GROUP BY or a window function. Use when writing a matching or job-picking function in plpgsql (Supabase or any Postgres) that must not block on rows another transaction holds.
---

# SKIP LOCKED with DISTINCT or aggregates

Checked on Postgres 17 (25/11/2026).

## The rule

`FOR UPDATE` (and `SKIP LOCKED`) is not allowed in the same query level as
`DISTINCT`, `DISTINCT ON`, `GROUP BY`, `HAVING`, aggregates or window
functions. Postgres raises `FOR UPDATE is not allowed with DISTINCT clause`
(or the matching message for the other clauses).

## The pattern

1. Pick the ids in a subquery (or a set-returning helper function) that uses
   `DISTINCT ON`, window functions or aggregates, without locks.
2. Lock in the outer query by id, with `FOR UPDATE ... SKIP LOCKED`.
3. Check the state again in the outer `WHERE`, because the subquery read
   the rows before the lock: a row may have changed in between.
4. Order and limit in the outer query too, since the lock step may skip rows.

```sql
select e.*
from public.<queue_table> e
where e.id in (
  select id from private.<pick_candidates>()   -- DISTINCT ON / window here
)
  and e.status = 'waiting'                        -- checked again after lock
order by e.created_at, e.id
limit <n>
for update of e skip locked;
```

## Notes

- With `FOR UPDATE OF e`, only `e` is locked when the outer query joins
  other tables. Lock other rows (for example the parent record) in a
  separate statement, in the same order everywhere, to avoid deadlocks.
- A job that both waits (`FOR UPDATE` without skip) and skips needs one
  fixed lock order across all functions: for example an advisory lock
  first, then parent rows, then child rows.
- `SKIP LOCKED` means a busy row is simply not taken this run; the next run
  of the job picks it up. Do not use it where every row must be seen.
