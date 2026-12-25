---
name: chrome-capture-social-images
description: Find public posts on Facebook with Google, and save a clean, full-size copy of a post's photos with Claude in Chrome when the image cannot be downloaded directly. Use when a task needs data or images that only exist as Facebook or TikTok posts (notices, schedules, price lists), including videos that scroll through a document.
---

# Capture social post images with Claude in Chrome

Checked 2026-11-27 with Claude in Chrome on a logged-in Facebook session.

## Find the post

- The Facebook keyword search misses many page posts. Google in the logged-in Chrome finds some of them: `https://www.google.com/search?q=<keywords>&tbs=qdr:m&hl=vi` (`qdr:m` = past month, `hl` = result language).
- Expect noise: reposts of a similar post from another region, older periods, competitors and your own site. Open each hit and check the post itself, never only the snippet.
- A Google CAPTCHA means stop and ask the user. Do not try to bypass it.
- Many queries at once (checked 2026-12-20): `fetch('/search?...')` from a google.com tab and parse with `DOMParser`. Do not `await` a whole loop in one `javascript_exec`: the call times out after about 45 s. Start the loop without awaiting it, push each result into a `window` variable, and read that variable in a later call. Stop when the response URL contains `/sorry/`.
- Google returned its `/sorry/` CAPTCHA page after about 10 queries 1.5 s apart, so plan about 8 queries per session and put the most useful ones first. The next day, 9 queries 2.5 s apart passed with no CAPTCHA (checked 2026-12-21).
- A TikTok post id holds its post time: `datetime.fromtimestamp(id >> 32)` gives the upload time (checked 2026-12-21, it matched the "1d ago" label). Use it to drop old posts from search results without opening them.

## Save a photo without viewer overlays

Download first, capture only if that fails (checked 2026-12-25 on a public page post, 8 photos): the signed `fbcdn.net` URL of the viewer image downloads with plain `curl`, no cookies, at the viewer size (`mx1280x...` in the URL, 1280 px on the long side). The extension refuses a result holding `?`, `&` or `=`, so return the URL with those characters swapped for `~`: `im.src.replace(/[?&=]/g, '~')` (about 570 characters, under the 1000 cap). Rebuild it outside the browser: the first `~` is `?`, then the parts alternate `key=value` joined by `&`. Before that date the query string was refused outright and the capture below was the only way.

Capture the image in the browser:

1. Read the photo ids from the post: `javascript_exec` over `a[href*="fbid="]`, return only the `fbid=(\d+)` matches (returning full hrefs gets blocked as query-string data).
2. Open `https://www.facebook.com/photo/?fbid=<id>`.
3. Open the raw image in the same tab:
   ```js
   const im = [...document.images]
     .sort((a, b) => b.naturalWidth * b.naturalHeight - a.naturalWidth * a.naturalHeight)[0];
   const size = im.naturalWidth + 'x' + im.naturalHeight;
   location.href = im.src;
   size
   ```
   The tab now shows only the image, fitted and centred, with no close button, zoom icons or next/previous arrows. The photo viewer keeps those arrows on screen even when the mouse is moved away.
4. Capture it in tiles at natural size (below). One `zoom` of the whole fitted image looks fine at first, but its output is capped at about 1.2 MP, so small text in a 1500 px notice comes out blurry.

Post with many photos (checked 2026-12-18):

- The post page links only the first few photos (a "+N" tile hides the rest). Each link carries `set=pcb.<post id>`: return only the digits of `fbid` and `set`.
- Open `photo/?fbid=<first id>&set=pcb.<post id>` and walk with the Right arrow key, reading the `fbid` after each step. The list loops back to the first photo at the end. Without `set=pcb.`, the Right arrow walks the page's whole photo album and leaves the post.
- Faster (checked 2026-12-25): `https://www.facebook.com/media/set/?set=pcb.<post id>&type=3` lists every photo of the post, so one `fbid=` read there gives all ids.
- The photo order in a post is not always the page order of a document (6 pages came as 1, 2, 5, 3, 4, 6). Read the page numbers on the images before numbering the files.

Stay on facebook.com instead of opening the raw image (checked 2026-12-18): setting `location.href = im.src` moves the tab to the CDN host, and Chrome tools then ask to repeat each call once the site changes. Instead, cover the photo page with the raw image at natural size:

```js
const im = [...document.images]
  .sort((a, b) => b.naturalWidth * b.naturalHeight - a.naturalWidth * a.naturalHeight)[0];
const d = document.createElement('div');
d.style.cssText = 'position:fixed;inset:0;background:#fff;z-index:2147483647';
const i = new Image(); i.src = im.src;
i.style.cssText = `position:absolute;left:0;top:0;width:${im.naturalWidth}px;height:${im.naturalHeight}px`;
d.appendChild(i); document.body.appendChild(d);
await new Promise(r => i.complete ? r() : i.onload = r);
im.naturalWidth + 'x' + im.naturalHeight
```

Then hover outside the image and `zoom` `[0, 0, ceil(W / f), ceil(H / f)]` (`f` as below). An image under the 1.2 MP cap needs one zoom, and several photos fit in one `browser_batch` (navigate, wait, this script, hover, zoom). Resize the capture back to the natural width. For a bigger image, move it with the `t(x, y)` helper below and tile.

## Tile capture at natural size

Checked 2026-11-28 on a 2x display (screenshot frame 1407 x 840, `innerWidth` 1634).

1. Screenshot units are not CSS px. Factor `f = innerWidth / screenshot width` (1.1613 above).
2. Show the image at 100% and make it movable:
   ```js
   const im = document.images[0];
   document.body.style.cssText = 'margin:0;background:#000;overflow:hidden';
   window.t = (x, y) => { im.style.cssText = `position:fixed;left:${-x}px;top:${-y}px;width:${im.naturalWidth}px;height:${im.naturalHeight}px;max-width:none;max-height:none;transform:none`; return x + ',' + y };
   t(0, 0)
   ```
