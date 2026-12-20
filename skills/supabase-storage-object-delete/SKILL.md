---
name: supabase-storage-object-delete
description: Delete leftover files from a Supabase Storage bucket on a hosted project from the terminal, when a SQL delete on storage.objects is refused. Uses the Supabase CLI storage commands against the linked project, so no service role key is copied by hand. Use when a test image or orphan file must go from a bucket, when "delete from storage.objects" fails, or before telling the user to delete a file in the Dashboard. Also: what a bulk `remove([...])` does with a file the delete policy refuses.
---

# Delete Supabase Storage objects from the CLI

Checked 2026-12-03 with Supabase CLI 2.122.0 on a hosted project linked in the repo (`supabase link`).

## Why

A SQL `delete from storage.objects ...` was refused on a hosted project (seen 2026-12-02; Supabase blocks direct deletes from the storage tables and expects the Storage API). Deleting the row alone would also leave the file in the object store. The first try then asked the user to delete the file in the Dashboard, and the file was still there a day later. The CLI goes through the Storage API, so the agent can do it.

## Steps

1. Run from the repo that is linked to the project (`supabase/.temp/project-ref` exists), or pass `--project-ref <ref>`.
2. List first, to confirm the exact path:
   ```sh
   supabase storage ls ss:///<bucket>/<folder>/ --linked --experimental
   ```
3. Delete one object:
   ```sh
   supabase storage rm ss:///<bucket>/<folder>/<file> --linked --experimental --yes
   ```
   It prints the confirmation prompt, answers it because of `--yes`, and returns `{"deleted":["<folder>/<file>"]}`. `-r` removes a whole folder: use it only after listing what is inside.
4. List again: `{"paths":[]}` means the folder is empty.

## Rules

- Deleting is permanent. Confirm the exact path with the user unless their request already named the file, and never sweep a folder that might hold real users' files.
- Check that no table row still points at the file (an avatar or icon column) before deleting it, or the app shows a broken image.
- Prefer this over handing the user a Dashboard chore: do it, then report what was deleted.

## A bulk remove and a delete policy

Read in the Storage API source (`supabase/storage` main, commit c78eed2, 2026-12-19); not run on a live project.

- `DELETE /object/<bucket>` with `prefixes` (the client's `remove([...])`) first runs the delete as the caller, under RLS, in a transaction it rolls back (`testPermission`). The names that delete returns are then deleted as the super user.
- A file the caller's delete policy refuses is dropped from the batch, with no error. The others are still deleted, the call answers 200, and the result lists only the files deleted. A file that does not exist is skipped the same way.
- So a policy can keep some files (for example ones still referenced, through a `may_delete_<x>(name)` check) from a client that removes whole folders, and that client's batch still goes through. To know what was kept, compare the result with the names sent: no error says so.
- The source's own test for this is in `src/storage/object-delete.test.ts` ("denied.txt is dropped without an error").

## Not verified

- Whether `--experimental` is still needed on newer CLI versions (3.x was out on 2026-12-03, not tried).
- The exact error text of the refused SQL delete.
