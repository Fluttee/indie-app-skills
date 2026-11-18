# Hosting, domains and renames

## Custom domain vs GitHub Pages project site

`user.github.io/repo/` limits:
- `robots.txt` only counts at the host root, so a project site cannot have its own.
- The URL changes if the repo is renamed (GitHub Pages does not redirect old project paths).
- Brand reads as "github.io".

A custom domain (or a subdomain of the developer's domain, for example `app.example.dev`) fixes all three. Pick the form users type: no hyphen (`memstats`, not `mem-stats`).

When moving, update every place at once: canonical, `og:url`, `og:image`, JSON-LD URLs, robots, sitemap, README, repo homepage field, app code that links to the site, list PRs. Then turn off the old host so there is one copy (old URL returns 404 or 301).

## Cloudflare Pages

Dashboard menu names below were correct when written; the Cloudflare UI moves things, so search the setting name if a path differs. Verify every header with `curl -sI`.

- Static site with no build: build command empty, output directory = site folder (or repo root on a dedicated branch).
- Clean URLs: `/privacy.html` redirects to `/privacy`. Link to the clean form.
- `404.html` at the output root is served with status 404 for unknown paths.
- Pages has no ignore file: every file in the output folder is public. Keep repo-only files out of the site branch or folder, or send `X-Robots-Tag: noindex` for them in `_headers`.
- `_headers` example (cache headers for assets: see landing-page-seo references/performance.md):

```
https://:project.pages.dev/*
  X-Robots-Tag: noindex

/README.md
  X-Robots-Tag: noindex
```

  Check that the production `pages.dev` URL and a branch preview URL both return the header (`curl -sI https://<project>.pages.dev/`), and that the custom domain does not.

### Branch control

Settings, Builds and deployments, Branch control:
- Production branch: the site branch (for example `page` or `main`). Verify, do not assume.
- Preview branches: None, or custom branches that exclude app branches. Otherwise every push to the app branch builds a useless preview (`main.project.pages.dev`) with the whole source as static files.

### Stray "Workers Builds" check

Symptom: GitHub shows a failing `Workers Builds: <name>` check with "Preview creation failed: This Worker does not exist on your account" on branches that should not deploy. Cause: the dashboard's "Import repository" flow created a Worker build connection next to the Pages project. Fix: Workers and Pages, Overview, find the Worker entry, Settings, Build, Disconnect (or delete the Worker). Old failed checks stay in history; new commits are clean.

### www

If `www.domain` does not resolve, add a proxied `CNAME www` record (target the apex or the Pages domain) and a Redirect Rule `www` to apex with 301, preserving path and query. Check with `curl -s -o /dev/null -w '%{http_code} %{redirect_url}' https://www.domain/`.

## App link files (iOS Universal Links, Android App Links)

Both live under `/.well-known/` on the landing domain and must be served over HTTPS with status 200 and no redirect.

- iOS `apple-app-site-association` (no extension): `appIDs` is `<TEAM_ID>.<bundle id>`, `components` lists only the paths the app handles (for example `[{ "/": "/app" }]`), so blog and other pages still open in the browser. Same paths as the Android intent-filter.
- Android `assetlinks.json`: SHA-256 of the Play App Signing key (plus the upload and debug keys if needed).
- Cloudflare Pages serves a file without an extension as `application/octet-stream`. Add a `_headers` rule with `Content-Type: application/json` for both files.
- Static site generators often skip dot folders: make sure `.well-known` is copied to the output (for example an 11ty passthrough) and check the built folder.
- After deploy, check the site: `curl -sI https://<domain>/.well-known/apple-app-site-association` (200, `application/json`, no redirect).
- Then check Apple's CDN, which is what devices read, not the site: `curl -s https://app-site-association.cdn-apple.com/a/v1/<domain>`. **It can take about a day to show a new or changed file.** Note this check as a follow-up for the next day instead of debugging the app. Test on a device only after the CDN returns the new file (reinstall the app so it fetches again).
- Android check: `https://digitalassetlinks.googleapis.com/v1/statements:list?source.web.site=https://<domain>&relation=delegate_permission/common.handle_all_urls`, and on a device `adb shell pm get-app-links <package>`.
- Team ID change (app moved to another developer account): add the new `<TEAM_ID>.<bundle id>` next to the old one before the transfer (the CDN delay). Keep the old one while users still run builds signed by the old team, which can be months: their app ID keeps the old prefix. More in the `apple-app-transfer` skill.

## Renaming a repo or slug

What GitHub redirects: repo web URLs, git clone and fetch, release download URLs (as long as no new repo takes the old name).
What it does not: GitHub Pages project URLs on `user.github.io/repo` (a custom domain on Pages is not affected), and copies of the old URL stored outside GitHub (lists, store pages, app binaries already shipped) keep pointing at the old name until edited.

Naming convention that avoids most renames: display name in PascalCase (`MemStats`), URL slugs lowercase. GitHub topics must be lowercase anyway.

Before renaming, list and update:

| Place | Action |
|---|---|
| Landing page links, canonical, JSON-LD | replace |
| App code that builds GitHub URLs (update checks, bug report links) and its tests | replace, run tests |
| README, current docs | replace |
| Historical docs (release logs of past versions) | keep the old name; they record what happened |
| Repo homepage field, git remotes | update |
| Open PRs on external lists | update before merge, re-verify URLs |
| Old GitHub Pages URL | add a redirect page or accept the 404 |

Rename as early as possible (days after launch, before lists merge). Moving a repo to an organization later is also redirected by GitHub, but update lists and links when convenient.

## Deploy branch hygiene (site on a separate branch)

- Remove files the site does not need from the site branch: `.github/FUNDING.yml` (GitHub reads it only from the default branch), duplicate README and CHANGELOG, unused source images.
- Keep: LICENSE if the site shows it, `.gitignore`, assets that external lists use (for example the old GIF screenshot).