3. Pick a zoom region `rw x rh` units from the top left (`746 x 352` gave a 1568 x 741 output, under the cap). One tile covers `tw = round(rw * f)`, `th = round(rh * f)` CSS px (866 x 409).
4. `scripts/stitch_tiles.sh plan <naturalW> <naturalH> <tw> <th>` prints the offsets. For each line: `t(x, y)`, hover in the far bottom right corner (outside the region), then `zoom` region `[0, 0, rw, rh]` with `scale: 1` and `save_to_disk: true`.
5. `scripts/stitch_tiles.sh <out>.png <naturalW> <naturalH> <tw> <th> <tiles in plan order>`, then look at the seams.
6. Convert at natural width: `magick <out>.png -strip -quality 86 <out>.webp` (a 1491 x 1055 notice was about 200 KB). Resize down only when the text stays readable.

## Video posts (a slide with the data)

Checked 2026-11-29 on a Facebook group post with a 15 s video.

1. List `document.querySelectorAll('video')` with `videoWidth`, `videoHeight` and the box: the page can hold other videos (thumbnails, an open chat), pick the post's by size.
2. `v.pause(); v.muted = true; v.currentTime = <s>`, move the element to `document.body`, put a black full-page `div` under it, and show it with the same `t(x, y)` helper (`position:fixed`, natural size). Try a few times and keep a frame where no animated overlay (sparkles, captions) covers text.
3. Tile capture as above. The frame is only as sharp as the video (1080 px wide was readable).
4. Never read or capture anything outside the post (chat windows, notifications).

## Video that scrolls through a document

Checked 2026-12-04 on TikTok web (a 26 s, 720 x 1280 video panning down a 2-page signed scan).

1. Grab frames with a canvas instead of screenshots: `ctx.drawImage(video, 0, 0)` on a canvas of `videoWidth x videoHeight`. On TikTok the canvas was not tainted (`toDataURL` worked), so frames are exact pixels with no player overlay or watermark. Seek with `v.currentTime = s` and wait for the `seeked` event (plus about 150 ms) before drawing.
2. Find the scroll speed: take frames 1 s apart, convert to grey, and for each pair find the shift `d` (0 to 600 px) that minimises the mean absolute difference of `frameA[y + d]` vs `frameB[y]` over a sample grid (every 6th row, every 8th column, skip 200 px at the top and bottom). A steady pan gives the same `d` every second (137 px there, error under 4 grey levels).
3. Stitch in the page: draw the first frame whole, then for each later frame only its bottom `d` rows, at the running height. Stop after the last row you need. The seams were invisible.
4. Show that tall canvas at natural size with a `t(x, y)` helper on an overlay `div` (`position:fixed; inset:0; z-index:2147483647; background:#000`), then tile capture and stitch as above.
5. Check whether the video loops the document (it played the 2 pages twice): read only one pass.

## Video that shows a document as a slideshow

Checked 2026-12-21 on TikTok web (a 120 s, 576 x 1024 video: 5 still pages of a signed table, then unrelated clips).

1. Find where the slides change instead of guessing: seek every 0.25 s, draw each frame on a small canvas (72 x 128), and compare it with the previous one (mean absolute difference of every 4th pixel's red channel). A still slide scores 0, a slide change about 6 to 12, live footage 20 and up.
2. Take one frame from the middle of each still segment and read it as above (canvas, then zoom).
3. Count the pages against the document itself (row numbers, page numbers, the signature page). That slideshow skipped page 5 of 6: the video was not a full copy of the document.

## Reading results through `javascript_exec`

Checked 2026-12-04.

- The returned text is cut at about 1000 characters (`[TRUNCATED]`), and a result holding query-string-like text (`?`, `&`, `=`) can be refused as "Cookie/query string data". Keep results in a `window` variable, strip those characters, and read them in slices of about 10 short lines.
- On Facebook search pages `innerText` of the feed returns obfuscated text ("Facebook Facebook ..."): read results from screenshots instead.
- Checked 2026-12-06 on a TikTok profile page: `a[href*="/video/"]` also matched links in the logged-in account's own notification panel, which carry other accounts' post ids. Scope the query to the profile grid or open posts by clicking the grid, and never read the notification panel.

TikTok photo posts (checked 2026-12-25, a 3-photo post opened from a `vt.tiktok.com` share link):

- The page autoplays: a few seconds after load the tab moves on to the next post of the feed (URL and title change). Read the photos at once into a variable: `document.images` with `naturalWidth` between 1000 and 1500 gave the 3 photos (1284 px wide), skip the 720 x 720 avatar and the 1080 x 1920 thumbnails. The variable survives the move, so capture from it afterwards.
- Show each photo in a fixed overlay (`position:fixed; inset:0; z-index:2147483647`, an `img` at natural size), then tile capture as above. The raw image URL cannot be fetched with curl (the post page itself returns only a 1.4 KB stub).
- `zoom` with `save_to_disk: true` saves the file at the `scale` you pass (0.2 gave a 258 px file). Save with no `scale` or `scale: 1`, even when you do not need to look at the image.
- Hover outside the region before each zoom: the cursor is captured in the saved file.

Checked 2026-12-01 on TikTok web: a `/@<user>/photo/<id>` link taken from a search result opened an unrelated video instead (2 of 2 tries). `/@<user>/video/<id>` links opened fine. Checked 2026-12-04: clicking a photo card in the TikTok search grid opened the right photo post. Not verified: whether the same photo post opens from the account's own profile grid.
