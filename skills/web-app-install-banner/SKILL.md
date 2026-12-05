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

- Inside the Zalo Android WebView, whether an `https://play.google.com/...` link opens the Play Store app or loads the Play web page inside the WebView. If it is the latter, try an `intent://` or `market://` link for in-app browsers.
- Inside iOS in-app browsers, whether a tapped `https://apps.apple.com/...` link always hands off to the App Store app. A script redirect with no tap does not in Messenger (see above).
