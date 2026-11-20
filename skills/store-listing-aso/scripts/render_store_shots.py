"""Render captioned store screenshots: a caption on a brand color above the app
screen in a rounded, iPhone-like frame. Uses headless Chrome.

Usage:
  python3 render_store_shots.py <raw_dir> <out_dir> <preset> --shots shots.json
         [--font-css fonts.css] [--font-family 'My Font'] [--bg '#174EA6']
         [--fg '#FFFFFF'] [--sub '#D9E5FA'] [--only <id>] [--chrome <path>]
         [--flow] [--island]

raw_dir holds <id>.png captures (full screen, status bar kept). shots.json is a
list of {"id", "title", "subtitle", "stores"?, "landscape_in"?}; "stores" limits
an image to the listed presets. Output: <out_dir>/<nn>_<id>.png numbered per
preset.
A landscape capture in a portrait preset is turned 90 degrees (top of the phone
at the top), because the App Store turns a landscape image in a portrait set and
its caption would read sideways. List a preset in "landscape_in" to render that
shot as a landscape image instead, with the <preset>_land layout (Google Play
shows landscape images as they are). --flow does not apply to that shot.
Keep headlines to 2 lines and subtitles to 1 so the screen sits at the same
spot on every image. --flow puts the screen right under the caption instead
(its top then moves with the number of caption lines), to match a set made
that way (bleed presets only). --island paints a Dynamic Island on iOS
simulator captures, which have none: at the top of a portrait capture, at the
left of a landscape one (phone turned with its top to the left).
Landscape presets (*_land) take landscape captures. --font-css may use
url() paths relative to the CSS file. Needs Pillow.
"""
import argparse
import html
import json
import pathlib
import shutil
import subprocess
import sys

# name: (width, height, device width ratio, headline size ratio, kind, bleed)
# bleed: the screen keeps one size and runs off the bottom edge.
PRESETS = {
    "play_phone": (1080, 1920, 0.72, 0.078, "phone", True),
    "appstore_6_3": (1206, 2622, 0.84, 0.078, "phone", True),
    "appstore_6_9": (1320, 2868, 0.84, 0.078, "phone", True),
    "ipad_13": (2064, 2752, 0.70, 0.050, "tablet", False),
    # Landscape: one landscape capture under the caption, not bleeding.
    "play_phone_land": (1920, 1080, 0.76, 0.035, "phone", False),
    "appstore_6_3_land": (2622, 1206, 0.70, 0.0286, "phone", False),
}

# Dynamic Island on a portrait capture, as fractions of the capture width:
# left, top, right, bottom. Measured on a store set that passed review
# (about 126 x 37 pt on a 402 pt wide iPhone screen).
ISLAND = (0.345, 0.035, 0.656, 0.1255)

CHROME_CANDIDATES = [
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
    "google-chrome",
    "chromium",
    "chromium-browser",
]


def find_chrome(explicit):
    for c in [explicit] if explicit else CHROME_CANDIDATES:
        if pathlib.Path(c).exists() or shutil.which(c):
            return c
    sys.exit(f"Chrome not found: {explicit}" if explicit else "Chrome not found, pass --chrome")


def turned(raw, work):
    """Copy of a landscape capture turned upright, top of the phone at the top."""
    from PIL import Image

    out = work / f"turned_{raw.name}"
    # The capture has the top of the phone on the left: turn it clockwise.
    Image.open(raw).rotate(-90, expand=True).save(out)
    return out


def font_css_text(path):
    """The CSS with relative url() paths made absolute file:// URLs."""
    import re

    path = pathlib.Path(path).resolve()

    def absolute(m):
        url = m.group(2)
        if re.match(r"^[a-z]+:", url):
            return m.group(0)
        return f"url('{(path.parent / url).resolve().as_uri()}')"

    return re.sub(r"url\((['\"]?)([^'\")]+)\1\)", absolute, path.read_text(encoding="utf-8"))


