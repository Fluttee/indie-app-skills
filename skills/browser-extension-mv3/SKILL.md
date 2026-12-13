---
name: browser-extension-mv3
description: Build a Manifest V3 browser extension for Chrome and Firefox that signs in to Supabase, keeps an end-to-end encryption key and talks to an existing app's backend. Covers picking the build tool (WXT), one Supabase client in the background with the popup asking by message, keeping the key as non-extractable WebCrypto keys in IndexedDB, offline session handling, email-code sign-in without account creation or enumeration, permissions, TypeScript byte types for WebCrypto, and loading the extension in an automated test now that branded Chrome refuses --load-extension. Use when the user asks for "a browser extension", "a Chrome extension", "an extension version of the app", or ports app crypto to the browser.
---

# Browser extension (MV3) for an app with Supabase and E2EE

Checked 2026-12-14 with WXT 0.21.5 (Vite 8), `@supabase/supabase-js` 2.120, TypeScript 5, Vitest 5, Playwright's Chromium (`chromium` channel, headless) against a hosted Supabase project. **Not yet checked in a real Firefox or on the stores.**

## Activation triggers

- An extension that reuses an app's account, rows and encryption, for computers without the app.
- Crypto that must match another language byte for byte (see the `encrypted-row-binding` skill for the row format and shared vectors).

## 1. Build tool

- **WXT**: one source for Chrome and Firefox (`wxt build`, `wxt build -b firefox --mv3`), file-based entrypoints, `srcDir`, `manifest` as a function of the browser, `wxt zip` for the stores, a Vitest plugin (`wxt/testing/vitest-plugin`) with a fake `browser`. Actively released.
- Plasmo: last release 2025-05 when checked. CRXJS: a Vite plugin, Chrome first.
- Import from subpaths in WXT 0.21: `import { browser } from 'wxt/browser'`, `import { defineBackground } from 'wxt/utils/define-background'`.
- Env values at build time: `vite: () => ({ envDir: '..', envPrefix: ['WXT_', '<PREFIX>_'] })` reads the app's `.env` at the repo root and exposes only those prefixes. Only public values (project URL, anon key) belong there.
- Firefox needs `browser_specific_settings.gecko.id` and `data_collection_permissions` (`{ required: ['none'] }` when nothing is collected). That key is read from Firefox 140 and Firefox for Android 142, so set `strict_min_version: '140.0'` and `gecko_android.strict_min_version: '142.0'`, or `web-ext lint` warns (checked 2026-12-14). Run `npx web-ext lint -s <firefox build>` before a submission: it is the linter AMO runs.

## 2. Architecture

- **One Supabase client, in the background** (service worker on Chrome, event page on Firefox). The popup asks it with `runtime.sendMessage`. Two clients (popup and worker) would share one refresh token and can end the session in a refresh race, and a send started from the popup keeps going after the popup closes.
- The popup then does not bundle supabase-js (about 8 KB instead of about 250 KB). Keep shared constants in a module the popup can import without pulling the service in.
- `onMessage`: call `sendResponse` and `return true`; Chrome and Firefox both take it. Check `sender.id === browser.runtime.id`.
- Register listeners synchronously inside `defineBackground`. Create context menus in `runtime.onInstalled` after `contextMenus.removeAll()`.
- Do not cache a rejected promise for the lazy service: reset it in `.catch`, or every later message fails until the worker restarts.
- `setTimeout` in the worker is fine for a few seconds (badge reset); clear the previous timer.

## 3. Supabase auth in the extension

- Storage adapter on `chrome.storage.local` (`getItem`, `setItem`, `removeItem`), `persistSession: true`, `autoRefreshToken: true`, `detectSessionInUrl: false`.
- **Offline is not a sign-out.** With an expired access token and no network, `getSession()` returns `{ session: null, error }` where `isAuthRetryableFetchError(error)` is true, and the session stays in storage. Throw on that error instead of treating `null` as signed out, or the code drops the user's key and asks the PIN again.
- `signOut({ scope: 'local' })` ends only this session (the JS default is `global`, every device). In 2.120 it removes the local session before the request, so it never hangs on the network.
- **Email code without sign-up**: `signInWithOtp({ email, options: { shouldCreateUser: false } })`. An email with no account answers `otp_disabled` / "Signups not allowed for otp". Show the code screen anyway ("If <email> has an account, a code is on its way."), so the field cannot be used to find accounts.
- The popup closes when the user switches to their mail: keep "code sent to X at T" in `chrome.storage.session` and reopen on the code field.
- CORS: Supabase Auth and REST answered the extension origin without `host_permissions` (checked from Chromium). Edge Functions without CORS headers were not checked.

## 4. Keeping an E2EE key

- Derive the raw key once (PBKDF2 with `deriveBits`), import it as a **non-extractable** AES-GCM `CryptoKey`, and make every HMAC subkey you will ever need at the same time (for example `HMAC(key, "app/content_hash/v1")`), also non-extractable. A non-extractable key cannot make a subkey later, so a missing subkey means asking the PIN again. Zero the raw bytes after.
- IndexedDB stores a `CryptoKey` as is (structured clone), from the worker and from pages. Script can use it but never read its bytes.
- Store the key's id (a hash of the salt) and the user id with it; compare them on each popup open, so a PIN reset elsewhere asks the new PIN at once.
- Firefox private windows may have no IndexedDB (not verified): fall back to memory.
- Say plainly that anyone with the browser profile can use the key; `chrome.storage.session` (memory only) is the stricter choice at the cost of the PIN at every browser start.

## 5. WebCrypto in TypeScript 5.7+

- `Uint8Array` is generic; WebCrypto wants `Uint8Array<ArrayBuffer>`. Use `type Bytes = Uint8Array<ArrayBuffer>` in signatures, or `tsc` fails on every `encrypt`, `importKey` and `digest` call.
- `TextDecoder('utf-8', { fatal: true })` drops a leading BOM like Dart's `utf8.decode`; `fatal` refuses invalid UTF-8.
- Without associated data, leave `additionalData` out: the same tag as an empty AAD in Dart and CryptoKit.
- `atob` accepts missing padding and spaces: fine for GCM-authenticated bytes, not a strict check.
- JS's default string sort compares UTF-16 code units, as Dart's `compareTo`.

## 6. Permissions

- `storage`, `contextMenus`, `clipboardRead` (store warning, needs a written reason), `clipboardWrite`.
- Right-click on a selection: Chrome's `info.selectionText` may lose line breaks (reported, not verified). `activeTab` + `scripting` and `executeScript({ func: () => getSelection().toString() })` reads it in the page; fall back to `selectionText` on pages scripts cannot reach.
- `navigator.clipboard.readText()` and `writeText()` work in the popup (it has focus) with those permissions.

## 7. Automated tests

- Branded Chrome no longer takes `--load-extension`. Playwright's Chromium does: `chromium.launchPersistentContext(dir, { channel: 'chromium', headless: true, args: ['--disable-extensions-except=<out>', '--load-extension=<out>'] })`, then the id from the service worker URL, then `page.goto('chrome-extension://<id>/popup.html')`.
- `context.grantPermissions(['clipboard-read'], { origin: 'chrome-extension://…' })` fails ("opaque origins"); the extension's own permissions are enough.
- Keep the server behind an interface and test the service with a fake; check the crypto against the app's shared vectors, including PIN to key cases.
- Real account steps read the credentials from env vars, never from the repo.
