---
name: web-app-install-banner
description: Add a top "install the app" banner to an app's website on phones, covering what Apple's Smart App Banner misses (all Android browsers, Chrome/in-app browsers on iOS) without showing two banners in Safari or shifting the layout, plus a small delayed bottom card shown after scrolling or a few seconds, kept within Google's rules on intrusive popups. Use when the user asks for an "app banner", "smart banner", "banner tải app / cài đặt", a "popup tải app" shown after a delay or on scroll on the mobile web, or asks why the iOS banner does not show in Chrome, Zalo, Facebook or other in-app browsers.
---

# Web app install banner

Checked 2026-11 on a static landing site (plain HTML + Eleventy) with emulated user agents in headless Chrome (puppeteer-core with device emulation). Real-device behavior is marked where not verified.

## What the platforms give for free

| Where | Built-in banner |
|---|---|
| Safari on iPhone/iPad | Smart App Banner from `<meta name="apple-itunes-app" content="app-id=<APP_ID>">`. Shows "Open" when installed. Safari only |
| Chrome, Firefox, Edge, Cốc Cốc... on iOS | None |
| In-app browsers on iOS (Zalo, Facebook, Messenger, Instagram, Google app) | None |
| Any Android browser | None that is reliable. Manifest `related_applications` + `prefer_related_applications` only works in Chrome, and Chrome decides when (engagement heuristics), so it is not a fixed bar |

So: keep the Apple meta, and add a custom banner everywhere except Safari on iOS.

## Options

- **Custom (recommended for a small site)**: about 40 lines JS + one CSS block in the script every page already loads. Uses the site's own tokens and dark mode.
- **`smartbanner.js` (npm, MIT, maintained)**: handles platform detection, close and hide TTL. Configured with about 8 `<meta name="smartbanner:*">` tags per page, which means copying them into every static page. Default look is old iOS style and needs CSS overrides. Supports enabled platforms and user-agent include/exclude regex (not verified in detail).

## Detection rule

```js
const ua = navigator.userAgent;
const isIos = /iPhone|iPad|iPod/.test(ua) || (/Macintosh/.test(ua) && navigator.maxTouchPoints > 1); // iPadOS sends a Mac UA
const platform = /Android/.test(ua) ? 'android' : isIos ? 'ios' : '';
const NOT_SAFARI = /CriOS|FxiOS|EdgiOS|OPiOS|OPT\/|YaBrowser|coc_coc_browser|GSA\/|DuckDuckGo|Zalo|FBAN|FBAV|FB_IAB|Instagram|Line\/|TikTok|musical_ly|Bytedance/;
const isIosSafari = platform === 'ios' && /Safari\//.test(ua) && !NOT_SAFARI.test(ua);
// show when platform && !isIosSafari
```

- Most iOS in-app browsers are plain WKWebViews without `Safari/` in the UA, so they fall into "show" even when their token is not in the list.
- The list only has to catch browsers that append `Safari/` AND are not Safari. A missing token means no banner in that browser, never two banners in Safari.
- Known gap: "request desktop site" on iPad/iPhone (Mac Safari UA), Brave iOS and SFSafariViewController look exactly like Safari, so they get no banner at all.
- Skip the page that already redirects phones to the store or shows its own store buttons (for example `/app`).

## Store redirect page (a shared `/app` link)

A share link page that sends phones to their store with `location.replace(<store url>)` must not do it inside iOS in-app browsers:

- Reported 2026-11-29 by a user (iPhone, Messenger, app not installed): a `location.replace('https://apps.apple.com/...')` run in `<head>` with no tap left a blank white page. The App Store did not open and the page never rendered its buttons.
- Fix: skip the auto redirect when `isIos && /FBAN|FBAV|FB_IAB|Messenger|Instagram|Zalo|Line\/|TikTok|musical_ly|Bytedance/.test(ua)`, so the page shows its store buttons and the user taps one. Safari, Chrome iOS and Android keep the redirect.
- Universal Links and App Links do not fire in these in-app browsers either, so an installed app also lands on this page. A link to the same domain never triggers a Universal Link, so a "open the app" button there needs the app's custom scheme. **(Not verified: whether Messenger iOS allows a custom scheme, and whether a tap on the App Store button then opens the store.)**
- If the redirect runs from a deferred script after `<body>`, a blocked jump still leaves the page visible. A redirect in `<head>` does not.

