---
name: browser-extension-mv3
description: Build a Manifest V3 browser extension for Chrome and Firefox that signs in to Supabase, keeps an end-to-end encryption key and talks to an existing app's backend. Covers picking the build tool (WXT), one Supabase client in the background with the popup asking by message, keeping the key as non-extractable WebCrypto keys in IndexedDB, offline session handling, email-code sign-in without account creation or enumeration, permissions (host permissions for endpoints without CORS), Realtime from the background, images with OffscreenCanvas, X25519 device linking, a second client for a Third-Party Auth project, OAuth with launchWebAuthFlow, `_locales` with RTL, TypeScript byte types for WebCrypto, and loading the extension in an automated test now that branded Chrome refuses --load-extension, testing the real Firefox popup panel, a popup that opens on its last list, toolbar icon sizing, the Firefox Add-ons (AMO) submission, and filling another site's upload form (moving a large local file from the service worker into the page, attaching it to a file input, pasting into a Draft.js or Tiptap editor), and finding which accounts the browser is signed in to. Use when the user asks for "a browser extension", "a Chrome extension", "an extension version of the app", or ports app crypto to the browser.
---

# Browser extension (MV3) for an app with Supabase and E2EE

Checked 2026-12-14 with WXT 0.21.5 (Vite 8), `@supabase/supabase-js` 2.120, TypeScript 5, Vitest 5, Playwright's Chromium (`chromium` channel, headless) against a hosted Supabase project. Firefox 162's popup panel checked 2026-12-14; AMO and Edge Add-ons both approved (2026-12-17 and 2026-12-14). Chrome Web Store not yet.

## Activation triggers

- An extension that reuses an app's account, rows and encryption, for computers without the app.
- Crypto that must match another language byte for byte (see the `encrypted-row-binding` skill for the row format and shared vectors).

## 1. Build tool

- **WXT**: one source for Chrome and Firefox (`wxt build`, `wxt build -b firefox --mv3`), file-based entrypoints, `srcDir`, `manifest` as a function of the browser, `wxt zip` for the stores, a Vitest plugin (`wxt/testing/vitest-plugin`) with a fake `browser`. Actively released.
- Plasmo: last release 2025-05 when checked. CRXJS: a Vite plugin, Chrome first.
- Import from subpaths in WXT 0.21: `import { browser } from 'wxt/browser'`, `import { defineBackground } from 'wxt/utils/define-background'`.
- Env values at build time: `vite: () => ({ envDir: '..', envPrefix: ['WXT_', '<PREFIX>_'] })` reads the app's `.env` at the repo root and exposes only those prefixes. Only public values (project URL, anon key) belong there.
- Firefox needs `browser_specific_settings.gecko.id` and `data_collection_permissions` (`{ required: ['none'] }` when nothing is collected). That key is read from Firefox 140 and Firefox for Android 142, so set `strict_min_version: '140.0'` and `gecko_android.strict_min_version: '142.0'`, or `web-ext lint` warns (checked 2026-12-14). But `gecko_android` in the manifest makes AMO offer the extension on Firefox for Android, even with that box unticked at upload (seen on the live listing, 2026-12-17). For desktop only, leave `gecko_android` out and accept the one lint warning (`KEY_FIREFOX_ANDROID_UNSUPPORTED_BY_MIN_VERSION`); AMO's upload then has the Android box unticked by itself. Run `npx web-ext lint -s <firefox build>` before a submission: it is the linter AMO runs.

## 2. Architecture

- **One Supabase client, in the background** (service worker on Chrome, event page on Firefox). The popup asks it with `runtime.sendMessage`. Two clients (popup and worker) would share one refresh token and can end the session in a refresh race, and a send started from the popup keeps going after the popup closes.
- The popup then does not bundle supabase-js (about 8 KB instead of about 250 KB). Keep shared constants in a module the popup can import without pulling the service in.
- `onMessage`: call `sendResponse` and `return true`; Chrome and Firefox both take it. Check `sender.id === browser.runtime.id`.
- Register listeners synchronously inside `defineBackground`. Create context menus in `runtime.onInstalled` after `contextMenus.removeAll()`.
- Do not cache a rejected promise for the lazy service: reset it in `.catch`, or every later message fails until the worker restarts.
- **Draw something in the popup before the first `await`** (a spinner). A popup with an empty body has no size, so while the worker wakes on a busy machine a click looks dead: "I click and nothing happens", with no error anywhere (reported on a store build, 2026-12-14). Check it with a stub `chrome` whose `sendMessage` answers after 2 s.
- `setTimeout` in the worker is fine for a few seconds (badge reset); clear the previous timer.
- **The popup is a new page each open**, and the worker sleeps after about 30 s idle, so an in-memory cache in either is gone by the next open. To open on the last list at once: the background keeps the last screen state and the opened items in `chrome.storage.session` (memory only, extension contexts only, cleared when the browser quits or the extension reloads; Chrome quota 10 MB, so catch a failed `set`), tagged with the user id and key id. The popup sends the checked request and the cache read at the same time, draws the cache, then replaces only what differs and reloads the list quietly (keep the scroll). Clear it wherever the key is dropped, and bump a counter there so a read begun before a sign-out does not write it back (checked 2026-12-14).

