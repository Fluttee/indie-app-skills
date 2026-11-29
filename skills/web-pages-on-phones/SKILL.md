---
name: web-pages-on-phones
description: Make a server-rendered web page (no or little client JS) usable on a phone. Covers info hidden in `title` tooltips that touch screens cannot open, a no-JS date picker with a GET form, the iOS Safari zoom on small form fields, and checking a page for horizontal overflow at 320 to 390px with headless Chrome. Use when the user says "tooltip does not show on mobile", "hover info on phone", "date picker without JS", "iOS zooms when I tap an input", "page scrolls sideways on phone", or reviews a dashboard or landing page for phone use.
---

# Web pages on phones

Checked 2026-11-24 in desktop Chrome and server-side tests (Hono JSX). Items marked **not verified** were not tried on a real phone.

## Tooltips

- A `title` attribute (and an SVG `<title>`) shows on hover only. Phones have no hover: whatever lives only there is lost.
- Move what matters into text. For a dense header line, make it a `<details>` whose `<summary>` is the line itself: a tap opens the extra lines, no script, works with a strict CSP (`script-src` absent).
- Keep `title` for nice-to-have explanations that a footnote already repeats. Check each hover-only hint against the footnotes: anything not repeated is invisible on a phone.
- Open the `<details>` by default when the page is in a non-default state (for example a picked date), so the way back is in sight.

## Date picker without JS

- `<form method="get" action="<this page path>">` with `<label>Through <input type="date" name="end" value="<current>" max="<today>" required></label>` and a submit button. `form-action 'self'` in the CSP allows it.
- Validate the query on the server and fall back to the default on a bad or empty value: browsers without a native date input send free text.
- Give a "Latest" link (the path without the query) only when a date is picked.
- Only add it to pages that actually read the parameter.
- `max` from the server's UTC date blocks a viewer ahead of UTC from picking their local today until UTC catches up. Fine when the data's newest day is UTC-based anyway.

## Check phone widths with headless Chrome

Checked 2026-11-29, Chrome stable on macOS, Node 22 (built-in `WebSocket`).

- `--headless=new --window-size=390,...` does not give a 390px layout viewport: the page lays out wider and the screenshot is cropped, so it looks like overflow that is not there (or hides real overflow). Use device emulation instead: `scripts/phone-shot.mjs` sets `Emulation.setDeviceMetricsOverride` (`mobile: true`) and the color scheme through the DevTools Protocol.
- The script prints `scrollWidth` vs `clientWidth` and the elements whose right edge passes the viewport. Run it at 320, 360, 375 and 390, light and dark. `sw > cw` is real horizontal scroll.
- In a full-page capture, `loading="lazy"` images far below the first screen stay blank (they never entered the viewport). Not a bug on the page: an image that also appears above the fold shows, because it is cached.
- Usual 320px culprits: `white-space: nowrap` on a full-width button (allow wrapping or drop the font size under about 380px), a header with brand + toggle + button (hide the header button when the hero button sits right below it), grid or flex children without `min-width: 0`, and two `nowrap` spans in a big heading.
- A headless check does not replace a real phone: when one is connected, `adb reverse tcp:<port> tcp:<port>` and open `http://127.0.0.1:<port>/` in its browser. A locked phone gives black screencaps: ask the owner to unlock.

## iOS Safari zoom

- iOS Safari zooms the page when a focused `input`, `select` or `textarea` has a font size under 16px. Set `font-size: 16px` on form fields, even in a small-text header. (**not verified** on a device in this check; long-standing documented behavior.)
