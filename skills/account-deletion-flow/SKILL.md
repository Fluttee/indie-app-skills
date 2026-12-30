---
name: account-deletion-flow
description: In-app "Delete account" for a mobile app with a backend - a second confirm step where the user types a word or their email before the delete button works, and removing every file the user uploaded (each storage bucket) before the account row goes. Use when adding or reviewing a delete account screen, when a new upload bucket or user table is added, or when testing account deletion before a release.
---

# Delete account flow

Written 2026-12-02 from a Flutter + Supabase app tested on an Android phone (release build). The confirm rule is the owner's product decision, not a store rule.

## Confirm in two steps

A single "Delete" button in a dialog is too easy to hit by mistake, and the delete cannot be undone. Use two steps:

1. **Screen:** what is lost, in short lines (points, history, groups, what stays for others such as messages already sent). One button, "Delete permanently".
2. **Typed confirm:** a field where the user types a fixed word (for example `DELETE`, shown in the UI) or their account email. The delete button stays disabled until the text matches. Compare after trim, case-insensitive. Show a spinner while it runs and block back.

Choices:

| Option | When |
|---|---|
| Type a shown word | Default. Works for every sign-in provider. Keep the word ASCII so every keyboard can type it, even in a translated UI. Put the word in the label ("Type DELETE to confirm") through a placeholder, so translators keep it as is. Chosen and shipped 2026-12-02; checked on an Android phone. |
| Type the account email | When the app shows the email anyway. Hard for users who signed in with a provider and do not remember the address. |
| Re-authenticate (password or provider sheet) | When the backend demands a recent sign-in before delete (Firebase `requires-recent-login`, see `flutter-firebase-auth-providers`). Counts as the second step on its own. |

Keep it to one extra step: no waiting period, no email link, no support contact. Store rules ask that users can delete inside the app; an extra hurdle beyond a confirm may be read as making it hard (Apple 5.1.1(v) wording on this not re-checked here).

## Remove every uploaded file

Seen on 2026-12-02: the delete removed the files in five buckets, but a sixth bucket, added later for a new feature, was not in the list. The user's image stayed after the account was gone. Database rows went with the user (`on delete cascade`), files did not, because storage rows are not linked to the user by a foreign key.

- Keep one list of the buckets that hold user files, used by both the upload code and the delete. A test that compares this list with the buckets created in migrations catches a new bucket.
- Files that RLS locks while in use (for example "an image shown on an open post cannot be removed") cannot be removed as they are. Two ways:
  - From the client: first close the user's open posts (the same call the user has), so no open post shows the files, then remove them, then delete the account. Verified 2026-12-02 on a release build: an open post with an image, deleted account, zero files left. If the file removal or the delete fails after the close, the posts stay closed; a retry finishes the delete.
  - On the server after the user row is gone, with the storage API and a service key (Edge Function, or a job that removes files whose owner folder has no user) **(not tried)**.
- Supabase: deleting rows of `storage.objects` with SQL is blocked in current projects, so the cleanup has to go through the storage API **(not verified on this project, from Supabase docs)**.
- Files that must stay for moderation (a sent chat image under review) should be kept on purpose and written down in the privacy policy.

## Foreign keys that can block the delete

A unique index over a nullable foreign key wrapped in `coalesce(app_id, 0)`, with that key `on delete set null`, can make a delete fail. Two rows of another user that differ only by `app_id` both become 0 once both apps are gone, and Postgres raises 23505. Seen 2026-12-30 on a points ledger while deleting several test accounts in SQL. Test it: one user with rows for two owners' items on the same day, then delete both owners.

## Test before release

- Create a throwaway account on a real build (a public inbox such as mailinator for the email code), upload something in every feature that takes files, then delete the account in the app.
- After: query the auth user, the profile, each table with a user id, and each bucket for files under the user id. Expect zero everywhere except what is kept on purpose.
- Data safety (Play) and App Privacy (Apple) say data is deleted on request: a leftover file makes that answer wrong.
