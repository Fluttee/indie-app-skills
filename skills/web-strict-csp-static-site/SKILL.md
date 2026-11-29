---
name: web-strict-csp-static-site
description: Ship a static site (GitHub Pages, any host without custom headers) with a strict Content-Security-Policy in a meta tag, and a light/dark theme button that applies before first paint without inline scripts. Covers where the CSP meta must sit, directives a meta CSP ignores, injecting it at build time with Vite, an external pre-paint theme script, duplicated dark-mode CSS blocks, and a two-state toggle that follows the OS until the user picks. Use when asked "add CSP to my static site", "dark mode flashes on load", "theme toggle blocked by CSP", "inline script refused by Content-Security-Policy", or "frame-ancestors not working".
---

# Strict CSP and theme switching on a static site

A host without custom headers (GitHub Pages) can only carry a CSP in `<meta http-equiv="Content-Security-Policy">`. With `script-src 'self'` no inline script runs, which breaks the usual inline "set theme before paint" snippet.

Verified 2026-11-29 on a Vite 6 multi-page React site served by `vite preview` and GitHub Pages, in Chrome: no CSP console errors, theme applied before paint. Items marked "from the spec" were not tested.

## Checklist

1. **Put the CSP meta right after `<meta charset>`, before any script, style or link.** A meta CSP only governs content parsed after it (from the spec). Inject it at build time so dev keeps HMR:
   ```ts
   // vite.config.ts plugin, apply: "build"
   transformIndexHtml(html) {
     const charset = '<meta charset="UTF-8" />';
     if (!html.includes(charset)) throw new Error("no charset meta to anchor the CSP to");
     return html.replace(charset, `${charset}\n<meta http-equiv="Content-Security-Policy" content="${CSP}">`);
   }
   ```
   Throwing when the anchor is missing stops a silent build without a CSP. Run it for every HTML entry of a multi-page build.
2. **A meta CSP ignores `frame-ancestors`, `report-uri` and `sandbox`** (from the spec). Clickjacking protection needs a header (`frame-ancestors` or `X-Frame-Options: DENY`) from a host that can set one (Cloudflare Pages `_headers`, Netlify, Vercel, a proxy). Keep the directive in the meta only as documentation, or drop it.
3. **Pre-paint theme script as an external file** in `public/` (served under `'self'`), loaded with a plain blocking `<script src="theme-init.js">` in `<head>`, no `defer` or `type="module"`:
   ```js
   try {
     var t = localStorage.getItem("theme");
     if (t === "light" || t === "dark") document.documentElement.dataset.theme = t;
   } catch (e) {}
   ```
   `try` covers storage blocked in private windows. No saved value means "follow the OS", handled by CSS alone.
4. **Dark CSS in two identical blocks**, one for "OS is dark and the user did not pick light", one for "the user picked dark":
   ```css
   @media (prefers-color-scheme: dark) { :root:not([data-theme="light"]) { /* dark vars */ } }
   :root[data-theme="dark"] { /* same dark vars */ }
   ```
   CSS cannot share one block between a media query and a selector, so add a comment that both must change together. Set `color-scheme: light` / `dark` in each so form controls and scrollbars follow.
5. **Two-state toggle (light / dark), no "auto" state**, like most sites. Show the current state from `dataset.theme`, else from `matchMedia("(prefers-color-scheme: dark)")`. A click writes the opposite to `dataset.theme` and `localStorage`. Listen to the media query `change` only while no choice is saved. Call `addEventListener?.("change", ...)` with optional chaining: Safari 13 and older only have `addListener`.
6. **Icon glyphs**: `☀︎` (sun) and `☾︎` (moon). The `U+FE0E` selector keeps them as monochrome text instead of color emoji on iOS and macOS. Give the button an `aria-label` that names the next theme ("Switch to dark theme").
7. **Check contrast for both themes.** A bright brand green (#3ecf8e type) fails WCAG AA as link text on white; use a darker green for links and focus rings on light, and dark text on green buttons.

## Tests to keep

- Built HTML: the CSP meta is the element right after the charset meta in every entry.
- Preview build in a browser: no "Refused to execute" console errors; a saved theme shows on reload with no flash.
