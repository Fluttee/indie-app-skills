# App Store creative assets (header and search results)

App Store Connect has a "Header and Search Results" tab on the version page (late 2026). Both assets are optional and show only on iOS 27 and iPadOS 27 or later. Without them the product page uses the normal top area, and search results show up to 3 screenshots or app previews.

## Decide first

- **Header**: worth doing. It is one image or one short loop, and a live header can be changed later with "Publish Header Update" without a new version. Do not hold the first submission for it.
- **Search results asset**: for a new or little-known app, keep the screenshots. Real UI in search tells people what the app does faster than artwork. Revisit when there is traffic for a product page test.
- **Videos in general**: skip app previews and the Play promo video for a simple utility or study app. Screenshots already show the screens, a video must be redone after every UI change, and the Play video is a YouTube link few people tap. A generated header loop (below) is different: no filming, cheap to redo.

## Sizes and formats

Read the tab's "Supported sizes" line before rendering; Apple changes these.

| Asset | Size | Formats |
| --- | --- | --- |
| Universal (header and search results) | 5244x2950 (16:9) | PNG only |
| Header image | 3840x1646 (21:9) | PNG, JPEG |
| Header video | 3840x1646 (21:9), 30 or 60 fps, 5 to 30 s | MOV, M4V, MP4. Muted by default, loops |
| Search results | 3:2 from 1920x1280 to 3840x2560, or 16:9 5244x2950 | PNG, JPEG, or video (muted, cannot be unmuted) |

No alpha channel. Content rules: no prices, discounts, URLs or copyright symbols, no awards the app has not received, no Apple awards, no other platform or store logos, 4+ age rating. Localize any text for every language the app supports. Guidance and templates: <https://developer.apple.com/app-store/asset-best-practices/>

## Safe areas

Measured from Apple's static PSD templates (download from the best-practices page; the `go/?id=` links redirect to `devimages-cdn.apple.com/design/resources/download/app-store/creative_assets-*-static.psd`). To measure again: `sips -s format png <template>.psd --out t.png`, then find the bounds of the green "ART SAFE AREA" box with Pillow.

| Template | Canvas | Art safe area |
| --- | --- | --- |
| Universal 16:9 | 5244x2950 | x 1921 to 3322, y 660 to 1621 |
| Header 21:9 | 3840x1646 | x 1097 to 2742, y 493 to 1153 |

What App Store Connect's Device Preview showed for a 21:9 header (Nov 2026):

- iPhone and iPad in portrait, and iPhone Duo, show almost the full width. The horizontal safe area is much narrower than what people see.
- iPad and iPhone Duo in landscape crop the top (down to about y 170 to 325) and the bottom (from about y 1320). Anything below about y 1320 is hidden there.
- The app icon, name, subtitle and Get button sit below the header, not on it. Repeating the name or icon in the artwork wastes space.

So: keep the headline inside the safe area, let background bands (a road, a pattern) run full width, and put nothing important below about 80% of the height.

## Text size

A headline sized to look right on a desktop preview reads small on an iPhone, where the 3840-wide header is about 390 points wide.

- One short phrase, at most 2 lines. A font size around 4% of the canvas width (about 150 to 160 px on 3840) fills the safe area width and stays readable.
- Drop subtitle lines. At header scale they are unreadable on a phone.
- Measure the rendered text bounds (Pillow, bright pixels) and confirm they sit inside the safe area before encoding.

## Render a header loop without filming

1. Lay out the frame in HTML at half size (1920x823 for 3840x1646) and capture it with headless Chrome at `--force-device-scale-factor=2`, with the moving elements hidden (a query flag that sets `display: none`). Use the app's own fonts and artwork with absolute `file://` paths.
2. Export each moving element as a sprite PNG at final pixel size (Pillow; recolor silhouettes by alpha).
3. Compose with ffmpeg, one `overlay` per sprite, positions as a function of time:

