---
name: github-issue-form-prefill
description: Turn a repo's bug report template into a GitHub issue form (.github/ISSUE_TEMPLATE/*.yml) and open it from an app's "Report a Bug" button with the environment filled in through URL query parameters. Covers the URL shape (template plus field id), which fields can be prefilled, what to ask for so a crash or memory report can be debugged without guessing (crash log, readings, language, settings), keeping old app versions' links working, encoding traps and a unit test that keeps the app and the form in sync. Use when adding or changing a Report a Bug link, an issue template, or when bug reports keep missing the details needed to debug.
---

# GitHub issue form with an in-app prefilled link

Checked 2026-11-13 against the GitHub docs ("Creating an issue from a URL query", "Syntax for GitHub's form schema", "Configuring issue templates"), in one macOS Swift app with unit tests, and live on github.com after merging (signed in as a repo admin): the form showed, a `textarea` was prefilled from its id with newlines kept, and an old `body` link still opened a blank issue.

## 1. Why a form instead of a Markdown template

- A Markdown template is only a suggestion: the reporter can delete it. A form can mark fields `required`.
- Each field becomes its own heading in the issue, so missing data is visible at a glance.
- A dedicated field for the crash log and for readings removes rounds of "can you send...".
- A feature request template gains little from a form (no environment or logs to collect). Keeping it as Markdown is fine; the template chooser shows both kinds side by side.

## 2. The link from the app

- Shape: `https://github.com/<owner>/<repo>/issues/new?template=<file>.yml&title=...&labels=...&<field-id>=<value>`.
- Docs: "You can also use URL query parameters to fill custom text fields that you have defined in issue form templates." and the field `id` "is the canonical identifier for the field in URL query parameter prefills".
- Prefill is documented for text fields (`input`, `textarea`). For `dropdown` and `checkboxes` the docs say nothing: do not rely on prefilling them. Put everything the app knows into one `textarea` (for example `environment`).
- Do not pass `body` together with a form: its behavior with forms is not documented.
- The GraphQL `repository.issueTemplates` field listed only the Markdown templates, not the form (seen 2026-11-13). Do not use it to check that a form is valid: open the page.
- `labels` from the query is applied only for users with triage access or more (not verified, reviewer's knowledge). Put `labels:` in the form itself so it is always set.
- The form works only once the YAML is on the default branch. The new link ships with the next app release.
- Too long a URL returns `414 URI Too Long` (no limit given). Keep the prefill to a few lines.

## 3. What to prefill and what to ask

Prefill from the app (all in English, for the maintainer, whatever the UI language):

- App version and build, OS version string, device model and CPU architecture.
- App language setting **and** the first few system languages. A crash that only happens in one translation is otherwise very hard to guess.
- A one-line summary of the settings that change sampling, timers or the main UI (intervals, chart style, visual effects). Use stable raw values or locale identifiers, not localized names.

Ask in the form:

- What happened (required) and steps (optional).
- Kind of problem as a dropdown (crash, high memory or CPU, wrong data, display, other).
- Crash log: tell the user where it is and to **zip** it before dragging it in (on macOS: Console > Crash Reports or `~/Library/Logs/DiagnosticReports/<App>-*.ips`). Docs: "Contributors can also attach files in `textarea` fields." Whether GitHub accepts a raw `.ips` attachment was not checked, which is why the form asks for a zip.
- For memory or CPU: the exact commands to paste output from, and whether the main window or popover was open. On a shared Mac, filter to the current user, for example `footprint $(pgrep -U $(id -u) -x <App>)` and `ps -xo %cpu=,rss=,comm= | grep <App>` (both checked on macOS 26.6). A plain `pgrep -x <App>` can return other users' processes.
- Screenshots (optional).
- Mark only the description and environment as required. Every extra required field loses reporters.

The schema also has an `upload` field type. Its keys were not checked, and an invalid form can stop the template from showing. Prefer a `textarea` with attachments until `upload` is verified.

## 4. Old app versions

- Older releases still open `issues/new?title=...&body=...` without `template`. The docs do not say what GitHub does with it when the repo has forms.
- With `blank_issues_enabled: true` in `.github/ISSUE_TEMPLATE/config.yml` (the default), that link opened a "Blank issue" with the title, label and body filled in (seen 2026-11-13, as a repo admin). With `false`, the docs say Read and Triage users only see the configured templates, so the old link would likely lose its body for them (not tested).

## 5. Encoding

- Build the URL with `URLComponents` / `URLQueryItem` (or your platform's equivalent). Newlines, `&`, `=` and `[ ]` are encoded for you.
- `URLComponents` leaves `+` as is, and a query decoder may read it as a space (`1.2+beta` would become `1.2 beta`). Replace `+` with `%2B` in `percentEncodedQuery` after setting the items, and test it with a version that contains `+`.
- Dart / Flutter (checked 2026-11-19 with unit tests, not yet opened on github.com): `Uri(queryParameters:)` writes a space as `+`. Build the query by hand with `Uri.encodeComponent`, which writes a space as `%20` and `+` as `%2B`, so neither turns into the other.
- Leave out a value the app could not read (an "Unknown" placeholder, an empty build number) rather than sending it: the field then shows its placeholder for the user to fill in. On Windows, a device model of "PC" says nothing, and the OS string may already start with "Windows", so do not prefix the platform twice.

## 6. Keep app and form in sync

- Keep the template file name and the field id as constants next to the URL builder.
- Add a unit test that reads the YAML from the repo and checks the field id still exists. In Swift: build the path from `#filePath` (test file -> repo root) and check `text.contains("id: <field-id>\n")`. This works when tests run from the source checkout on a non-sandboxed test host; a CI that runs a prebuilt bundle elsewhere would need another way to find the file.
- Test the full prefilled text (exact string), the `+` encoding, that `body` is no longer sent, and the empty case (for example no system languages).
- Parse the YAML once in CI or locally (`python3 -c "import yaml; yaml.safe_load(open(...))"`) to catch indentation mistakes. This checks YAML syntax, not GitHub's schema.
