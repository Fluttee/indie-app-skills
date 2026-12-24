---
name: github-user-token-storage
description: Use a user's own GitHub token from an app to store files (images, public config JSON, private backups) in repos the app creates for them. Covers which token type can create repos, one public and one private repo per project, the empty-repo first commit, repo name limits, a create race, wrong visibility, the Dart `github` package error types, and raw.githubusercontent.com limits. Use when an app asks "let users connect GitHub", "publish config to the user's GitHub", "back up to a private repo", or when repo creation or the first commit fails.
---

# Store app data in the user's own GitHub

Checked 2026-11 with the Dart `github` package 9.26.0 and the GitHub REST API.
Items marked *not verified* come from docs or code reading, not a live run.

## Token

- Ask for a **classic token with the `repo` scope**. It can create public and
  private repos and write to them.
- A fine-grained token cannot create repos unless it has access to
  `All repositories` and `Administration: write`. Users rarely set that, so
  creation fails with 403. Suggesting a fine-grained token leads to "the app
  cannot create my repo" reports.
- Link straight to the form with the scope filled in:
  `https://github.com/settings/tokens/new?scopes=repo&description=<AppName>`.
- Store the token encrypted on the device. A new device needs it again.

## Repo layout

- One public repo and one private repo per project, created on first use
  (first publish, upload or backup), never when a screen opens.
  - Public: files apps read without auth (config JSON, images).
  - Private: `<public>-backup` for secrets and full project data.
- Why per project: handing a project over is one repo transfer, a collaborator
  on one project never sees another project's keys, and one project's images
  do not grow a shared repo.
- Name the public repo after a stable project key (domain), with a fallback
  (a short hash of the project id) when the key is missing. Changing the key
  later starts a new repo pair: decide whether to accept or rename.
- Repo names are limited to 100 characters. Clip the base name so the suffix
  (`-backup`) still fits.

## Creating and checking a repo

1. Look the repo up first. Not found means create it.
2. Create it. If creation fails because it already exists (two uploads at the
   same time, HTTP 422), look it up again and use it. Rethrow only if it is
   still missing.
3. Check the result before writing:
   - A backup repo that is public: refuse and ask the user to make it private.
     Never write secrets to it.
   - A config repo that is private: refuse, apps cannot read it anonymously.
   - No push permission: refuse with a short message.

## First commit in an empty repo

- A repo created without `auto_init` has no commits. Multi-file commits through
  the Git Data API (blob, tree, commit, update ref) fail on it with an "empty"
  error (HTTP 409).
- Fix: write the first file with the Contents API (`PUT /repos/{o}/{r}/contents/{path}`),
  then commit the remaining files with the Git Data API. *Not verified live*:
  covered by unit tests with a fake client.
- Alternative: create the repo with `auto_init: true` (adds a README commit).

## Dart `github` package 9.26.0 errors

Read from the package source:

| HTTP | Exception |
|---|---|
| 404 | `NotFound` (`RepositoryNotFound` from `getRepository`) |
| 401 | `AccessForbidden` |
| 422 | `ValidationFailed` |
| 403, 409, others | `UnknownError` carrying GitHub's message |

- Catch `NotFound` for "repo missing". Match the message of `UnknownError` for
  "empty" and for permission problems.
- `GitHubJson.encode` drops null fields, so optional request fields can stay null.

## Public links

- `raw.githubusercontent.com/<owner>/<repo>/<ref>/<path>` serves public files.
- GitHub rate-limits anonymous raw requests (tightened 2025-05). An app reading
  its config from there needs a bundled fallback when the request fails.

## Tests

- Wrap the client behind a small interface and test repo naming, the create
  race, visibility checks and the empty-repo path with a fake.
- Still do one live run with a real classic token before release: first
  publish creates the public repo, first backup creates a private one, restore
  works.