## 3. Supabase auth in the extension

- Storage adapter on `chrome.storage.local` (`getItem`, `setItem`, `removeItem`), `persistSession: true`, `autoRefreshToken: true`, `detectSessionInUrl: false`.
- **Offline is not a sign-out.** With an expired access token and no network, `getSession()` returns `{ session: null, error }` where `isAuthRetryableFetchError(error)` is true, and the session stays in storage. Throw on that error instead of treating `null` as signed out, or the code drops the user's key and asks the PIN again.
- `signOut({ scope: 'local' })` ends only this session (the JS default is `global`, every device). In 2.120 it removes the local session before the request, so it never hangs on the network.
- **Email code without sign-up**: `signInWithOtp({ email, options: { shouldCreateUser: false } })`. An email with no account answers `otp_disabled` / "Signups not allowed for otp". Show the code screen anyway ("If <email> has an account, a code is on its way."), so the field cannot be used to find accounts.
- The popup closes when the user switches to their mail: keep "code sent to X at T" in `chrome.storage.session` and reopen on the code field.
- CORS: Supabase Auth, REST and Storage answered the extension origin without `host_permissions` (checked from Chromium). An Edge Function that sends no CORS headers, and the presigned URLs of an S3-style store it hands out (Cloudflare R2), fail with "Failed to fetch": list both in `host_permissions` (`<project origin>/*`, `https://*.r2.cloudflarestorage.com/*`), built from the env URL in `wxt.config.ts` (checked 2026-12-14).
- **OAuth (Google)**: `flowType: 'pkce'` on the client, `signInWithOAuth({ provider, options: { redirectTo: browser.identity.getRedirectURL(), skipBrowserRedirect: true } })`, `browser.identity.launchWebAuthFlow({ url, interactive: true })`, then `exchangeCodeForSession(code)` from the returned URL. Needs the `identity` permission (no install warning on Chrome). Run it in the background: the window takes the focus and closes the popup. The redirect is `https://<extension id>.chromiumapp.org/` on Chrome and Edge, `https://<sha1 hex of the gecko id>.extensions.allizom.org/` on Firefox; each must be in Supabase's Redirect URLs, so the Chrome one waits for the store id (Edge Add-ons gives its own id at upload, see 6d). A closed window rejects with "did not approve" (Chrome) or "cancelled" (Firefox). Unit-tested only, not yet run end to end.
- **A second project that trusts the first one's tokens** (Supabase Third-Party Auth, a user's own project): `createClient(url, key, { accessToken: async () => (await main.auth.getSession()).data.session?.access_token ?? null })`. Its REST, Storage and Realtime then use the main session's token (2.120). Map a Storage 403 or "row-level security" to a refusal, but not a 401 (expired token). Read which project to use again before each write and pass that answer down, so one send never puts its blob in one project and its row in the other (checked 2026-12-14).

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

## 5b. Realtime, images, device link

- **supabase-js reuses a channel with the same topic**: a second `channel('x')` returns the first, already subscribed, so a second listener never gets events. Use a unique topic per subscription (`rows:<user>:<uuid>`), and keep one subscription in the background fanned out to every open popup through `runtime.connect` ports; end it when the last port disconnects. Reload on the second and later `SUBSCRIBED` (a reconnect), debounce reloads, and reconnect a popup port the worker dropped (checked 2026-12-14).
- Images in the service worker: `createImageBitmap(blob)` and `OffscreenCanvas.convertToBlob({ type, quality })` work there (no DOM). The clipboard takes only `image/png` (`new ClipboardItem({ 'image/png': blob })`), so convert other types before writing.
- X25519 in WebCrypto (`generateKey({ name: 'X25519' })`, `deriveBits`): Chrome 133 and Firefox 130 (MDN, Firefox not run yet); Node 22 runs it for tests. Catch the error and say to update the browser on older ones.

