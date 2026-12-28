# Hosting, domains and renames

## Custom domain vs GitHub Pages project site

`user.github.io/repo/` limits:
- `robots.txt` only counts at the host root, so a project site cannot have its own.
- The URL changes if the repo is renamed (GitHub Pages does not redirect old project paths).
- Brand reads as "github.io".

A custom domain (or a subdomain of the developer's domain, for example `app.example.dev`) fixes all three. Pick the form users type: no hyphen (`rambrand`, not `ram-brand`).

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

## Moving a static site from Cloudflare Pages to Workers static assets

Verified 20/11/2026 with Wrangler 4.165.0 on two static sites (one with a build step, one plain files on a site branch), both on zones in the same account.

Config (`wrangler.jsonc` next to the output folder, no `main`):

```jsonc
{
  "name": "<site>-site",
  "compatibility_date": "<date>",
  "assets": {
    "directory": "./<output folder>",       // "." for plain files at the repo root
    "not_found_handling": "404-page",      // 404.html with status 404, like Pages
    "html_handling": "auto-trailing-slash" // same URL shapes as Pages
  },
  "routes": [{ "pattern": "<host>", "custom_domain": true }],
  "workers_dev": false,   // one copy of the site, no noindex rule needed
  "preview_urls": false
}
```

- `_headers` and `_redirects` in the assets folder work as on Pages and are not served. Drop the `https://:project.pages.dev/*` noindex rule.
- Assets folder at the repo root: add `.assetsignore` with `wrangler.jsonc`, `.gitignore`, `.git` and `.wrangler`. In a git worktree `.git` is a file and was listed as an asset until ignored.

Safe cutover order:
1. Record the live site first: for every built file, the clean URL, `.html` and trailing slash forms, plus redirects, a missing path and `/.well-known/*`. Keep status, `Location`, `Content-Type`, `Cache-Control` and a body hash.
2. Deploy once with a throwaway config (`-c`, no route, `workers_dev: true`) and diff it against step 1.
3. `wrangler deploy` with the route fails with code 100117 ("already has externally managed DNS records") while the Pages CNAME exists. `override_existing_dns_record: true` on `PUT /accounts/<id>/workers/domains` did not help either. The Wrangler OAuth token has no DNS scope, so delete the CNAME to `<project>.pages.dev` in the dashboard, then attach the domain at once (`wrangler deploy` or the same PUT). The site kept answering 200 during the switch, and the Worker took over within about a minute.
4. Diff again on the real domain. Merge the config, then connect Workers Builds (Worker, Settings, Builds, Connect): repo, production branch, build and deploy commands, root directory under Advanced settings, untick preview builds. Connecting does not start a build, the first one waits for the next push, so merge the config before connecting or the first build runs without it.
5. Wait for one push-triggered build to pass, then delete the Pages project (the only rollback until then):
   - Detach the deactivated custom domain from the Pages project first (`DELETE /accounts/<id>/pages/projects/<project>/domains/<host>`). The Worker custom domain kept serving.
   - `wrangler pages project delete` fails with code 8000076 when the project has many deployments (about 200 here). Delete the old deployments first (`DELETE .../deployments/<id>?force=true`, all except the canonical one), at about one request per second: faster calls hit rate limit 10429.

Workers Builds notes:
- Node version: the build read `.nvmrc` in the root directory (`22` gave Node 22.x).
- Build watch paths: on a monorepo with root directory `/landing`, write the include path from the repo root (`landing/*`), as in the Cloudflare examples. With it, a docs-only push did not build and a push that changed files under `landing/` did (checked 25/11/2026). Default is `*`, which rebuilds on every push.
- Repo missing from the Connect list: the Cloudflare Workers and Pages GitHub App only sees the repos granted to it. Add the repo in GitHub, Settings, Applications, Cloudflare Workers and Pages, Configure, Repository access (GitHub asks for sudo re-auth, so the owner does it), then reopen Connect (checked 30/11/2026).
- API token in Advanced settings: "Create new token" makes a build token for this Worker. The default may be another project's token, so pick on purpose.
- Connect dialog prefills (checked 15/12/2026): typing in the Repository field can leave another repo of the same Git account selected (the text showed `<typed>Other-Repo`). Clear it with the x, type again and pick from the list, then check that Production branch followed (it switched to `master` once the right repo was picked). The root directory field is called Path under Advanced settings, and the dialog has no watch path field: after Connect, set Include paths in Settings, Builds and Save (the default `*` stays until then). "Enable Preview builds" is ticked by default.
- Static site with no build step: leave the build command empty, deploy command `npx wrangler deploy`, root directory the site folder. Push a commit that touches the watched folder to run the first build; the `Workers Builds: <name>` check then shows on the commit (checked 30/11/2026, first build passed in about a minute).
- Moving the site from its own branch into a folder of the main branch (checked 03/12/2026): bring the branch in with its history (`git subtree add --prefix=<folder> origin/<site branch>`), push, then change Production branch to `main` and Root directory to `/<folder>` in Settings, Builds. Saving the settings does not start a build. "Retry build" on an old build rebuilds that old commit of the site branch with the new settings and fails at cloning with `Failed: root directory not found`; a failed build does not replace the live deployment. Push a commit that touches the folder to get the first build from `main`, then diff every URL against a record taken before the switch (status, `Content-Type`, body hash). Rollback until then: set the branch and root directory back.
- Dashboard tip: typing `/` outside a focused field opens the quick search. Click into a tag input (include paths) before typing a path.

Renaming a Worker (checked 25/11/2026): changing `name` in `wrangler.jsonc` and deploying creates a second Worker with no secrets, cron or custom domain. Rename the existing one first, then change `name` and deploy:
- `PATCH /accounts/<id>/workers/workers/<worker id>` with `{"name": "<new name>"}` (ids from `GET /accounts/<id>/workers/workers`) worked with the Wrangler OAuth token. Secrets, the custom domain, cron triggers and bindings stayed on the renamed Worker.
- Check after: `GET /accounts/<id>/workers/domains` names the new service, `wrangler secret list --name <new name>`, the schedules, and a health URL.
- The `workers.dev` hostname follows the name, so a client that calls it directly breaks.

Differences seen after the move:
- Redirects for `.html` and trailing slash are 307, Pages sent 308. Not configurable in `html_handling`.
- `Content-Type` of HTML and text has no `; charset=utf-8`. HTML files need `<meta charset>`, and app clients should decode JSON as UTF-8 explicitly.
- Zone features did not apply to the Worker responses: the zone Browser Cache TTL (Pages answered `max-age=14400` for CSS, JS and images, the Worker answers `max-age=0`) and Email Address Obfuscation. Set the cache in `_headers` to keep it.
- 404 pages get the `Cache-Control` of the matching `_headers` rule (for example a missing `/assets/x.png` gets the asset cache). Pages answered `no-store`.
- Web Analytics: a zone site with automatic setup still injects the beacon into the Worker HTML (checked on a custom domain). The beacon is injected only for browser-like requests: test with a browser User-Agent and `Accept: text/html`, plain curl gets none.

## Moving a live site to a new domain while installed apps keep the old one

Checked 28/12/2026 on a Workers static assets site, both zones in one Cloudflare account. Builds already in the stores have the old host compiled in (App Links, Universal Links, QR and email links), so the old host stays for good and only its web pages redirect.

Order:
1. Add the new host as a second `custom_domain` route on the same Worker. Workers Builds created the DNS record in the new zone by itself. Compare both hosts path by path (status, `Content-Type`).
2. Change canonical, `og:url`, JSON-LD, sitemaps, `robots.txt` and `llms.txt` to the new host. Keep the old host as an `alternateName`.
3. Add one Redirect Rule in the old zone: 302 first, 301 after a test on real phones. A Redirect Rule runs before a Worker on a custom domain, so no Worker code is needed. Preserve the query string.
4. Add the new site to Search Console and Bing, submit the sitemap, ask for indexing. Leave the old sitemaps a few weeks so crawlers find the redirects.
5. Then the links inside the app, remote config, store pages, OAuth branding and lists.

Rule for step 3 (the target is `concat("https://<new host>", http.request.uri.path)`):

```
(http.host eq "<old host>"
 and not http.request.uri.path in {"<app link path>" "/app-ads.txt" "<each css, js and image those pages load>"}
 and not starts_with(http.request.uri.path, "/.well-known/"))
```

- Never redirect `/.well-known/*`: the app link files must answer 200 on the old host. Check Apple's CDN and Google's `assetlinks` API again after the rule is on.
- Leave out the files the app link pages load too, or a strict CSP blocks them after the redirect to another origin.
- Email sending domains, the bundle ID and extension IDs do not move with the site.
- New zone settings: Always Use HTTPS, Crawler Hints, its own Web Analytics site, AI crawler settings, and no-email records (SPF `v=spf1 -all`, DMARC `p=reject`, empty DKIM) if it sends none.
- A Worker custom domain matches its exact host only: `www` needs its own proxied record (`A 192.0.2.1`) plus a redirect rule.
- Bing's CNAME check fails while the record is proxied: set it to DNS only.
- Not verified yet: Search Console's Change of Address from a subdomain, and how long indexing takes on the new host.

## App link files (iOS Universal Links, Android App Links)

Both live under `/.well-known/` on the landing domain and must be served over HTTPS with status 200 and no redirect.

- iOS `apple-app-site-association` (no extension): `appIDs` is `<TEAM_ID>.<bundle id>`, `components` lists only the paths the app handles (for example `[{ "/": "/app" }]`), so blog and other pages still open in the browser. Same paths as the Android intent-filter.
- Android `assetlinks.json`: SHA-256 of the Play App Signing key (plus the upload and debug keys if needed).
- Cloudflare Pages serves a file without an extension as `application/octet-stream`. Add a `_headers` rule with `Content-Type: application/json` for both files.
- Static site generators often skip dot folders: make sure `.well-known` is copied to the output (for example an 11ty passthrough) and check the built folder.
- Deploy by hand: install from the lockfile first (`npm ci`), then build. 11ty 3.1.7 skips a missing passthrough file without an error, so with old `node_modules` a library copied from there was left out, the build passed and sign-in broke live (seen 2026-12-16). Stop the build in the config when such a file is missing (`existsSync`, then throw), and compare every built file with the live site after the deploy, libraries included.
- After deploy, check the site: `curl -sI https://<domain>/.well-known/apple-app-site-association` (200, `application/json`, no redirect).
- Then check Apple's CDN, which is what devices read, not the site: `curl -s https://app-site-association.cdn-apple.com/a/v1/<domain>`. **It can take about a day to show a new or changed file.** Note this check as a follow-up for the next day instead of debugging the app. Test on a device only after the CDN returns the new file (reinstall the app so it fetches again).
- Android check: `https://digitalassetlinks.googleapis.com/v1/statements:list?source.web.site=https://<domain>&relation=delegate_permission/common.handle_all_urls`, and on a device `adb shell pm get-app-links <package>`.
- Team ID change (app moved to another developer account): add the new `<TEAM_ID>.<bundle id>` next to the old one before the transfer (the CDN delay). Keep the old one while users still run builds signed by the old team, which can be months: their app ID keeps the old prefix. More in the `apple-app-transfer` skill.

## Renaming a repo or slug

What GitHub redirects: repo web URLs, git clone and fetch, release download URLs (as long as no new repo takes the old name).
What it does not: GitHub Pages project URLs on `user.github.io/repo` (a custom domain on Pages is not affected), and copies of the old URL stored outside GitHub (lists, store pages, app binaries already shipped) keep pointing at the old name until edited.

Naming convention that avoids most renames: display name in PascalCase (`RamBrand`), URL slugs lowercase. GitHub topics must be lowercase anyway.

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