def with_island(raw, work):
    """Copy of the capture with the Dynamic Island painted on it."""
    from PIL import Image, ImageDraw

    im = Image.open(raw).convert("RGB")
    iw, ih = im.size
    short = min(iw, ih)
    left, top, right, bottom = (round(v * short) for v in ISLAND)
    if iw > ih:
        # Landscape with the top of the phone on the left.
        box = (top, ih - right, bottom, ih - left)
    else:
        box = (left, top, right, bottom)
    thick = min(box[2] - box[0], box[3] - box[1])
    ImageDraw.Draw(im).rounded_rectangle(box, radius=thick // 2, fill="black")
    out = work / f"island_{raw.name}"
    im.save(out)
    return out


def page(shot, raw, preset, opt):
    from PIL import Image

    w, h, dev_ratio, head_ratio, kind, bleed = PRESETS[preset]
    head = round(w * head_ratio)
    sub = round(head * 0.5)
    top = round(h * 0.05)
    gap = round(head * 0.8)
    iw, ih = Image.open(raw).size
    screen_ratio = ih / iw
    # Room for the tallest caption: 2 headline lines and 2 subtitle lines.
    cap_max = round(top + head * 1.16 * 2 + head * 0.36 + sub * 1.4 * 2 + gap)
    bottom = round(h * 0.04)
    dev_w = round(w * dev_ratio)
    if not bleed:
        dev_w = min(dev_w, int((h - cap_max - bottom) / screen_ratio))
    dev_h = int(dev_w * screen_ratio)
    # A modern iPhone screen corner is about 55pt on a 402pt wide screen.
    radius = round(min(dev_w, dev_h) * (55 / 402 if kind == "phone" else 0.035))
    if bleed and opt.flow:
        # The screen follows the caption, whatever its number of lines.
        cap_css = f".cap{{padding:{top}px {round(w * 0.07)}px 0;text-align:center}}"
        dev_pos = f"margin:{gap}px auto 0;"
    elif bleed:
        # Fixed caption block (2 headline lines, 1 subtitle line) so the
        # screen starts at the same height on every image.
        cap_h = round(top + head * 1.16 * 2 + head * 0.36 + sub * 1.4)
        cap_css = (f".cap{{height:{cap_h}px;padding:{top}px {round(w * 0.07)}px 0;"
                   f"display:flex;flex-direction:column;justify-content:center;text-align:center}}")
        dev_pos = f"margin:{gap}px auto 0;"
    else:
        dev_top = h - bottom - dev_h
        cap_css = (f".cap{{position:absolute;left:0;right:0;top:0;height:{dev_top - gap // 2}px;"
                   f"padding:0 {round(w * 0.07)}px;display:flex;flex-direction:column;"
                   f"justify-content:center;text-align:center}}")
        dev_pos = f"position:absolute;left:{(w - dev_w) // 2}px;top:{dev_top}px;"
    font_css = font_css_text(opt.font_css) if opt.font_css else ""
    family = f"'{opt.font_family}'," if opt.font_family else ""
    return f"""<!doctype html><html><head><meta charset="utf-8"><style>
{font_css}
*{{margin:0;padding:0;box-sizing:border-box}}
html,body{{width:{w}px;height:{h}px;overflow:hidden}}
body{{background:{opt.bg};color:{opt.fg};font-family:{family}-apple-system,'Segoe UI',Roboto,sans-serif;
 position:relative;-webkit-font-smoothing:antialiased}}
{cap_css}
h1{{font-size:{head}px;line-height:1.16;font-weight:800;letter-spacing:-0.01em;text-wrap:balance}}
p{{margin-top:{round(head * 0.36)}px;font-size:{sub}px;line-height:1.4;font-weight:500;color:{opt.sub};text-wrap:balance}}
.dev{{{dev_pos}width:{dev_w}px;height:{dev_h}px;overflow:hidden;border-radius:{radius}px;
 box-shadow:0 {round(w * 0.02)}px {round(w * 0.06)}px rgba(4,16,40,.45)}}
.dev img{{display:block;width:100%}}
</style></head><body>
<div class="cap"><h1>{html.escape(shot.get('title', ''))}</h1><p>{html.escape(shot.get('subtitle', ''))}</p></div>
<div class="dev"><img src="{raw.as_uri()}"></div>
</body></html>"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("raw_dir")
    ap.add_argument("out_dir")
    ap.add_argument("preset", choices=sorted(PRESETS))
    ap.add_argument("--shots", required=True)
    ap.add_argument("--font-css", help="CSS file with @font-face rules (url() relative to the file or absolute)")
    ap.add_argument("--font-family")
    ap.add_argument("--bg", default="#174EA6")
    ap.add_argument("--fg", default="#FFFFFF")
    ap.add_argument("--sub", default="#D9E5FA")
    ap.add_argument("--only")
    ap.add_argument("--chrome")
    ap.add_argument("--flow", action="store_true", help="screen right under the caption")
    ap.add_argument("--island", action="store_true", help="paint a Dynamic Island on the capture")
    opt = ap.parse_args()
    if opt.flow and not PRESETS[opt.preset][5]:
        sys.exit(f"--flow needs a bleed preset, {opt.preset} is not one")

    chrome = find_chrome(opt.chrome)
    raw_dir = pathlib.Path(opt.raw_dir).resolve()
    out = pathlib.Path(opt.out_dir).resolve()
    out.mkdir(parents=True, exist_ok=True)
    work = out / "_html"
    work.mkdir(exist_ok=True)
    shots = json.loads(pathlib.Path(opt.shots).read_text(encoding="utf-8"))
    shots = [s for s in shots if opt.preset in s.get("stores", [opt.preset])]
    if opt.only and opt.only not in {s["id"] for s in shots}:
        sys.exit(f"--only {opt.only}: no such id for preset {opt.preset}")
    try:
        for n, shot in enumerate(shots, 1):
            if opt.only and shot["id"] != opt.only:
                continue
            raw = raw_dir / f"{shot['id']}.png"
            if not raw.exists():
                sys.exit(f"missing capture: {raw}")
            preset = opt.preset
            if opt.preset in shot.get("landscape_in", []):
                preset = f"{opt.preset}_land"
                if preset not in PRESETS:
                    sys.exit(f"{shot['id']}: no landscape preset {preset}")
            from PIL import Image

            iw, ih = Image.open(raw).size
            if iw > ih and PRESETS[preset][0] < PRESETS[preset][1]:
                raw = turned(raw, work)
            if opt.island:
                raw = with_island(raw, work)
            w, h = PRESETS[preset][:2]
            doc = work / f"{preset}_{shot['id']}.html"
            doc.write_text(page(shot, raw, preset, opt), encoding="utf-8")
            png = out / f"{n:02d}_{shot['id']}.png"
            png.unlink(missing_ok=True)
            result = subprocess.run(
                [chrome, "--headless=new", "--disable-gpu", "--hide-scrollbars",
                 f"--user-data-dir={work / '_chrome'}", "--no-first-run",
                 "--allow-file-access-from-files", "--force-device-scale-factor=1",
                 "--virtual-time-budget=3000", f"--window-size={w},{h}",
                 f"--screenshot={png}", doc.as_uri()],
                capture_output=True, text=True, timeout=120,
            )
            if not png.exists():
                sys.exit(f"render failed: {png}\n{result.stderr[-2000:]}")
            print(png)
    finally:
        shutil.rmtree(work, ignore_errors=True)


if __name__ == "__main__":
    main()
