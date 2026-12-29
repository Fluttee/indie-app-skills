---
name: github-desktop-release-repo
description: Ship the macOS and Windows builds of a closed-source app through a public GitHub repo that has no source: Releases for the zips, issue forms for bug reports, the tester guide as README. Covers the tag and asset names that a later in-app update check can read, why a release must not be a prerelease, checksums, the issue template config, and what a public download changes for a small backend. Use when handing desktop builds to testers or users without a store, or when setting up where users report bugs for an app whose repo is private.
---

# Desktop builds on a public release repo

Set up 2026-11-19 for one Flutter app (private source repo, macOS Developer ID zip not notarized, Windows unsigned zip). Checked live: the release API, the `latest` download URL and the checksum of a downloaded asset. Points marked "not verified" were not tried.

## Why a separate repo

- A private repo's Releases and Issues are invisible to users. A second, public repo with no source gives a download page, release notes, issues and email notifications ("Watch, Custom, Releases") for free.
- Keep its README as a copy of the tester guide kept in the source repo (`docs/<GUIDE>.md`), so one file is edited and copied over after each change.
- The app's "Report an Issue" points at `https://github.com/<owner>/<repo>/issues/new/choose`. Signed-out users are sent to log in first (302).

## Tags and asset names

- Tag `v<semver>` (`v1.2.3`). Put the build number in the release notes, not the tag: `+` in a tag has to be escaped in URLs.
- Asset name `<App>-<version>-<os>-<arch>.<ext>`: `macos-universal`, `windows-x64`, `linux-x64`, `linux-arm64`. Flutter macOS release builds hold arm64 and x86_64 (check with `lipo -archs`), hence `universal`.
- An update check then reads `GET https://api.github.com/repos/<owner>/<repo>/releases/latest`: `tag_name` against the app's version, and the asset whose name ends with `-<os>-<arch>.zip`. Every release must raise the version name, or the check cannot tell builds apart.
- `releases/latest` (page and API) returns the newest release that is **not a prerelease and not a draft** (GitHub REST docs). Publish with `--latest` and without `--prerelease`, or users and the update check stay on the older build.
- With the version in the asset name, `/releases/latest/download/<asset>` only works for that exact version. Link people to `/releases/latest` (the page), not to a file.
- Unauthenticated API calls are rate limited per IP (60 an hour, GitHub docs). Check at most once a day per app and cache the answer (not verified in an app yet).

## Publishing

```sh
shasum -a 256 <App>-*.zip > SHA256SUMS.txt
gh release create v<version> --repo <owner>/<repo> \
  --title "<App> <version>" --notes-file notes.md --latest \
  <App>-<version>-macos-universal.zip <App>-<version>-windows-x64.zip SHA256SUMS.txt
```

- Files from a GitHub Actions run uploaded without the wrapping zip (the artifact is named `<App>-<version>-<os>-<arch>.zip` itself): `gh run download` unpacks the app's own zip into a folder and fails on a `.deb` ("not a valid zip file"). Get the original bytes with `gh api repos/<owner>/<repo>/actions/artifacts/<id>/zip > <name>`, then compare `shasum -a 256` with the `digest` from `gh api repos/<owner>/<repo>/actions/runs/<run>/artifacts` (checked 2026-12-16).
- Unsigned or unnotarized builds: say in the notes that the first open warns and link the README's install steps. `SHA256SUMS.txt` lets users check a file (`shasum -a 256` on macOS, `Get-FileHash` in PowerShell).
- Before uploading, list what the zip holds: the bundled asset folder (for example a `.env` in `flutter_assets`) must contain only values that are already public (URLs, anon keys, client IDs).

## Homebrew tap (macOS)

Set up and tested 2026-12-16 on a GitHub runner (`macos-15`, Homebrew 7.0.21) with a notarized zip.

