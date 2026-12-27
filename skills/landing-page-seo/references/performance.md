# Hero performance recipes

## Animated GIF to video

Why: GIF stores near-full frames with 256 colors; H.264 and VP9 store only changes between frames. A screen recording compresses 8 to 18 times better. Lighthouse flags it as "Use video formats for animated content".

Measured on a macOS app landing page: `demo.gif` 2.0 MB, `demo.mp4` (H.264) 241 KB, `demo.webm` (VP9) 113 KB, poster WebP 20 KB.

```sh
# Even dimensions are required for yuv420p
ffmpeg -i demo.gif -an -movflags +faststart -pix_fmt yuv420p \
  -vf "scale=trunc(iw/2)*2:trunc(ih/2)*2" -c:v libx264 -crf 23 -preset slow demo.mp4
ffmpeg -i demo.gif -an -pix_fmt yuv420p -c:v libvpx-vp9 -b:v 0 -crf 34 -row-mt 1 \
  -vf "scale=trunc(iw/2)*2:trunc(ih/2)*2" demo.webm
ffmpeg -i demo.gif -frames:v 1 -c:v libwebp -quality 85 demo-poster.webp
ffprobe -v error -select_streams v:0 -show_entries stream=width,height -of csv=p=0 demo.mp4
```

Compare a frame side by side before shipping (`ffmpeg -ss 4 -i demo.gif -frames:v 1 a.png`, same for the MP4).

```html
<video id="demo" autoplay muted loop playsinline width="480" height="692"
       poster="assets/demo-poster.webp"
       aria-label="Describe what the recording shows">
  <source src="assets/demo.webm" type="video/webm" />
  <source src="assets/demo.mp4" type="video/mp4" />
</video>
```

- `muted` and `playsinline` are required for autoplay on iOS Safari. Low Power Mode can still block autoplay; the poster covers that case, and `play().catch` keeps the console clean.
- `width`/`height` equal the encoded size so the layout does not shift.
- Update CSS selectors that targeted the old `img`.

Reduced motion, null-safe and Promise-safe:

```js
(function () {
  var demo = document.getElementById('demo');
  if (!demo || !window.matchMedia) return;
  var reduce = window.matchMedia('(prefers-reduced-motion: reduce)');
  var sync = function () {
    if (reduce.matches) {
      demo.pause();
      demo.currentTime = 0;
    } else {
      var p = demo.play();
      if (p && p.catch) p.catch(function () {});
    }
  };
  sync();
  if (reduce.addEventListener) reduce.addEventListener('change', sync);
})();
```

Keep the original GIF in the repo when awesome lists or store pages use it as a screenshot.

## Host without byte ranges, and a loop with no hard cut

