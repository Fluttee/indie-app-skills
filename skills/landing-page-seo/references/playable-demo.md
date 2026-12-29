# A playable round on the landing page

Checked 2026-12-26 in headless Chrome (Dart 3 app engine, static site, strict CSP). A real phone: not verified.

## The app's own logic, not a copy

- Rules in plain Dart (no Flutter import) compile for the page with `dart compile js -O4`: a small `main` puts a few functions on `globalThis` through `dart:js_interop`. One engine with a color table came to 96 KB before compression. It passes `script-src 'self'` with no `eval`
- Keep the entry file, the build script and its README in the repo, and rebuild after an engine change
- The output is a public copy of the code: put the license text of any ported or bundled MIT code at its top

## Behavior

- Pick two or three easy goals, reachable in a few taps, and loop them
- Leave the first move to the visitor (owner decision, 2026-12-26, after trying a round that played itself). A short hint in the round says what to tap
- `prefers-reduced-motion`: draw results at once
- Use `aria-disabled` plus a guard in the handler for buttons that turn off as they are pressed. `disabled` drops the keyboard focus to the body
- WebGL drawing needs a 2D fallback, and redraws after `webglcontextrestored`. Stop the loop when idle or off screen
- A canvas that gave out a WebGL context never gives a 2D one: `getContext('2d')` returns `null`. When WebGL starts but the shader fails, swap in a fresh canvas (`canvas.cloneNode()`, `replaceWith`), then draw in 2D, and look the canvas up again after it. To test, serve a copy of the page where `getShaderParameter` returns false (checked 2026-12-29, desktop Chrome)
- iOS Safari selects the text over or near the canvas when a finger drags slowly. Put `-webkit-user-select: none; user-select: none` on the round's container (checked 2026-12-29, Safari on an iOS 27 simulator; a real iPhone not verified)
- Cap every "run until done" loop by steps

## Layout traps

- `width: min(316px, 100%)` on a phone frame inside a `1fr auto` grid: the `auto` column took the size of the image inside (660 px) and pushed the frame off its place. Use the fixed width there and `min()` only where the column is `minmax(0, 1fr)`
- Placing decorations around text by its boxes: subtract the running entrance animation's `translateY` (read from `getComputedStyle(el).transform`), or the boxes are measured too low

## Checking

- Scroll the page in steps before a full-page capture, then test at 1440, 900, 390 and 320 px. A look at 1440 and 390 only missed the squeezed column at 900
- Measure frames with nothing else heavy running: next to an Xcode build it showed 10 fps and wrong results, alone 62 fps
