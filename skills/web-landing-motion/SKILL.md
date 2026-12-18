---
name: web-landing-motion
description: Add subtle motion to a static landing page with plain CSS and a small script, no animation library, safe under a strict CSP. Covers scroll reveal with `animation-timeline: view()` plus an IntersectionObserver fallback for browsers without it, hover lift that does not fight a scroll animation, ciphertext-style text churn, drawn UI mocks that demo themselves, `<details>` that slide open, scroll-drawn connector lines, reduced motion, no-JS and print, and how to test the fallback in Chrome. Use when the user says "the landing page has no animation", "add scroll animation", "reveal on scroll", "animation does not run in Firefox/Safari", or "hover effect breaks the scroll animation".
---

# Motion on a static landing page

Checked 2026-11-30 in desktop Chrome (supports scroll timelines) on a static page with `script-src 'self'; style-src 'self'`. The fallback path was tested in the same Chrome with a shim (below). **Not verified** directly in Firefox or Safari.

## Why a page "has no animation"

Check these before adding more motion:

1. All motion sits under `@media (prefers-reduced-motion: no-preference)`. A device with Reduce Motion on shows a still page (and an autoplay video stays paused if the script checks it too). That is correct; check the setting on the test device.
2. Scroll reveal built only on `animation-timeline: view()` does nothing where it is unsupported (Firefox without a flag, Safari before 26). The page is still, not broken.
3. A load-in of 16px over 0.7s is over before anyone looks. Fine for a quiet style, but it reads as "no animation".

## Scroll reveal with a fallback

CSS path (supported browsers):

```css
@supports (animation-timeline: view()) {
  @media (prefers-reduced-motion: no-preference) {
    .section > *, .grid > li {
      animation: rise linear both;
      animation-timeline: view();
      animation-range: entry 0% entry 70%;
    }
  }
}
@keyframes rise { from { opacity: 0; transform: translateY(16px); } }
```

Fallback, only where the CSS path cannot run:

```js
const motion = matchMedia('(prefers-reduced-motion: no-preference)');
if (motion.matches && 'IntersectionObserver' in window && !CSS.supports('animation-timeline', 'view()')) {
  document.documentElement.classList.add('reveal');
  for (const part of document.querySelectorAll('.section > *, .grid > li')) {
    const io = new IntersectionObserver((entries) => {
      if (!entries.at(-1).isIntersecting) return;
      part.classList.add('shown');
      io.disconnect();
    }, { rootMargin: '0px 0px -8% 0px' });
    io.observe(part);
  }
}
```

```css
@media screen and (prefers-reduced-motion: no-preference) {
  .reveal .section > *, .reveal .grid > li {
    transition: opacity 0.7s ease, transform 0.7s ease;
  }
  .reveal .section > *:not(.shown), .reveal .grid > li:not(.shown) {
    opacity: 0;
    transform: translateY(16px);
  }
}
```

Rules that matter:

- The script adds the `.reveal` class, so with no JS nothing is hidden.
- Do not use `entries.at(-1)` in the observer: Safari 15.0 to 15.3 has IntersectionObserver but not `Array.prototype.at`, every callback throws and the page stays at `opacity: 0`. Use `entries[entries.length - 1]` (from browser support tables, not tested on that Safari).
- Before adding `.reveal`, mark parts already on screen as `.shown` (`getBoundingClientRect` against `innerHeight`). A deferred script runs after the first paint, so otherwise a reload mid-page fades visible parts out and back in.
- Hide with `:not(.shown)` instead of a separate `.reveal .shown { opacity: 1 }` rule. A short `.reveal .shown` loses on specificity to a long hiding selector and the part stays invisible.
- Put the `transition` on the base selector, not only on the hidden state: a transition uses the after-change style.
- `screen and` keeps print from hiding parts never scrolled to.
- Use `CSS.supports('animation-timeline', 'view()')`, the two-argument form.

## Hover lift that keeps the scroll animation

An element with `animation: rise ... both` on `transform` ignores a hover `transform` (animations win over normal styles). Lift with the separate `translate` property instead:

```css
@media (prefers-reduced-motion: no-preference) and (hover: hover) {
  .grid > li { transition: translate 0.25s ease, box-shadow 0.25s ease; }
  .grid > li:hover { translate: 0 -3px; box-shadow: 0 14px 32px var(--shadow); }
}
```

If the fallback sets its own `transition` on the same element, list `translate` and `box-shadow` there too, or the hover transition is lost.

## Ciphertext churn (security pages)

A decorative base64 line that swaps a few characters every ~150ms while on screen reads as "encrypted". Keep it cheap and honest:

- Mark the element `aria-hidden="true"` if it is pure texture; for real content, scramble once and settle back on the original text.
- Run the interval only while an IntersectionObserver says it is on screen; clear it on leave.
- Keep padding and ellipsis characters (`=`, `…`); swap only base64 characters, so a monospace line keeps its width.
- Skip everything when reduced motion is on, and check `motion.matches` inside the tick.

## Drawings that demo themselves

A drawn mock of the UI (a picker, a filter bar) explains more when it moves on its own than any scroll effect:

