---
name: starlight-docs-on-workers-assets
description: Add a user docs section (/docs) built with Astro Starlight to an existing hand-written static site served by Cloudflare Workers static assets, without touching the other pages. Covers the public/ passthrough, the build in Workers Builds (build.command, .node-version), clean URLs with drop-trailing-slash, keeping the site's own 404, a strict CSP site-wide with a looser one for the docs (Astro's meta CSP, `_headers` `!` detach), and why Pagefind search fails under CSP (its Worker has its own policy). Use when adding docs, a help center or a knowledge base next to a landing page on Workers or Pages, or when Starlight search shows "Failed to load Pagefind metadata".
---

# Starlight docs on a Workers assets site

Checked 2026-11-28 with Astro 7.4.12, @astrojs/starlight 0.43.1, Wrangler 4, Chrome (desktop), `wrangler dev` locally. Items marked **(not verified)** were not tested. The live deploy through Workers Builds was not checked when this was written.

Placeholders: `<site>` (the site folder, holding `wrangler.jsonc`), `<domain>`.

## Why Starlight

Search (Pagefind), a sidebar, light and dark, "On this page" and Markdown pages out of the box, with no server code. The rest of the site stays hand-written HTML.

## Layout

- Keep every existing page in `<site>/public/`. Astro copies `public/` into `dist/` as it is, dotfiles included (`.well-known/`, `_headers`, `404.html`).
- Docs pages go in `src/content/docs/docs/...` so their slugs start with `docs/`. `src/content/docs/docs/index.md` is `/docs`.
- `src/content.config.ts`: the `docs` collection with `docsLoader()` and `docsSchema()` from `@astrojs/starlight/loaders` and `/schema`.
- `wrangler.jsonc`: `assets.directory` moves from `./public` to `./dist`.
- `.gitignore`: `node_modules/`, `dist/`, `.astro/`.

## Build on Workers Builds

- Astro 7 needs Node 22 or later. Put `24` in `<site>/.node-version`. Locally, with an older Node, use `npx -y -p node@24 -- npm run build` instead of installing it.
- `"build": { "command": "npm run build" }` in `wrangler.jsonc` runs before `wrangler deploy` and `wrangler dev`. So the dashboard can keep "no build command" with `npx wrangler deploy`. Workers Builds installs packages from the lockfile first **(not verified on a live deploy)**.
- Pin exact versions in `package.json` and commit `package-lock.json`.

## Clean URLs

```js
export default defineConfig({
  site: 'https://<domain>',
  trailingSlash: 'never',
  build: { format: 'file' },   // docs/page.html
  ...
});
```

With `"html_handling": "drop-trailing-slash"`, `docs/page.html` is served at `/docs/page`, and `/docs/` redirects to `/docs`. This is the same handling the hand-written pages already use.

## Keep the site's 404

`disable404Route: true` in the Starlight options, so `public/404.html` stays the page for `not_found_handling: "404-page"`.

## CSP

A strict site-wide `_headers` policy (`script-src 'self'; style-src 'self'`) breaks Starlight, which uses inline scripts (theme, search) and inline `style` attributes.

1. Astro's `security.csp` adds a `<meta>` CSP with the hash of each inline script and style element:
   ```js
   markdown: { syntaxHighlight: false }, // Expressive Code draws code blocks; Shiki adds inline styles
   security: { csp: {
     scriptDirective: { resources: ["'self'", "'wasm-unsafe-eval'"] },   // Pagefind runs WebAssembly
     styleDirective: { resources: [
       { resource: "'self'", kind: 'element' },
       { resource: "'unsafe-inline'", kind: 'attribute' },               // Starlight sets style="..."
     ] },
   } },
   ```
   Without the `kind` split, style attributes are blocked (a hash cannot allow them).
2. In `_headers`, take the strict policy off the docs and set a looser one. Both policies apply, so the meta one still narrows scripts to the hashes:
   ```
   /docs
     ! Content-Security-Policy
     Content-Security-Policy: default-src 'none'; script-src 'self' 'unsafe-inline' 'wasm-unsafe-eval'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; media-src 'self'; connect-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'

   /docs/*
     (same two lines)

   /pagefind/*
     ! Content-Security-Policy
     Content-Security-Policy: default-src 'none'; script-src 'self' 'wasm-unsafe-eval'; connect-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'
   ```
   `/docs` and `/docs/*` both, since `/docs/*` does not match `/docs`.
3. **Pagefind's Worker.** Search opens and stays on "Searching...", and the console shows `Failed to load Pagefind metadata`. The cause: `pagefind-worker.js` is a dedicated Worker, and it runs under the CSP header of its own response, not the page's. Under the strict `/*` policy it can neither fetch the index (`connect-src` falls back to `default-src 'none'`) nor compile WASM. The `/pagefind/*` rule above fixes it.

