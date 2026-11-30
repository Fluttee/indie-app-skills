---
name: npm-publish-workspace-cli
description: Publish a CLI or MCP server from a pnpm monorepo to npm when it depends on an internal workspace package. Use when choosing npm package names, bundling a private workspace package instead of publishing it, packing and smoke-testing tarballs, and setting up tag-triggered publishing with provenance. Excludes publishing libraries meant to be imported.
---

# Publish a workspace CLI to npm

Verified on 2026-11-30 with pnpm 11.8.0, npm 10.9.9, tsup 8.x, Node 22.
Items marked **(not verified)** come from docs or prior knowledge and were not
exercised end to end.

## Naming

- Check a name is free with `npm view <name>`: `E404` means free. A scope
  (`@org/x`) needs an npm org of that name first, an unscoped name does not.
- The package name and the `bin` command can differ. `npx <package> <args>`
  runs the package's only `bin` even when its name differs, so a long,
  searchable package name can still install a short command.
- Avoid short prefixes that already mean something on npm (e.g. `sb` is the
  Storybook CLI). Search terms in the name help people find a free tool.
- Naming a third-party tool after a product ("tool for X") is common on npm.
  Add "Not affiliated with or endorsed by X" to the description and README, do
  not use the product's logo, and never publish under the vendor's scope.
- A package name equal to its `bin` keeps `npx <name>` and the installed
  command the same. It may differ from the repo name: `repository.url` links
  them. Renaming a GitHub repo only to match redirects repo URLs, but a GitHub
  Pages project site moves to the new path **(not verified: assumed no
  redirect for Pages)**.

## Bundle the internal package instead of publishing it

- tsup externalizes only `dependencies` and `peerDependencies`. Move the
  internal `workspace:*` package to `devDependencies` and tsup inlines it.
  Third-party runtime deps stay in `dependencies`.
- Check the build: `rg "<internal-scope>/" packages/<pkg>/dist` must find
  nothing.
- When renaming a scope, search with `rg --hidden -g '!.git/**'`: plain `rg`
  skips `.github/`, and a stale `pnpm --filter <old-name>` in a CI workflow
  matches no project.
- `workspace:*` ranges are rewritten only by `pnpm pack` / `pnpm publish`.
  `npm publish` from the package folder ships them as is and breaks install.
- `pnpm pack` adds the workspace root `LICENSE` when the package has none.
  It also rewrites the bundled package in `devDependencies` to a plain version;
  that is harmless because consumers never install dev dependencies.

## Smoke-test before publishing

```bash
(cd packages/<pkg> && pnpm pack --pack-destination <tmp>)
cd <empty-dir> && npm i --no-save <tmp>/<pkg>-<ver>.tgz
./node_modules/.bin/<bin> --version
```

For an MCP stdio server, pipe one `initialize` JSON-RPC line into the bin and
check `serverInfo` comes back.

## First publish with passkey 2FA

Verified 2026-11-30 with npm 10.9.9 on macOS.

- An account whose 2FA is a passkey or security key has no OTP code, so
  `--otp` cannot be used. npm then authenticates through the browser, but only
  when stdin and stdout are a TTY. Without a TTY (agent shell, CI, piped
  output) it fails with `EOTP` and prints no link.
- From a non-interactive shell, wrap it in a pseudo-terminal and keep stdin
  open: `sleep 900 | script -q /dev/null sh -c 'npm publish <tgz> --access public'`.
  npm prints `Authenticate your account at: https://www.npmjs.com/auth/cli/<id>`
  and polls until the passkey is confirmed in the browser.
- One approval covered a second `npm publish` run right after it.
- After `+ <name>@<version>`, the registry can take a few minutes to serve the
  new version: `npx <name>@<version>` gives `ETARGET` until then. Wait for
  `dist-tags.latest` on `https://registry.npmjs.org/<name>` before testing or
  pushing a release tag.

## Tag-triggered publishing (trusted publishing)

- Workflow on `push: tags: ["v*"]` with `permissions: id-token: write`; build,
  test, check the tag equals each package version, `pnpm pack` each package,
  then `npm publish <tgz> --access public`.
- Trusted publishing (OIDC, no token) needs npm >= 11.5.1; Node 22 ships npm 10,
  so install a newer npm in the job **(not verified end to end)**.
- The trusted publisher is configured per package on npmjs.com, which needs the
  package to exist, so the first publish is manual **(not verified)**.
- Provenance needs `repository.url` in `package.json` to match the GitHub repo
  (add `directory` for a monorepo package).
