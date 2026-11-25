# Deleting a tenant and exporting its data on D1

Builds on SKILL.md section 3 (step-wise delete of a large subtree). Implemented and tested with `@cloudflare/vitest-plugin` (local D1) on 2026-11-25. The production deletion run is **not measured** yet.

## Delete: mark first, remove in steps, the root row last

- One `batch()` (one transaction) for the request:
  - Set the tenant to `deleting`, guarded `WHERE status = 'active' RETURNING id`.
  - Write the audit row only when that changed one row (`INSERT ... SELECT ... WHERE changes() = 1`).
  - Mark every child that holds big data or secrets as being removed, with its secret columns wiped.
  - Delete the tenant's sessions, invites and cached pages.
  - Make every statement after the first check that the tenant is `deleting`, so a second click re-runs harmlessly.
- Session lookup, sign-in and the cron pickers should already join the tenant and require `active`. Then the mark alone stops every web write and every sync, with no status check in each method.
- **Guard child inserts on the parent's status:** `INSERT INTO <child> ... SELECT ... WHERE EXISTS (SELECT 1 FROM <tenant> WHERE id = ?1 AND status = 'active') RETURNING id`.
  - Without it, a request already past its checks can add a child after the mark. That child is never removed, so the final delete never runs.
  - D1 runs writes one at a time, so either the insert lands before the mark (and the mark covers it) or it is refused.
  - Keep a belt-and-braces step anyway: the final step first marks any child still live.
- Final step, only when the big children are gone:
  - Put both conditions in the `DELETE` itself: `DELETE FROM <tenant> WHERE id = ?1 AND status = 'deleting' AND NOT EXISTS (SELECT 1 FROM <big child> WHERE tenant_id = ?1) RETURNING id`. A huge cascade can never run.
  - Delete leftover log-like tables in slices before it.
- An `AFTER DELETE` trigger on a child table (for example one that deletes the user's auth rows) **does fire** when the row goes by `ON DELETE CASCADE` from the tenant. Verified in local D1 (miniflare) on 2026-11-25; **not verified** on production.
- When several tenants wait for the final step, pick one at random (`ORDER BY random() LIMIT 1`), or defer the failing one. A fixed order lets one tenant whose step always throws block every other.
- Re-auth for the irreversible action:
  - Require a session row **created** within N minutes, not merely renewed. 10 minutes is a common choice.
  - Also require the user's email typed, to stop a stray click.
  - A sign-in proxy with no own session (Cloudflare Access) cannot pass this. Give it its own message.
- After the POST the session is gone: clear the cookie and redirect to the sign-in page with a notice.
- Do not promise a number of days in the UI. Removal speed depends on the queue shared with other removals.

## Export: let SQLite write the JSON

- Building objects in the Worker is too slow for big exports. `JSON.stringify` of 100k rows of 8 fields took about 40 ms in Node on a laptop (2026-11-25). The D1 binding also parses the rows into objects before that. Workers Free allows 10 ms of CPU.
- Have SQLite build the JSON instead, one row per group, and only join strings in the Worker:
  - `SELECT source_id, substr(date, 1, 7) AS month, json_group_array(json_array(date, metric, value) ORDER BY date, metric) AS rows FROM ... GROUP BY source_id, month`
  - Then build `{"sourceId":..,"month":..,"rows":<text as is>}` in the Worker.
- An `ORDER BY` inside an aggregate (`json_group_array(x ORDER BY x)`, SQLite 3.44+) works on production D1. Checked 2026-11-25 with a read-only query.
- `sqlite_version()` is refused on D1 ("not authorized to use function"). Test the feature itself instead.
- Keep each group small. D1 caps a string or row at 2 MB (from the D1 limits docs, **not re-checked** here). Split finer than a month if rows have breakdown dimensions such as country.
- Small lists (people, sources) can stay normal objects in the same `batch()`.
- Select explicit columns: no secrets, no secret hints, no operator-only notes.
- List what the file leaves out, in the file itself.
- Serve the download from a POST form (covered by the CSRF origin check) with `Content-Disposition: attachment` and `Cache-Control: private, no-store`. A GET link lets another site make the browser build the file and write any audit entry.
- **Not measured:** `cpuTime` of a real export on production.