## 5c. Languages

- `public/_locales/<dir>/messages.json` at the project root (WXT's `public/`, not under `srcDir`), `default_locale: 'en'`, `description: '__MSG_extDescription__'`. Run `wxt prepare` after adding keys: WXT types `browser.i18n.getMessage` keys from the English file.
- Directory names must be Chrome locale codes: `pt_BR` and `pt_PT`, `zh_CN`, not `pt` or `zh` (Chrome's list; whether a bare `pt` is refused was not checked). A missing region gets English, so copy `pt_BR` to `pt_PT` when the app has one Portuguese.
- Placeholders: `"message": "Sent to $NAMES$"` with `"placeholders": { "names": { "content": "$1" } }`. Wrap `getMessage` with an English fallback for unit tests (the fake browser has no messages).
- Times: `Intl.RelativeTimeFormat(browser.i18n.getUILanguage(), { numeric: 'auto', style: 'short' })` needs no strings ("now", "5 min. ago"; with `numeric: 'auto'` Vietnamese says "Hôm kia" for 2 days).
- Arabic: `document.documentElement.dir` from `getMessage('@@bidi_dir')`, `text-align: start`, and `dir="auto"` on user content so an English copy keeps its own direction.
- Translate with a cheaper model, reusing the app's own strings for every shared label; check each file parses, has the English key set and keeps every `$X$`.

## 6. Permissions

- `storage`, `contextMenus`, `clipboardRead` (store warning, needs a written reason), `clipboardWrite`.
- Right-click on a selection: Chrome's `info.selectionText` may lose line breaks (reported, not verified). `activeTab` + `scripting` and `executeScript({ func: () => getSelection().toString() })` reads it in the page; fall back to `selectionText` on pages scripts cannot reach.
- `navigator.clipboard.readText()` and `writeText()` work in the popup (it has focus) with those permissions.

## 6b. Icons

- The toolbar draws `action` icons at 16 px (32 on HiDPI). A full app icon (tile with padding, glyph about half the tile) leaves the glyph about 7 px there. Make the 16 and 32 px icons from a separate source: the tile edge to edge, the glyph at about 64 %; keep the app icon for 48 (extensions page) and 128 (stores). A glyph alone vanishes on a dark toolbar, and only Firefox has `theme_icons` for light and dark (checked 2026-12-14).
- ImageMagick (7, its own SVG renderer) drew an SVG with a `linearGradient` black: render the SVG with Playwright's Chromium (`locator('svg').screenshot({ omitBackground: true })`), then scale with `sips`.

## 6c. Firefox Add-ons (AMO) submission

Done 2026-12-14 with an existing Mozilla account:
- AMO asks for two-step sign-in (`acr_values=AAL2`); a deep link into the submit flow can hang on a blank `accounts.firefox.com/authorization` page: open `addons.mozilla.org/developers/` and use its button instead.
- Steps in order: distribution agreement (the owner accepts) → "On this site" → upload the zip (it runs the same linter as `web-ext lint`; untick Firefox for Android when `gecko_android` is set only for the linter and the extension was not tried there) → Describe page (summary, description with some Markdown, up to 3 categories: there is no Productivity, so "doesn't fit" = Other; a license; "has a privacy policy" asks for the **full text**, not a URL; notes to reviewer) → Submit Version → **then** "Do you need to submit source code?" (Yes for a Vite/WXT bundle, upload `wxt zip`'s `*-sources.zip`; build steps go in the notes) → done.
- AMO does not take the icon from the package: upload the 128 px icon, the screenshots and captions, and the homepage on Manage Listing (Edit Product Page) after submitting.
- The review account goes in the reviewer notes, typed by the owner. Public build-time values (project URL, anon key) can go there too: they are in the package already.
- Review: an automated approval came 3 days after the submission ("tentatively approved", a person may review later). `https://addons.mozilla.org/api/v5/addons/addon/<slug>/` answers 401 until it is public, then gives the version and `compatibility` (checked 2026-12-17).
- An update: `/developers/addon/<slug>/versions/submit/`, the zip, release notes, reviewer notes, Submit Version, then the sources zip again. The notes field starts empty: point to the older version's notes for the test account and build steps.

## 6d. Edge Add-ons (Partner Center) submission

Done 2026-12-14 with a new Individual developer account (free):
- Registration asks for a postal address that must pass a check: for Vietnam the postal code takes 6 digits (e.g. `700000`; 5 is refused), and when the address still cannot be validated, "Continue" keeps it as entered. The account was "Authorized" (Account settings → Legal info → Verification Summary page) the same day, with no document asked.
- Upload the same zip as Chrome. The CRX id and Store ID show on Extension overview right after the upload, before review: add `https://<crx id>.chromiumapp.org/` to the auth Redirect URLs then (the Chrome Web Store id is a different one).
- Steps: Packages → Availability → Properties (category, website, support URL) → Privacy (single purpose, a reason per permission and host, remote code, data types, privacy URL; the owner ticks the certifications) → Store listings → Publish (certification notes: the review account, typed by the owner).
- Store listings lists one row per `_locales` folder; each needs its own description and logo (300 × 300, min 128), or remove the row. Screenshots 1280 × 800 or 640 × 400, small promo tile 440 × 280, search terms up to 7. Fields sit in shadow DOM.
- Publish stays disabled while the account is unverified, and also while the Store listings step shows a grey "Step Incomplete" icon even when every row says Complete: after removing rows, open the remaining listing and save it again.
- Review took less than a day, for the first version and for an update it was live within 3 days (2026-12-14 to 17). An update: Update on Extension overview, Replace the zip, Continue, Publish; the certification notes start empty and are required again. The live version: `https://microsoftedge.microsoft.com/addons/getproductdetailsbycrxid/<crx id>`.
- The installed store copy is in `<Edge profile>/Extensions/<crx id>/<version>_0`: diff it with the build to rule the store out. Edge re-encodes images and locale files, adds `key` and `update_url`, and leaves the code as is.

## 6e. Filling another site's upload form (attach a file, paste text)

Checked 2026-12-16, Chrome 159 with a real signed-in session and Chrome for Testing 1259:
- **Where to fetch the file**: from the service worker (extension origin plus `host_permissions`). A large site's CSP can block every `fetch` from the page's main world (seen on a big video site: even `https://example.com` failed at once, no request left the browser). A content script fetch was not blocked by a strict page CSP (`connect-src 'self'`) on a test page. Requests from a public site's content script to `127.0.0.1` (Chrome's Local Network Access) were not checked yet.
- **Moving a big file to the page**: runtime messaging is JSON only, so send base64 chunks over a `runtime.connect` port, 4 MB each, the page acking every chunk before the worker reads more (otherwise every chunk queues in memory). 189 MB arrived byte-exact in about 2.2 s on a local server. Check the byte count against `Content-Length` at the end, and reject on any port disconnect before the end, or the promise hangs.
- **Attach**: `const dt = new DataTransfer(); dt.items.add(file); input.files = dt.files;` then dispatch `input` and `change` with `bubbles: true`. A React upload page accepted it as a picked file and started its upload. Pick the input by its `accept` list (`/video|\.(mp4|mov|webm)/i`): one site's accept was `.mp4,.mov,...` with no word "video", and a fallback to the first file input can hit the cover-image input.
- **Text in a Draft.js editor**: focus it, `document.execCommand('selectAll')`, wait about 300 ms, then dispatch `new ClipboardEvent('paste', { clipboardData: dt, bubbles: true, cancelable: true })` with `dt.setData('text/plain', text)`. A selection made with a `Range` was ignored (the pasted text went next to the old text). A blank line comes back as two empty blocks in `innerText`. Look the editor up again right before writing: pages re-mount it after the upload starts.
- **One fill per job**: when a tab is tied to a job, end that tie once the form is filled or has failed. Kept until "done", it fills the old files and text into the next upload opened in the same tab. Keep the job id apart for the final report.
- Before moving a tab to an address that came from the local app, check its origin against a fixed list.
- Never click the site's submit button from the script; leave the final click to the person.
- **A plain input on a React page**: from a content script call the native setter (`Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value').set.call(el, text)`), then dispatch a bubbling `input`. The setter ignores the site's length limit, so check the length yourself and tell the person instead of cutting the text.
- **A Tiptap/ProseMirror editor** takes the same focus, `selectAll`, wait, paste event. It turns `- one` lines into a real list, so when checking that the text arrived compare letters only.

## 6f. Finding the accounts a browser is signed in to

Checked 2026-12-16 on the real sites in a signed-in Chrome (the reading code run in the page; the whole path through an extension only against fake pages). Ask for it with a button, send only names and public links, never cookies:
- Open `https://<site>/robots.txt` in the tab: a same-origin page with no app code. A content script there fetches the site's own pages with the person's session, so the extension needs no `cookies` permission.
- TikTok: `/`, script `__UNIVERSAL_DATA_FOR_REHYDRATION__`, `__DEFAULT_SCOPE__['webapp.app-context'].user.uniqueId`.
- YouTube: `/getAccountSwitcherEndpoint`, JSON after a `)]}'` prefix, every `accountItem` with `hasChannel`. Some have no `channelHandle`: `UC` + the item's `clientCacheKey` is the channel id.
- Facebook pages the person manages: `/pages/?category=your_pages`, the JSON scripts' `profile_switcher_eligible_profiles.nodes[].profile`.
- Instagram: `/accounts/edit/` names only the owner. The home page also lists other people's names. Threads: `"viewer":{...,"username"}` on `/`. X: `"screen_name"` on `/home`.
- Bluesky (bsky.app) keeps the session in `localStorage['BSKY_STORAGE']`, readable from the robots.txt page: `session.currentAccount.did`, then the handle from the `session.accounts[]` entry with that did (`currentAccount.handle` is optional). Skip `handle.invalid`. The same object holds the session keys: send only the handle. Read in the web app's code (`src/state/persisted`) 2026-12-18 and run against a fake page, not yet in a signed-in browser.
- Give each site a time limit, and treat "could not read" apart from "no account", so one failure does not wipe what was found before.

## 7. Automated tests

- Chrome for Testing (Playwright's cache, `chromium-<rev>/chrome-mac-arm64/Google Chrome for Testing.app`) takes `--load-extension` with `--headless=new` (checked build 1259). It can be driven without the Playwright package: `--remote-debugging-port`, then `GET /json/list` for the `service_worker` and `page` targets and `Runtime.evaluate` (`awaitPromise`, `returnByValue`) over Node 22's global `WebSocket`. The port opens a moment after launch: retry the first request.
- In the service worker, `tabs.query()` returns tabs without `url` unless the extension has `tabs` or a host permission for that page: do not filter by `url` in a test.

- Branded Chrome no longer takes `--load-extension`; branded Edge 159 still does (Playwright `channel: 'msedge'`, headed, checked 2026-12-14). Playwright's Chromium does: `chromium.launchPersistentContext(dir, { channel: 'chromium', headless: true, args: ['--disable-extensions-except=<out>', '--load-extension=<out>'] })`, then the id from the service worker URL, then `page.goto('chrome-extension://<id>/popup.html')`.
- `context.grantPermissions(['clipboard-read'], { origin: 'chrome-extension://…' })` fails ("opaque origins"); the extension's own permissions are enough.
- Keep the server behind an interface and test the service with a fake; check the crypto against the app's shared vectors, including PIN to key cases.
- Real account steps read the credentials from env vars, never from the repo.
- A reused persistent profile keeps running the **old service worker** after a rebuild: delete `<profile>/Default/Service Worker` and `<profile>/Default/Code Cache` before each run (`chrome.runtime.reload()` from the test timed out).
- Reuse one test profile and sign out at the end of each run: every new profile that signs in becomes a device on the test account.
- **The real Firefox popup panel** (sizing differs from a tab): Selenium with geckodriver, `ServiceBuilder(...).addArguments('--allow-system-access')` (Firefox 138+ refuses chrome context without it; as a Firefox argument it is refused), `driver.installAddon(zip, true)`, then in chrome context `ExtensionParent.apiManager.global.browserActionFor(WebExtensionPolicy.getByID(id).extension).openPopup(window, true)` and read `.webextension-popup-browser`'s size. `CustomizableUI` is `window.CustomizableUI` there (its module import failed). `driver.get('moz-extension://…')` is refused. Capture with `screencapture -R` over the panel's `mozInnerScreenX/Y` rect, not the whole screen (checked Firefox 162).
- Store screenshots without an account: serve the built popup over HTTP with a stub `chrome` (`runtime.sendMessage`, `runtime.connect` with `onMessage` and `onDisconnect`, `i18n.getMessage` that reads a locale's `messages.json`) and sample data. Stub every API the popup calls, or its catch shows an error screen instead of the list.