- One helper runs a step on an interval only while the element is on screen and `!document.hidden`; clear the interval when it leaves.
- Picker: move the selected class down the rows every ~1.4s, like the arrow keys. Filter bar: step the active chip through the kinds the rows really show (tag rows with `data-kind`), dim the rest (`opacity: 0.35`, not `display: none`, so the drawing keeps its size).
- A chip bar with `overflow: hidden` can still be scrolled by script (`el.scrollTo({ left, behavior: 'smooth' })`). Count a faded edge (`mask-image`) as hidden when deciding to scroll.
- An overlay (a notification over a screenshot) that should "arrive": the script sets `data-wait` to hide it, then removes it when the tile is in view. Use `rootMargin: '0px 0px -25% 0px'` with threshold 0, not a high threshold: a tall element on a short screen never reaches 0.6 and stays hidden for good. Scope the hiding CSS to `screen and (prefers-reduced-motion: no-preference)`.
- Keep the drawing `role="img"` with an `aria-label`; the motion changes nothing for screen readers.
- To show or hide an `<svg>` icon in the drawing, do not rely on `hidden`: the browser's `[hidden]` rule covers HTML elements only, and an SVG element has no `hidden` property, so `svg.hidden = true` does nothing. Use `toggleAttribute('hidden', on)` with a CSS rule `svg[hidden] { display: none; }`, or toggle a class. Checked in Chrome on 2026-12-18.

## Small extras

- `<details>` that slide open, CSS only: inside `@supports selector(::details-content)` set `interpolate-size: allow-keywords` on the details, and on `::details-content` `block-size: 0; overflow: hidden; transition: block-size 0.3s, content-visibility 0.3s allow-discrete;` with `block-size: auto` when `[open]`. Checked in Chrome. Browsers without it open at once as before.
- A headline that acts itself out ("copy here, paste there"): split it into two spans in a grid `h1` (`justify-items: start`, the second `justify-self: end`), so it reads the same with no motion. CSS only: the first span rises, a `::after` "selection" sweeps over it (`scaleX` 0 to 1, hold, fade), the second pops in later with a caret `::after` that blinks twice (`steps(1, end)` keyframes). Put the selection *above* the text with a translucent color: under a gradient `background-clip: text`, a `z-index: -1` layer paints over the glyph fill once the span has its own stacking context (any running transform animation). Move a gradient title fill onto each span, and the forced-colors reset with it. Checked in Chrome, light and dark, at 375px.
- A row of cards that slides by itself (reviews, logos) and can still be swiped. Used on two sites, checked in Chrome 2026-12-15 at 390, 1400 and 2560 px:
  - **Never a CSS `translateX` animation.** It needs `overflow: hidden`, so nobody can swipe or scroll the row back. That shipped once and visitors complained the same day. Keep the row a real scroll area and let a script move `scrollLeft`.
  - Markup is a plain strip (`overflow-x: auto`, `overscroll-behavior-x: contain`, scroll snap, hidden scrollbar, `tabindex="0"` with `role="group"` and an `aria-label` so the arrow keys move it). That is the whole no-JS and reduced-motion version.
  - The script sets `data-running` (CSS then turns snapping off, since it fights the small steps, adds a `mask-image` fade and drops the track padding), and only then measures. It clones the cards (clones `aria-hidden="true"`) until the track has two equal halves, each at least as wide as the row. With only one copy the wrap band below does not fit on a wide screen. Space cards with `margin-right`, not flex `gap`, so half the track is exactly one half.
  - A `requestAnimationFrame` loop adds about 40 px a second (elapsed time capped at 100 ms so a tab coming back does not leap). Keep the position in a band one half wide, from `max((half - clientWidth) / 4, 0)`, and shift by one half when it leaves the band. The band stays clear of both ends, so a swipe never hits an end and stops dead.
  - Keep the exact position in a variable and remember the `scrollLeft` read back after each own write. A scroll event with another value is the reader: pause for 2 s, and write only when the position has to wrap, because any write cuts the swipe's momentum short.
  - Pause on `:hover` (only when `(hover: hover)` matches), `:focus-visible`, a held finger and off screen (IntersectionObserver). Use touch events for the finger, not pointer events: the browser cancels the pointer once a swipe starts. On `(hover: none)` set `user-select: none` and `-webkit-touch-callout: none`, or a long press selects text.
  - No pause button and no mouse drag unless the owner asks. Both owners refused the button. WCAG 2.2.2 wants a way to stop it, which hover, focus and touch give.
  - Ctrl+F finds each quote twice because of the clones. Screen readers read each quote once.
- A pseudo-element can follow its parent's scroll position: `view-timeline: --name` on the parent, `animation-timeline: --name` on `li::after`. Stagger with different `animation-range` values (`cover 15% cover 30%`, then `cover 25% cover 40%`).

## Testing the fallback in Chrome

Chrome supports scroll timelines, so serve a copy of the page with:

- a script before the page script: `const s = CSS.supports.bind(CSS); CSS.supports = (a, b) => String(a).includes('animation-timeline') ? false : s(a, b);`
- a stylesheet: `.section > *, .grid > li { animation: none !important; }`

If the page sets `html { scroll-behavior: smooth }`, a scripted `scrollTo(0, y)` scrolls smoothly too and the next read sees the old position: pass `{ top: y, behavior: 'instant' }`. To check a scroll-driven animation, read `document.getAnimations()` and `effect.getComputedTiming().progress` at a few scroll positions.

Then scroll in steps that wait for frames (`requestAnimationFrame` twice per step). Scripted instant scrolls in a tab that is not painting skip IntersectionObserver callbacks and look like a bug when they are not.