### A fuller version (built 2026-12-15 on a strict-CSP static site)

Checked against 16 real user agents in a Node harness and in desktop Chrome with the root attributes forced by hand. The device behavior of the Android links below is **not verified yet**.

- **Detect in one synchronous `<head>` file** (`script-src 'self'` allows no inline script). Set `data-os` and `data-in-app="<App name>"` (empty for an unnamed web view) on `<html>`, and jump only when no in-app browser was found. The deferred page script and the CSS read those attributes, so nothing is detected twice.
- **Patterns**: `inapp-spy` 5.0.10 (MIT, npm, maintained) has the per-app regexes (Facebook, Messenger, Instagram, TikTok, Threads `Barcelona`, LINE, WeChat, Snapchat, LinkedIn, X, WhatsApp, Reddit). Add Zalo. Test Messenger before Facebook, since its agent names both (`FB_IAB/Orca-Android`, `FBAN/MessengerForiOS`). Its generic web view rule also catches apps not named: `/\bWebView\b|(iPhone|iPod|iPad)(?!.*Safari\/)|Android.*\bwv\)/i`. Safari, Chrome iOS (`CriOS`) and the Google app (`GSA`) all include `Safari/`, so they still jump. Copying the regexes beats bundling the library on a site with no build step for its public scripts.
- **Skip the jump on Android in-app browsers too.** Show the buttons, and turn the Play button into `intent://details?id=<pkg>&referrer=<...>#Intent;scheme=market;package=com.android.vending;S.browser_fallback_url=<encoded https Play url>;end`, a tap away. **(Not verified: that Facebook, Messenger and Zalo on Android open the Play app from it.)**
- **A way out to the browser**, in a small box under the buttons, not a blocking modal: the app's name ("Opened in Messenger"), one line ("Store not opening? Open this page in your browser from the app's menu."), a read-only field with the URL, Copy Link, and on Android "Open in Chrome" as `intent://<host><path><query>#Intent;scheme=https;package=com.android.chrome;S.browser_fallback_url=<encoded page url>;end`.
- **Copy fallback**: when `navigator.clipboard.writeText` fails, `select()` on a read-only input selects nothing on iOS. Call `focus()`, then `setSelectionRange(0, value.length)`. Give the field 16px text, or iOS zooms the page on focus.
- **A QR for computer visitors** (`/app?utm_source=web_qr`) beside the buttons, hidden by CSS when `data-os` is a phone: a phone in an in-app browser would only scan its own screen. Show a QR SVG at a multiple of its module count (37 modules with a 2-module quiet zone, so 148px), and keep a white backing in dark themes.
- **Link preview tags** (`og:*`, `twitter:card`) on the share page itself: chat apps preview the shared link, not the landing page. `noindex` can stay.
- **Old web views**: in-app browsers can run an old system WebView. In a plain (non-module) script loaded on every page, a trailing comma in call arguments (ES2017, Chrome 58) fails the whole file, and `Element.prepend` needs Chrome 54: use `insertBefore(el, parent.firstChild)`.
- **Known gaps**: Android with "Desktop site" on sends a Linux agent, so it reads as a computer and does not jump. An iPad web view in desktop mode sends a Mac agent with no in-app token, so it still jumps. An iOS home screen web app has no `Safari/` token, so it counts as in-app and stays.

## No layout shift

A banner injected by a deferred script pushes the page down after first paint (CLS).