4. **Starlight's own inline scripts Astro does not hash.** Three are blocked with `Executing inline script violates...`: the search button's shortcut hint (it stays hidden) and the two that restore the sidebar's open groups and scroll between pages. Search and theme still work, so it is easy to miss. Copy each `sha256-...` from the console into `scriptDirective.hashes`, and take new ones after a Starlight update. Starlight 0.43.1, Astro 7.4.12, checked live 2026-12-16.
5. Cloudflare Web Analytics needs its script host in both the meta and the header policy: see `traffic-source-tracking`.

`media-src 'self'` lets `<video>` play from the site; `default-src 'none'` blocks it otherwise. The page's CSP decides, not the media file's own response.

`wrangler dev` reads `_headers` once at start: restart it after a change.

## Images and clips in pages

- Screenshots: put them in `src/assets/...` and use Markdown `![alt](../../../assets/<name>.webp)` (relative to the page). Astro writes them to `/_astro/` with `width`, `height` and `loading="lazy"`.
- Clips: a small component (`src/components/Clip.astro`) with the `<video>` and a `<script>`; pages that use it become `.mdx` with an `import` under the front matter (Starlight includes MDX, and `:::note` asides still work there). Videos go in `public/<docs path>/media/` as they are.
- The component's `<script>` is inlined as a module script and Astro adds its hash to the meta CSP, so it runs with no extra rule. Checked in Chrome with `wrangler dev`.
- Starlight styles Markdown images with no border: add one in `customCss` (`.sl-markdown-content img`) when the pictures are light and the theme is dark.

## A page from another repo

For a docs page whose text lives elsewhere, such as a public changelog in the release repo, added as a submodule. Built locally with Astro 7.4.12 and Starlight 0.43.1 on 2026-12-21; the live Workers Builds deploy was not checked.

- A small Node script runs as `prebuild` and `predev` in `package.json` (npm runs them on `npm run build`, which `wrangler deploy` calls). It reads the submodule's file, and when it is not there fetches the raw file from GitHub: Workers Builds docs do not say whether submodules are cloned (checked 2026-12-21, not verified)
- It writes `src/content/docs/docs/<page>.md` with front matter and the file's body (its own `# ` title dropped, as the page title comes from the front matter). Add the written page to `.gitignore` so nobody edits the copy
- Fail the build when neither source works or the text lacks its expected headings: the last good deploy stays live, instead of an empty page going out. Tested with the file moved away and not yet on GitHub (404, the build stops)
- A comment in a `.md` page is `<!-- -->`; `{/* */}` is MDX only
- `tableOfContents: { maxHeadingLevel: 2 }` keeps "On this page" to one line per entry for a long list of versions
- Workers Builds builds only on a push that touches the site's include path: a commit that only moves the submodule pointer deploys nothing. Push the source file first, then deploy with a site change or New deployment

## Sitemap and theme

- Starlight adds `@astrojs/sitemap`, which writes `sitemap-index.xml` for the docs. Keep a hand-written `sitemap.xml` and list both in `robots.txt`.
- Starlight saves the theme under `localStorage['starlight-theme']` (`''` for Auto). A hand-written site with its own theme key does not share the choice with the docs unless one of them is changed: write both keys on every click and read either.
- Starlight's theme menu has Dark, Light and Auto. For a two-state Light/Dark button (no Auto), override it: `components: { ThemeSelect: './src/components/ThemeSelect.astro' }` in the `starlight()` config, with a `<button>` holding `<Icon name="sun">` and `<Icon name="moon">` from `@astrojs/starlight/components`, hidden per `[data-theme]` in a `:global()` style. Its script flips `document.documentElement.dataset.theme`, saves the key(s), and follows the system's `change` only while nothing is saved. Keep Starlight's `ThemeProvider`: its inline pre-paint script already resolves no saved value to the system theme. Starlight renders `ThemeSelect` twice (header, mobile menu footer), so bind every button. Checked with Starlight 0.43.1, Astro 7.4, 2026-12-04 (build and a CDP click test).
- Map `--sl-color-*` (white, gray-1 to gray-6/7, black, accent-low/accent/accent-high) to the site's palette in a `customCss` file, for `:root` (dark) and `:root[data-theme="light"]`.

## Known noise

`astro build` warns "collection i18n does not exist" without an i18n setup. It is harmless.

`wrangler dev` with a `build.command` rebuilds when a watched file changes, and that rebuild can hang (seen 2026-12-21, Wrangler 4): requests then time out with no error. Stop it and start it again after editing.

A headless Chrome `--screenshot` of a `wrangler dev` page never finishes loading. Pass `--timeout=4000`, or serve `dist/` with a plain static server (`python3 -m http.server`, paths with `.html`) for screenshots (seen 2026-12-21).

`astro dev` alone does not serve the `public/*.html` pages at their clean paths (`/` and `/compare` answer 404, `/index.html` works): look at those pages through `wrangler dev`.

## Check

1. `npx wrangler dev` (it runs the build). `curl -sI` the landing page (strict CSP), `/docs` and a doc page (docs CSP), `/pagefind/pagefind-worker.js` (search CSP), a missing path (404 page).
2. In a browser: open search and type a word; the console must have no CSP errors. Switch light and dark. On a page with a clip, check `video.paused` is false and `readyState` is 4.
