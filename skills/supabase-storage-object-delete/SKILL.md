---
name: supabase-storage-object-delete
description: Delete leftover files from a Supabase Storage bucket on a hosted project from the terminal, when a SQL delete on storage.objects is refused. Uses the Supabase CLI storage commands against the linked project, so no service role key is copied by hand. Use when a test image or orphan file must go from a bucket, when "delete from storage.objects" fails, or before telling the user to delete a file in the Dashboard.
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

## Not verified

- Whether `--experimental` is still needed on newer CLI versions (3.x was out on 2026-12-03, not tried).
- The exact error text of the refused SQL delete.