1. Decide in a small script loaded synchronously in `<head>` and set `document.documentElement.dataset.appBanner = platform`. Also check the dismiss timestamp there.
2. CSS reserves the space from first paint: `:root[data-app-banner] body { padding-top: <H>px; }`.
3. The deferred script builds the banner as `top: 0; left: 0; right: 0; height: <H>px; overflow: hidden` and inserts it after the skip link. Use `position: absolute` to let it scroll away with the page (like Apple's banner), or `position: fixed` to keep it pinned. When pinned, also shift everything that sticks to the top: `:root[data-app-banner] .site-header { top: <H>px }` (only where the header is sticky, since `top` moves a `position: relative` header too) and add `<H>px` to `scroll-padding-top` so anchor jumps land below the banner.
4. On close, remove the banner and the attribute together (a user-initiated shift does not count as CLS), and move focus to the header brand link.

Fixed height plus `overflow: hidden` keeps large system font scaling from spilling over the header. Clamp the subtitle (2 lines at 13px fits 64px at default scale).

## Details

- Dismiss: store a "hidden until" timestamp (7 days worked fine) in `localStorage`, read and write in try/catch. If storage is blocked, the banner shows on every page.
- Android CTA: Play link with `&referrer=utm_source%3D<web_banner>` so Play Console separates installs from the banner. The App Store link carries no source unless App Store Connect campaign params (`pt`, `ct`) are used.
- Accessibility: `role="region"` + `aria-label`, close button with `aria-label`, CTA at least 44px tall.
- z-index above the sticky header, below toasts and the skip link.
- Color (the owner's choice, 2026-12-31): fill the bar with the app's own color. In the page's own background color it reads as a second header, with the same icon and name twice. When the app icon has the same color as the bar, give it a thin white border. No install numbers compare the two yet.
- Where: only pages where new visitors arrive (home, pricing, blog, guides). Leave out legal, support and delete-account pages, which people open from inside the app, and any page marked as opened from the app.
- Links before the store script runs: on a site whose store links come from a deferred script, the `<head>` script only marks `<html>`, and builds the bar on `DOMContentLoaded`, after deferred scripts. The bar's own source (`web_banner`) must not replace the UTM values of the link that brought the visitor.
- Test with device emulation (`page.setUserAgent` + `setViewport({ isMobile: true })`). Plain `chrome --headless --window-size` ignores the viewport meta and renders a wide page.

## Delayed bottom card (a second, in-context prompt)

Built 2026-12 on the same kind of static site, tested in desktop Chrome with same-origin iframes at 360px and 412px (forcing the platform flag by hand). Install results not measured yet.

- **Google rule, read 2026-12-05** (Search Central page "Interstitials and dialogs"): a dialog is intrusive when it obstructs the content, usually for promotion. The page says nothing about timing, so a full-screen popup shown after a delay or on scroll falls under it like an instant one. Banners that use a small fraction of the screen, including app install banners linking to the store, are listed as fine. So "popup after 30 s" means a small card, never a modal or dimmed overlay.
- **Trigger**: 40% scroll depth or 30 s on the page, whichever comes first. If the tab is hidden when the timer fires, wait for `visibilitychange`. Remove the scroll listener and clear the timer only once the card is really shown.
- **One prompt at a time**: skip the card while the pinned top banner above is showing (`data-app-banner` set). That leaves mostly iOS Safari, whose Smart App Banner is not pinned. Two prompts at once cover too much of a phone screen.
- **Do not repeat the page's own ask**: when a download block is on screen, wait and let the next scroll try again, rather than giving up for the page.
- **Frequency**: once per browser session (`sessionStorage`), hide 7 days after close and longer (30) after a store tap (`localStorage`, both in try/catch).
- **Layout**: `position: fixed` at the bottom with side margins, max width about 480px, slide in with `transform`/`opacity` only (no CLS), `transition: none` under `prefers-reduced-motion`, and a timeout fallback for removal since `transitionend` never fires without a transition. While shown, add bottom padding to `body` through a root attribute so the footer links stay reachable. Under 400px wide, hide the icon or the text column gets too narrow (a 145px tall card at 360px went down to 75px).
- **Accessibility**: `inert` until it has slid in, close button 44x44, `role="region"` with a label.
- **Attribution**: its own Play `referrer` source and its own App Store `ct` (see `traffic-source-tracking`), so its installs count apart without a before and after baseline. App Store Connect hides a campaign until at least 5 Apple accounts have installed from it (text in the campaign link dialog, 2026-12). Send the click analytics event with `transport_type: 'beacon'`, because the store link leaves the page at once.
- **Testing gotcha**: sites with `scroll-behavior: smooth` animate `window.scrollTo(...)`, so a scripted jump to the bottom passes the 40% point on the way and shows the card before reaching the download block. Use `scrollTo({ top, behavior: 'instant' })` to test the "block in view" skip. A deferred script with top-level `const` cannot be re-run by appending it again (redeclaration error): eval only the card's block in tests.

## Not verified yet

- Inside the Zalo Android WebView, whether an `https://play.google.com/...` link opens the Play Store app or loads the Play web page inside the WebView. The fuller version above already uses an `intent://` link there; whether Zalo, Facebook and Messenger open it is not checked on a device yet.
- Inside iOS in-app browsers, whether a tapped `https://apps.apple.com/...` link always hands off to the App Store app. A script redirect with no tap does not in Messenger (see above).
