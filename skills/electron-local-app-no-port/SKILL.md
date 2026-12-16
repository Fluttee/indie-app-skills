---
name: electron-local-app-no-port
description: Build a small local-first Electron app whose pages are rendered by an in-process web framework (Hono or anything with a fetch handler) over a custom app:// scheme, with no port open for the UI, data in the SQLite built into Node, and Cloudflare D1 query code reused through a thin adapter. Covers the scheme privileges, form posts and redirects, file paths of picked files, a loopback server for a browser extension, and a trial data folder. Use when turning a Workers or Hono web app into a desktop app, when choosing between an Express port and a custom protocol, when native SQLite modules are a build problem, or when a page needs the real path of a dropped file.
---

# Local Electron app without a UI port

Checked 2026-12-16 with Electron 45.7.0 (Node 24.23, Chrome 156), Hono 4.13, esbuild 0.28 on macOS. Windows and packaged builds were not checked.

## Pages over a custom scheme

- Before `ready`: `protocol.registerSchemesAsPrivileged([{ scheme: 'app', privileges: { standard: true, secure: true, supportFetchAPI: true } }])`. After `ready`: `protocol.handle('app', (req) => hono.fetch(req))`.
- Ordinary `<form method="post">`, multi-value `FormData` with non-ASCII text, and 303 redirects all worked. Server-rendered pages need no client framework and no IPC.
- The `Origin` header is null on these posts, so a CSRF check by origin rejects them. No other site can reach the scheme, so leave that check out for the UI.
- A CSP header works as on the web. An empty `data:,` image showed up as a CSP error until `img-src` had `data:`.
- Lock the window: `sandbox: true`, `contextIsolation: true`, `setWindowOpenHandler` returning `deny`, and `will-navigate` that stops everything outside the app's origin. Send `https:` links to `shell.openExternal`.

## Paths of picked or dropped files

`File.path` is gone. Expose one function in the preload: `contextBridge.exposeInMainWorld('desktop', { pathOf: (f) => webUtils.getPathForFile(f) })`. Put the path in a hidden input and the form carries it. Stop `dragover` and `drop` on the whole window, or a file dropped beside the box replaces the page.

## SQLite without a native module

- `node:sqlite` (`DatabaseSync`) is inside Electron's Node, so there is nothing to rebuild per Electron version. It prints an ExperimentalWarning. Foreign keys are on by default, and `?1` style parameters work with positional values.
- D1 query code can run unchanged on an adapter with `prepare().bind().first() / all() / run()` and `batch()`. Make `batch()` a real transaction (`BEGIN IMMEDIATE`, roll back on error), because D1 code relies on that.
- The same numbered migration files can run on both. Track them by name in your own table. Turn foreign keys off while migrating and run `PRAGMA foreign_key_check` before each commit: with them on, a table rebuild (`DROP TABLE parent`) deletes the child rows through `ON DELETE CASCADE`.

## Forms that keep what was typed

A full-page form post that answers with an error page loses rows added by script when the person goes back. Send the form with `fetch` (honor `submitter.formAction`), go to `res.url` when it is ok, and show the error on the same page when it is not. `res.url` after a 303 on the custom scheme was correct.

## A loopback server for a browser extension

Open a port only for what a browser must reach, bound to `127.0.0.1`:

- Any website can send requests to it. Require a pairing token on every route with data, send no CORS headers, and check the `Host` header against `127.0.0.1:<port>` (DNS rebinding).
- The user copies `<port>-<token>` from the app into the extension once. Keep it in the extension's storage and use it only in the service worker, never in a content script.
- Handle `EADDRINUSE` and say it in the UI.

## Running and testing

- Take the data folder and port from environment variables, and call `app.setPath('userData', dir)` before `ready`. Trial runs then never touch real data, and the single instance lock is separate too.
- `electron . --remote-debugging-port=<port>` gives normal CDP: screenshots, console errors and overflow checks without a test framework.
- Unit tests of the data layer and routes run on plain Node (`app.request(...)`), no Electron needed.