- Safari asks for byte ranges to play a video URL. Check the host: `curl -s -o /dev/null -D - -H 'Range: bytes=0-1' <url>` should answer 206. Cloudflare Workers static assets answered 200 with the whole file (checked 2026-12-24).
- For a short clip on such a host, `fetch` it whole and set `video.src = URL.createObjectURL(blob)`, with the poster showing meanwhile. The CSP needs `media-src blob:` and `connect-src 'self'`. Checked in Chrome; not checked yet on a real iPhone or Safari.
- Loop without a jump: cut the first half second off and crossfade it onto the end (ffmpeg `xfade`), then take the poster from the new first frame.
- Play/pause button (owner's choice on two sites): with a mouse it shows only while the pointer is on the clip or on keyboard focus (`@media (hover: hover)`); on touch it stays at 0.6 opacity. Pause off screen with an `IntersectionObserver`, and keep a pause the visitor made. `role="img"` is not allowed on `<video>`: use `aria-label` alone.

## A YouTube embed instead of the self-hosted video

Use it when the owner wants the page to send views to a channel (for example the same clip uploaded as a Short). Checked in desktop Chrome on 2026-12-01 unless marked otherwise.

- Use `https://www.youtube.com/embed/<id>`, not `youtube-nocookie.com`, when views should count. Whether the privacy-enhanced host counts views is not verified, so it is the safe choice only when views do not matter.
- Silent loop: `?autoplay=1&mute=1&loop=1&playlist=<id>&playsinline=1&rel=0`. `loop` needs `playlist` set to the same id (from the IFrame player docs).
- Keep the player controls. `controls=0` still shows the title, channel avatar, the previous/pause/next buttons and the logo for about 2 s at start and on hover, and it removes the fullscreen button, so the visitor can no longer zoom. YouTube's terms do not allow covering that UI.
- A click inside the cross-origin iframe never reaches the page's handlers, so a lightbox cannot open from it. Leave that card out of the lightbox's slide list (`cards.filter((c) => c.querySelector('img, video'))`) so slide indexes still match the other cards.
- YouTube's API policies allow autoplay only when at least half the player is on screen (policy text, not enforced by the player). Put the URL in `data-src` and set `src` from an `IntersectionObserver` once the ratio is 0.5, or the visible part is half of `rootBounds.height` for a screen shorter than the player. Drop `autoplay` from the URL under `prefers-reduced-motion`. Without `IntersectionObserver` set it at once. Checked: no load with 120 px of a 480 px player on screen, load at 320 px.
- Until `src` is set the iframe is empty, so give it the poster as a CSS background (`background: <color> url("<poster>.webp") center / cover`). A `<noscript>` link to the video on top covers visitors without JS.
- Auto-generated captions such as "[Music]" can show for viewers whose YouTube or OS caption setting is on. `cc_load_policy=0` is not documented (only `1` is). Unpublishing the auto captions in YouTube Studio should stop it (not verified).
- Keep the MP4 and its code in the repo if the owner may switch back. In `VideoObject` add `embedUrl` next to `contentUrl` (see structured-data.md).

## Self-host Google Fonts

1. Fetch the CSS with a modern browser User-Agent so Google returns woff2 with `unicode-range` per subset:

```sh
curl -s -A 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0 Safari/537.36' \
  'https://fonts.googleapis.com/css2?family=Be+Vietnam+Pro:wght@400;500;600;700;800&display=swap' -o gf.css
```

2. Download each `url(...)` to `assets/fonts/<family>-<weight>-<subset>.woff2` (static families return one file per weight; variable families return one file covering a weight range, so name it `<family>-var-<subset>.woff2` and keep the range in `font-weight`), rewrite `src` to a path relative to the stylesheet (`./assets/fonts/...`), keep `unicode-range` and `font-display: swap`. Prepend the `@font-face` block to the main stylesheet.
3. Add the font license: `OFL.txt` from `github.com/google/fonts/tree/main/ofl/<family>`, where the folder name is lowercase without spaces (`bevietnampro`).
4. Remove the `preconnect` and stylesheet links to Google Fonts on every page.
5. Preload only what the hero needs, with the same URL the CSS resolves to, and `crossorigin`:

```html
<link rel="preload" href="./assets/fonts/be-vietnam-pro-800-latin.woff2" as="font" type="font/woff2" crossorigin />
```

For Vietnamese text both `latin` and `vietnamese` subsets are needed. Weights used: `rg -o 'font-weight: *[0-9]+' styles.css | sort -u`.

Measured on a Vietnamese landing page: 15 files (5 weights x 3 subsets), 168 KB total, a browser downloads only the subsets the page uses.

## Images

- Serve icons at display size (192px icon for a 36px logo, not the 1024px source).
- `width` and `height` on every `img`, `loading="lazy"` below the fold.
- Stacked SVG waves at the bottom of a section can show a thin line on fractional scales (412 px at 2.625, 1536 at 1.25): every layer and the background blend into the clipped edge row. Lowering the SVG, overlapping it or `clip-path` only moved the line. What worked: end the back layers above the edge, behind the front one, and paint the section's last 8 px in the next section's color, also in any script that redraws the paths. Check by reading pixels at several `deviceScaleFactor`s, whole ones hide it (headless Chrome, 2026-12-27).
- Share image (`og.png`) can stay PNG for sharp text; aim under 100 KB.

## Cache headers (Cloudflare Pages `_headers`)

```
/assets/*
  Cache-Control: public, max-age=604800
```

Use a week, not `immutable`, when filenames are not fingerprinted.

- New hashed files can answer 404 for a minute or two after a Workers static assets deploy: the new HTML is out while some edge servers still run the old version. A `_headers` rule like `/_astro/* immutable, max-age=31536000` applies to that 404 too, so a browser that hit it may keep the broken picture until a hard reload (seen 2026-12-27: about 5% of requests from one location, none two minutes later). After a deploy with new assets, wait, request each new file many times, then look at the page in a fresh browser profile.

## Version the stylesheet and script links

A stylesheet or script that keeps its name (`styles.css`, `app.js`) can stay in the browser cache after a deploy, while the HTML is fresh. The page then renders new markup with old CSS (for example a new card class with no rules). Checked 2026-11-18 on Cloudflare Pages with a custom domain:

- HTML came back with `max-age=0, must-revalidate`, but `.css` and `.js` came back with `public, max-age=14400, must-revalidate`, so a returning visitor kept the old file for up to 4 hours.
- The Pages default is `max-age=0` for every file. The 4 hours most likely come from the zone's Browser Cache TTL (default 4 hours). Not verified which setting it is, and whether a `_headers` rule can lower it was not tested.

Fix that works whatever the cache setting: put a content hash on every link, `href="./styles.css?v=<hash>"`. A changed file gets a new URL (Cloudflare keeps the query string in the cache key by default), an unchanged one keeps its cache.

- Do it in the build, not by hand. A static site generator that copies hand-written HTML unchanged (Eleventy passthrough copy) does not run its transforms on those files, so rewrite the built HTML in a post-build hook (Eleventy: `eleventyConfig.on("eleventy.after", ({ directories }) => ...)`, which runs after passthrough copying ends, checked on 3.1.7). Hash the source file, match `href`/`src` with or without `./` and `/`, and replace an existing `?v=` so watch builds do not stack it.
- Files referenced from inside the CSS or JS (fonts, images) are not covered: give them a new name when their content changes.
- After the deploy, open the live page (not only the local build) and check the new markup has its styles. A local build never shows a cache mix.
