---
name: svg-batch-raster
description: Turn many SVG files (sign sets, icon sets, diagrams exported from Inkscape) into small transparent PNG or WebP images for a website or docs, fast and with correct rendering. Use when a page or post needs raster copies of SVG assets, when ImageMagick hangs or fails on an SVG ("UnableToReadFont", very slow), or when exporting a batch of SVGs at a fixed size.
---

# Rasterize many SVGs with one headless Chrome run

Checked 2026-12-09 on macOS with Google Chrome (headless=new) and ImageMagick 7.

## Why not ImageMagick

- SVGs saved by Inkscape often declare a physical size (`width="650mm"`). `magick -density 400 file.svg` then rasterizes a huge canvas and can run for minutes per file.
- With a low density (`-density 30`) the built-in MSVG renderer failed with `UnableToReadFont` on files that contain text.
- Headless Chrome renders the same files correctly, with transparency. One Chrome launch costs about 8 s, so render the whole batch in one page instead of one launch per file.

## Steps

1. Write one HTML page with a fixed grid: one cell per SVG, each cell `200x200` (for a 192 px target) with the image centred and `max-width:192px;max-height:192px`. Use absolute `file://` paths for the images.
   ```html
   <body style="margin:0;background:transparent;display:flex;flex-wrap:wrap;width:1400px">
     <div style="width:200px;height:200px;display:flex;align-items:center;justify-content:center">
       <img src="file:///abs/path/<name>.svg" style="max-width:192px;max-height:192px">
     </div>
     ...
   </body>
   ```
2. Screenshot it once:
   `"Google Chrome" --headless=new --disable-gpu --hide-scrollbars --default-background-color=00000000 --allow-file-access-from-files --window-size=1400,<rows*200> --screenshot=all.png file:///abs/path/page.html`
3. Crop each cell and trim the empty margin (cell `i` with 7 per row is at `x=(i%7)*200`, `y=(i/7)*200`):
   `magick all.png -crop 200x200+<x>+<y> +repage -trim +repage <name>.png`
4. Convert: `magick <name>.png -strip -quality 90 -define webp:alpha-quality=100 <name>.webp`. Signs and icons at 192 px came out at about 4 to 6 KB each.
5. Look at `all.png` once before using the images: it doubles as a contact sheet.
6. For a 3x image shown at 64 px, set `width` and `height` in the `img` tag to the image size divided by 3.

## Gotchas

- In zsh, `for c in $LIST` does not split a string variable into words. Use an array, `${=LIST}`, or run the loop under `bash -c`.
- A `#fragment` in the URL does not scroll a headless `--screenshot`: it always captures from the top. To check a section low on a page, take a tall window (`--window-size=400,16000 --force-device-scale-factor=1`) and crop it.
- Keep the page, the list of names and the commands next to the output (or in the project's README) so the set can be made again.
