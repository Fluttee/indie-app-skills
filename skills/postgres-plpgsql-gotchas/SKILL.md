---
name: postgres-plpgsql-gotchas
description: Traps when writing plpgsql functions in SQL scripts that run in order and are run again (Supabase or any Postgres). Covers calling a function that a later script creates, which fails at run time when it shares one IF expression with its own existence check. Use when a function in an earlier script must call a function that may not exist yet, when "function ... does not exist" appears although the call sits behind a check, or when writing to_regprocedure guards. Also covers making a foreign key column nullable: row locks on an outer join, unique indexes that let nulls repeat, and code that silently skips the null rows.
---

# plpgsql gotchas

## 1. Calling a function a later script creates

Scripts that run in order (001, 002, ...) and are run again sometimes need an earlier script's function to call one that only a later script creates. The guard must be its own `IF`.

Fails when the later function is missing (seen on Postgres 17, 2026-12-09):

```sql
if to_regprocedure('public.later_fn(uuid)') is not null
   and public.later_fn(p_user) then
  ...
end if;
```

plpgsql plans the whole condition as one expression the first time it runs. The parser resolves `public.later_fn` while planning, so the call raises `function public.later_fn(uuid) does not exist` even though the first operand is false. `AND` short-circuit happens at execution, too late.

Works: the check and the call in separate expressions, so the call is planned only when its branch runs.

```sql
if to_regprocedure('public.later_fn(uuid)') is not null then
  if public.later_fn(p_user) then
    ...
  end if;
end if;
```

The same holds for an `elsif` chain: put the existence check in the `elsif` and the call in a nested `if`.

- `to_regprocedure` takes the signature as text and returns null when the function is missing; no error.
- Test both orders: run the early script alone (the guard must not raise), then the later one, then the early one again.

## 2. Making a required foreign key nullable

When rows may now exist without the related row (a member without a project, an order without a coupon), these break. Checked 2026-12-22 by running every mix of rows with and without the relation from start to end.

- `join` drops the new rows without an error: queues, counts and matching skip them. Search every function and view for the table, not only the ones you change.
- `left join ... for update` fails with `FOR UPDATE cannot be applied to the nullable side of an outer join`. Lock the main table with `for update of <main>` and the related rows in a separate query.
- A unique index lets nulls repeat, so "one per user" no longer holds. Add a partial one: `create unique index on <table> (user_id) where <fk> is null and status = 'waiting'` (or `nulls not distinct` on Postgres 15+).
- `where fk = v_row.fk` matches nothing when it is null. A refund or cleanup that looked the row up this way does nothing and raises nothing. Look it up by its owner instead.
- `insert ... select` into a child table whose column is still not null fails, and inside a cron function it stops the whole run, not one row.
- Reports that count "not done yet" (`done_at is null`) start to count rows that never have that step.
