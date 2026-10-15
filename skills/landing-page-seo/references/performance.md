# Hero performance recipes

## Animated GIF to video

Why: GIF stores near-full frames with 256 colors; H.264 and VP9 store only changes between frames. A screen recording compresses 8 to 18 times better. Lighthouse flags it as "Use video formats for animated content".

Measured on MemStats: `demo.gif` 2.0 MB, `demo.mp4` (H.264) 241 KB, `demo.webm` (VP9) 113 KB, poster WebP 20 KB.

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

Measured on Ôn thi bằng lái: 15 files (5 weights x 3 subsets), 168 KB total, a browser downloads only the subsets the page uses.

## Images

- Serve icons at display size (192px icon for a 36px logo, not the 1024px source).
- `width` and `height` on every `img`, `loading="lazy"` below the fold.
- Share image (`og.png`) can stay PNG for sharp text; aim under 100 KB.

## Cache headers (Cloudflare Pages `_headers`)

```
/assets/*
  Cache-Control: public, max-age=604800
```

Use a week, not `immutable`, when filenames are not fingerprinted.
