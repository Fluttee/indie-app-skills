---
name: web-pages-on-phones
description: Make a server-rendered web page (no or little client JS) usable on a phone. Covers info hidden in `title` tooltips that touch screens cannot open, a no-JS date picker with a GET form, and the iOS Safari zoom on small form fields. Use when the user says "tooltip does not show on mobile", "hover info on phone", "date picker without JS", "iOS zooms when I tap an input", or reviews a dashboard for phone use.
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

## iOS Safari zoom

- iOS Safari zooms the page when a focused `input`, `select` or `textarea` has a font size under 16px. Set `font-size: 16px` on form fields, even in a small-text header. (**not verified** on a device in this check; long-standing documented behavior.)
