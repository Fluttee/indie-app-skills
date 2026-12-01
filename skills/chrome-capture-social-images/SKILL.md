---
name: chrome-capture-social-images
description: Find public posts on Facebook with Google, and save a clean, full-size copy of a post's photos with Claude in Chrome when the image cannot be downloaded directly. Use when a task needs data or images that only exist as Facebook photo posts (notices, schedules, price lists).
---

# Capture social post images with Claude in Chrome

Checked 2026-11-27 with Claude in Chrome on a logged-in Facebook session.

## Find the post

- The Facebook keyword search misses many page posts. Google in the logged-in Chrome finds some of them: `https://www.google.com/search?q=<keywords>&tbs=qdr:m&hl=vi` (`qdr:m` = past month, `hl` = result language).
- Expect noise: reposts of a similar post from another region, older periods, competitors and your own site. Open each hit and check the post itself, never only the snippet.
- A Google CAPTCHA means stop and ask the user. Do not try to bypass it.

## Save a photo without viewer overlays

Facebook photo URLs are signed CDN links and the extension redacts their query string, so `curl` is not an option. Capture the image in the browser instead:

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

Not verified: TikTok photo posts (the photo viewer capture still works there, the raw image step is untested).

Checked 2026-12-01 on TikTok web: a `/@<user>/photo/<id>` link taken from a search result opened an unrelated video instead (2 of 2 tries). `/@<user>/video/<id>` links opened fine. Not verified: whether the same photo post opens from the account's own profile grid.
