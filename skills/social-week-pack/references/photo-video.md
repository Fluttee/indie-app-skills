# Short video from the owner's own photos

Checked on 01/12/2026 and 02/12/2026 with ffmpeg 7 and Chrome on macOS. For a TikTok or Zalo Video post built from real photos (a result sheet, a waiting room, an app screen).

## Copy and look

- Put only the line the owner picked on the video. Do not add a caption per photo, a cover slide, an app slide or a template frame: the owner rejected that as an ad look. The one exception is a small download card on the last scene (the channel's QR, "scan to get the app", the web address), rendered in the build step so no video goes out without it: a video posted without it cannot get it back. The build writes one file per channel, each with its own QR (its own `utm_source`), so a re-post on another channel never carries the first channel's QR.
- One text box in the look of TikTok's own text tool: white box, bold black text, 60 px, from y 300 on a 1080x1920 frame. TikTok's top tabs reach about y 180, keep the bottom 400 px and the right 140 px clear.
- A plain photo carousel of documents was judged too flat. Motion carries it, but only a slow push in: sideways pans and back-and-forth moves were rejected as dizzying. Every scene holds still and zooms in a little.
- A story beats a set of proofs: a failed result first, the waiting, then the passed results and the final document worked better than the documents alone. Keep the scenes in the real order of the day (arrive and wait, then each test in turn): opening on a later result just for a strong first frame was rejected.
- The TikTok, Shorts and Reels copies are silent (the owner picks a sound in each app, on TikTok from the Commercial Music Library for a promotional post), the Zalo Video copy carries the music because Zalo Video has no sound library. Keep a few commercial-use tracks and pick one per video (a variable set before sourcing the shared library): one track on every video was noticed and disliked.
- When the owner asks to "hide" a word on a photo (a handwritten "failed"), cover it. Do not zoom on it or frame it.

## Masking personal data

Keep originals out of the repo. Commit a `mask.sh` that rebuilds the masked copies from a folder of originals.

- A plain `boxblur` leaves printed text readable. Pixelate first, then blur: `scale=iw/40:ih/40,scale=<w>:<h>:flags=bicubic,boxblur=12:2`.
- Soft edge: a gray mask canvas with `drawbox` white boxes, then `gblur=sigma=8`, then `lut=y=val*1.1` (without it the centre is only about 235/255 and the original shows through), then `alphamerge` and `overlay`.
- A number on a flat card: stretch a strip of the card's own background over it (`crop` a thin strip, `scale` it to the box) instead of a solid box of a guessed colour.
- A name in a screenshot: a `drawbox` in the screen's own background colour.
- A phone photo that is upside down or huge: rotate (`hflip,vflip`) and scale it to about 2000 px wide before placing boxes, so box numbers stay readable.
- Boxes are placed by eye: check every output at full size before posting.
- On a small photo (about 1300 px wide or less) a box that just fits a line of text leaves it faintly readable: the `gblur=sigma=8` edge eats a 25 px tall box. Pad each box by about 12 px on every side there.
- Bare grey boxes and blur patches looked ugly to the owner. Put an emoji sticker on each masked spot (see below), keep the blur under it so a sticker that slips still hides nothing. Keep a sticker small where it sits next to something the viewer should see (a handwritten score).
- Skip a photo where a stranger's face fills the frame or an ID card with name, birth date and number is readable at a glance, rather than masking half of it.

## Emoji stickers

- One `stickers.html` with a dict per photo of `[emoji, centre x, centre y, size, rotation]` in the photo's own pixels. Render it with headless Chrome at the photo's own size to a transparent PNG (`stickers.html?p=<name>`, `--window-size=<w>,<h> --default-background-color=00000000 --virtual-time-budget=8000`), then `overlay` it on the masked photo.
- Use Noto Color Emoji from Google Fonts (`family=Noto+Color+Emoji&display=block`): the same look on every machine, and it needs the network.
- White cut edge: four `drop-shadow(±4px 0 0 #fff)` / `(0 ±4px 0 #fff)` filters plus a soft dark one. Thinner (2 px) for stickers under 60 px.
- Several emoji in one sticker ("✨✨✨") wrap into a column inside an absolutely placed box: set `white-space: nowrap`.

## Building the video

- Push in: pre-scale to 3840 px high so `zoompan` does not jitter, `zoompan=z='1+0.08*on/<frames>':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':d=<frames>:s=1080x1920:fps=30`.
- A sheet or a screenshot: crop the part that matters, scale it to 1080 wide and place it from y 560 on a blurred, darker copy of the photo (`boxblur=40:3,eq=brightness=-0.1`). Pick the crop so the key result sits between y 1050 and 1450: under the text box and above TikTok's caption. A gentler push in (`0.06`) on the sheet, pre-scaled to twice its size.
- For a portrait source scale the blurred background by width (`scale=1080:-2`), by height it ends up narrower than 1080 and `crop` fails.
- Text overlay: render the HTML to a transparent PNG with headless Chrome (`--default-background-color=00000000 --window-size=1080,1920 --screenshot`), overlay it on the concatenated scenes.
- TikTok accepts a silent track better than none: add `anullsrc=r=44100:cl=stereo` with `-shortest`.
- Length: about 15 s for 11 scenes worked. Sheets the viewer must read get about 2 s, mood photos 0.7 to 1 s, the last photo 2 s.
- Keep every version under review (`make_video_v2.sh`, `..._v2.mp4`) and give the owner local paths. Delete the unused versions only after the owner approves one.

## Remaking a trend clip with the owner's own photos (checked 30/12/2026)

- When the owner names a trend, reuse its real clip and only replace the words on it. Then copy the trend's own photo effects for the second half: a plain push in was rejected as "normal transitions, not like the sample". This overrides the slow push in rule above for trend posts only.
- Read the effects frame by frame before coding (`ffmpeg -vf "select='between(n,a,b)',tile"`). The one studied used a whip with split red and blue channels between photos, a flash with slanted blur on each beat, a slight sway, a cold look, a vignette and dust.
- Cut on the trend's beats and keep its frame count, so its sound still lines up.
- Ending: a QR on the last scene looked odd to the owner (the viewer holds the phone that shows it). They chose one line with the app name in quotes, so it can be searched in a store, and the web address below. Give it about 2 s of readable time.
- Build three files: with the trend's sound, silent, and with only the voices (for example the laughs) as the fallback when the music gets muted. Demucs (`--two-stems=vocals`) splits them.
- The trend's clip and music stay copyrighted, and a remake does not change that. Tell the owner before posting and keep the downloaded clip out of git.

## Maker post images (checked 02/12/2026)

For a "I built this app" post on a text-first network (Threads), images with no text worked better than captioned store shots: one real photo of the result (masked), then app captures in a phone frame on a light background, 1080x1350 each. One small HTML page renders a frame per capture (`?src=<capture>`, a Dynamic Island only on portrait captures) with the same headless Chrome screenshot as the stickers. When the app is already released, do not copy a sample's pre-launch lines ("still polishing", "sneak peek"): the owner rejected that tone.

## Photo library

- Keep every photo the owner sends in one shared folder: `raw/` gitignored (originals with personal data), `masked/` committed, one `mask.sh` with a block per photo, one `stickers.html`. Each video folder then only lists its scenes and sources a shared `video_lib.sh` (stickers, push in, sheet, text box, TikTok and Zalo outputs).
- After moving scripts into a shared library, check the approved video did not change: compare raw frames of the unchanged scenes (`ffmpeg -ss <t> -i old.mp4 -frames:v 1 -f rawvideo -pix_fmt gray - | md5`) with the new build.
- A 4:3 landscape photo in a 9:16 frame keeps only its centre third with the push in. A wide shot (2:1 or wider) or a photo whose key part is high up (a projected slide) goes in as a sheet on a blurred copy from y 560, so the text box does not cover it.

## TikTok photo slides on phone and iPad (checked on devices 18/12/2026)

- A 1080x1920 photo slide is filled to the width on an iPad (3:4 screen), so about 240 px at the top and 240 px at the bottom are cut: only about y 240 to 1680 shows. On top of that the iPad search bar covers to about y 320, the slide counter ("2 / 29") sits at the top right around y 345, and the caption box covers the bottom left from about y 1345.
- On a phone the caption starts around y 1390 and the like, comment and share buttons cover the right 130 px from about y 850.
- Phone feed, seen on one device on 2026-12-20 (1080x1920 photo carousel, one-line caption plus a music line): the slide fills the screen down to the tab bar, and a short caption sits at about y 1850 to 1920, right on top of a bottom brand strip, so the web address there was unreadable. Put the web address next to the app name higher up and leave the bottom strip out of TikTok slides. The avatar and buttons started around y 1020 on the right from about x 940. With a short caption, y 1400 to 1800 stays visible, so content placed for the y 1390 rule left an empty band: a cover or a picture slide can sit lower. Longer captions start higher, not measured
- So a slide read on both keeps text between about y 380 and 1340, clear of the right 130 px below y 850. Content set only for the phone (from y 190) loses its top lines under the iPad search bar.
- Long lists in slides: viewers search by their own item (the school, the shop), so put one item per line, not a comma run. Keep a group (one day, one category) on one slide and move it whole to the next slide when it does not fit, split it only when it is taller than a slide. Small groups then leave half-empty slides: watch the slide count (TikTok photo posts take about 35, not verified).