- Your own tap needs no review: a public repo `<owner>/homebrew-tap` with `Casks/<app>.rb`. Users run `brew install --cask <owner>/tap/<app>`, and the full name also trusts that one cask (Homebrew asks for trust on taps that are not official). Homebrew's own list weighs how known the app is: try it later
- Worth it once people ask or Mac downloads grow: it makes installing easier, it does not bring users
- Cask: `version`, `sha256`, `url` with `#{version}`, `livecheck` with `strategy :github_latest`, `depends_on macos: :<release>`, `app`, `uninstall quit: "<bundle id>"`, `zap trash:` with the sandbox container and Application Scripts folders
- No step at a release: a daily workflow in the tap reads `releases/latest`, takes the zip's SHA-256 from the asset's `digest` in the API, rewrites both lines, tests, then pushes with `GITHUB_TOKEN`. GitHub turns schedules off in a public repo after 60 days without activity (GitHub docs, not seen here)
- Test on the runner, not on a Mac where the app is in use: `uninstall quit:` quits it. Steps: `brew style`, `brew audit --cask --online`, install, `spctl --assess`, open, uninstall with `--zap`
- `open` hangs on the runner: brew keeps the quarantine mark, so macOS waits for a click on Open. Run `xattr -dr com.apple.quarantine <app>` first, in the test only
- A second app in the same tap (2026-12-29): add its cask, then run the workflow once per app with a `matrix` (token, app name, source repo, zip name) and `fail-fast: false`. Two jobs may both push a bump, so fetch and rebase before `git push`. The rebase itself is not seen in a real bump yet
- `url ... verified:` gives a deprecation warning on Homebrew's stable version of 2026-12-29: leave it out
- A red run with a job "cancelled" and no failed step can be the queue: a macOS job that got no runner was cancelled after 15 minutes (2026-12-29). Read the annotations, then `gh run rerun <id> --failed`
- App already there from the zip: `--adopt` takes over the same version, `--force` overwrites any. Both tested

## Issue forms

- `.github/ISSUE_TEMPLATE/bug_report.yml` with required platform (dropdown, `multiple: true`), app version, device and system, steps, expected, actual. A `markdown` block on top: issues are public, never post a PIN, password, email or private copied text.
- `config.yml`: `blank_issues_enabled: false` and `contact_links` for private reports. A link to the README section that gives the email is used instead of `mailto:`: whether `mailto:` is accepted there was not verified.
- Platform labels (`macos`, `windows`, ...) are made by hand; a dropdown answer does not set a label.
- Prefilling the form from the app: `github-issue-form-prefill`.

## Community files (decided 2026-12-15)

- **SECURITY.md: add it.** Without it, the only paths in a public repo are a public issue or a plain email, so a vulnerability tends to land in an issue. GitHub links the file from the Security tab.
- Turn on private vulnerability reporting: `gh api -X PUT repos/<owner>/<repo>/private-vulnerability-reporting`, check with a `GET` on the same path (`{"enabled":true}`, checked live). SECURITY.md then links `https://github.com/<owner>/<repo>/security/advisories/new`, with an email for people without an account.
- Keep SECURITY.md short: where to report, what to include, never send a PIN or password, which versions get fixes (the latest), and a link to the README's privacy section. Do not copy another app's "no telemetry" style promises: they are false for an app with analytics, crash reports or ads.
- One line under the README's feedback section points to SECURITY.md: issues are public.
- CONTRIBUTING.md: skip. Nobody sends code to a repo with no source, and the README's feedback section plus the issue forms already say how to report.
- CHANGELOG.md: add it once the site also needs a changelog page (decided 2026-12-21), and make it the one user-facing list the others read from, or it drifts. Rules that held:
  - Written for users from the source repo's internal changelog, every platform (phone-only lines say so), with no migration numbers, build numbers, commit hashes or internal doc paths
  - One entry per version name, `## <version> (<date>)`, with New, Changed and Fixed. A desktop release's "What's new" is the desktop lines of the entries since the last desktop release
  - The release check script fails when the entry for the version being built is missing, or differs from the pushed file
  - Push it before the release, since the site reads the pushed file (`starlight-docs-on-workers-assets`, "A page from another repo")
- The community profile API (`GET repos/<owner>/<repo>/community/profile`) does not list SECURITY.md and counts only Markdown issue templates, not `.yml` forms: its "no" there is not a missing file.

## Before going public

- Anyone can download, not only invited testers. A backend sized for a few testers (a free database plan) can fill up: check the per-account limits and their sum (`supabase-free-plan-capacity`).
- macOS: a Developer ID zip that is not notarized needs Open Anyway on each Mac (`flutter-macos-developer-id-release`). Notarize before a wide audience.
- Windows: an unsigned exe shows SmartScreen's "More info, Run anyway".