```bash
X() { echo "START-DIST*mod(t/$1+$2\,1)"; }   # period in s, phase 0..1
ffmpeg -loop 1 -framerate 30 -i bg.png -i sprite_a.png -i sprite_b.png \
  -f lavfi -i anullsrc=channel_layout=stereo:sample_rate=48000 \
  -filter_complex "[0][1]overlay=x='$(X 12 0)':y=Y1:eval=frame[v1];[v1][2]overlay=x='$(X 24 0.5)':y=Y2:eval=frame,format=yuv420p[v]" \
  -map "[v]" -map 3:a -t 24 -r 30 -c:v libx264 -profile:v high -crf 18 \
  -c:a aac -b:a 128k -shortest -movflags +faststart header.mp4
```

- `START` is an x just right of the canvas and `DIST` the travel until the sprite leaves on the left (both in pixels); use one `overlay` per sprite with its own period and phase.
- The video length must be a common multiple of every sprite's period (12 s and 24 s in a 24 s video), so the last frame meets the first and the loop has no jump.
- Keep a silent stereo AAC track and `+faststart`; export frame 0 as the poster PNG.
- Check placement on extracted frames at full resolution (for example: no vehicle pixel overlaps a lane line) at several timestamps, not just one.

## Google Play feature graphic

Exactly 1024x500 (about 2.05:1), PNG or JPEG, up to 15 MB. Play rejects any other size, so a 1200x630 Open Graph image cannot be uploaded as is (checked Nov 2026).

To reuse an OG image without cropping content: remove about 44 uniform background rows (find rows where the inner area is one color, and take them from the middle of the padding, away from rounded corners). That brings 1200x630 to 1200x586, the 2.048 ratio. Then resize to 1024x500 with Lanczos. Save as RGB without alpha. This only fixes the size: a left-aligned layout still loses its first letters in Play search (next section).

## Crops of the feature graphic and the share image

Both images are shown cropped in some places, so the layout matters more than the size.

- **Play search results (observed Nov 2026, Android):** the feature graphic appears in a card of about 16:9, cut on both sides. Text that starts near the left edge loses its first letters. Google does not publish exact pixel safe areas; third-party guides suggest 50 to 80 px margins on each side.
- **Facebook link in a comment (observed Nov 2026):** the preview is a small square thumbnail cut from the centre of a 1200x630 `og:image`, about x 285 to 915. Facebook's FAQ says images under 600x315 (and over 200x200) always render as a small square. No meta tag picks the crop.

Layout that survives both:

- Centre the logo, the app name and the headline. Split the headline into 2 short lines so the widest line fits the centre square with about 50 px to spare (about 72 px bold type on 1200x630 for a 14-character line).
- Drop the subtitle sentence. It is cut mid-word in the square; the description text (`og:description`, store text) carries it.
- Background bands (a road, a pattern) can run full width, and a cut there does not look broken. A frame or border around the content does: it reads as an error when its sides are cut.
- Check by cropping the render: the centre 630x630 of the share image, and the centre 16:9 of the feature graphic.

After replacing the share image:

- Publish it under a new file name when the site caches static assets. Facebook keeps its own copy and, per its FAQ, a changed `og:image` applies only to new shares; run "Scrape Again" in the Sharing Debugger (<https://developers.facebook.com/tools/debug/>) for the main links.

Rendering both with headless Chrome: copy the site's `@font-face` rules, one rule per font subset with its `unicode-range`. Several subset files listed in one `src` are fallbacks, not a union, so only the first subset is used. Also pass `--virtual-time-budget=3000` so web fonts load before the capture. Without these two, a capture fell back to a serif font (Nov 2026, Chrome headless=new; which of the two was required was not isolated).

If a promo video is attached, Play is said to draw a play button over the centre of the graphic (not verified yet), so keep the centre free of key text in that case.

## Review loop

- Save every revision as a new file (`header_v1_small_text.mp4`, `header_v2_big_text.mp4`). Never overwrite the version the user is comparing in the console.
- The user drags the file in and opens **Preview** for iPhone, iPad and iPhone Duo in both orientations. Nothing is stored until Save.
- When the user reports an old look after a fix, compare the reported pixel positions with the new file: players such as QuickTime keep showing the old file after it is overwritten.
