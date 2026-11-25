---
name: multi-device-demo-recording
description: Record a real demo video of an app that works across a phone and a desktop (sync, handoff, notifications) with no hands on either device - Android through adb, the Mac app's window through screencapture - then cut it side by side with ffmpeg into an MP4 for a landing page and a GIF for a GitHub README. Use when asked for a demo, GIF or video of an app on Android plus macOS.
---

# Multi-device demo recording

Checked 2026-11-22: macOS 26 (Darwin 25), Samsung Galaxy A22 on Android 13 / One UI, Homebrew ffmpeg with `drawtext`, a Flutter macOS app.

## What works without touching the devices

- **Android screen:** `adb shell screenrecord --bit-rate 12000000 --time-limit <s> /sdcard/take.mp4`, then `adb pull`. Drive it with `adb shell input tap x y`, `input text 'a%sb'` (`%s` is a space) and `am start`. Read what is on screen with `uiautomator dump` instead of screenshots.
- **One Mac window as a still:** `screencapture -x -o -l <windowID> out.png`. It captures only that window, even when it is covered. Get the id from `CGWindowListCopyWindowInfo` in a small Swift script (`swift file.swift`).
- **One Mac window as video:** `screencapture -x -v -V <s> -R x,y,w,h out.mov` records a screen rect at 60 fps, Retina size. The rect is in global points, so another window over it is recorded too.
- **A copy on the Mac:** `printf '%s' 'text' | pbcopy` triggers an app that watches the clipboard. It overwrites the user's clipboard: save it first with `pbpaste`, and tell them.

## Gotchas

- **A covered Flutter macOS window stops drawing.** `-l` still returns a stale frame. Bring the app forward for the take (`osascript -e 'tell application "System Events" to set frontmost of (first process whose unix id is <pid>) to true'`), then give the focus back to the app the user was in.
- **Samsung shows a small pill, not the heads-up with its buttons.** One UI's default "Brief" pop-up style hides notification actions. `adb shell settings put system edge_lighting 0` switches to "Detailed" (heads-up with action buttons), `1` puts Brief back. It applies at once.
- **SystemUI demo mode is ignored on Samsung.** `com.android.systemui.demo` broadcasts did nothing on One UI. Clear the notifications instead (the shade's Clear button, through `cmd statusbar expand-notifications` plus a tap) so the status bar has no icons.
- **The app's language:** `adb shell cmd locale set-app-locales <pkg> --locales en-US` (Android 13+), and `--locales ''` to undo it. System toasts, such as Samsung's "copied" toast, stay in the system language.
- **Taps:** `adb shell settings put system show_touches 1` shows them in the video. Put it back to 0 afterwards.
- **Tap targets in a heads-up:** measure them on a full-size screenshot. Scaled or stacked previews make it easy to get y wrong, and the tap then lands on the home screen.
- **A delete on one device may not delete on the other.** Dry runs leave items in the desktop list. Add more sample items after them, so the cut can crop them out, or use new texts for each take.

## Privacy pass before using a take

- Use a test account, `example.com` links and `email@example.com`
- Device names often hold the owner's name ("<Name>'s MacBook Pro"). Rename them for the take and put the system name back
- Leave out home screen widgets that show a location, recent apps, notification shades with other apps, and the user's other windows
- Read frames from both takes (a contact sheet: `ffmpeg -i take.mp4 -vf "fps=2,scale=150:-1,tile=12x3" -frames:v 1 sheet.png`) before publishing

## Cutting

- Align the takes on events: `ffmpeg -i take -vf "crop=...,select='gt(scene,0.02)',showinfo" -f null -` prints the times a region changes. Shift the later take with `tpad=start_duration=<s>:start_mode=clone`.
- Side by side on a 1920x1080 `color=` canvas with `overlay`, captions with `drawtext` and `enable='between(t,a,b)'`. Use H.264 with `-pix_fmt yuv420p -movflags +faststart -an` for the web.
- GIF: `fps=12,scale=960:-2,split[a][b];[a]palettegen=max_colors=128:stats_mode=diff[p];[b][p]paletteuse=dither=bayer:bayer_scale=4:diff_mode=rectangle`. A 17 s UI clip came out under 1 MB, and the MP4 under 700 KB.
- Keep the raw takes, the cut script and a README with the commands in the repo next to the output.
- **Make the phone readable before anything else.** A full-height phone (about 2400 px) shrunk to a 1080 canvas makes its text unreadable, worse in the README GIF at 960 wide. Crop the take to the part that matters (the notification, the list, the sheet), drop the keyboard and the bottom system toast, and give the phone most of the canvas height. Crop the desktop window to its toolbar and first rows the same way. This fixes most legibility complaints without a new take.
- **A loud wallpaper:** `hue=s=0.3:enable='lt(t,<s>)'` desaturates the phone only while the home screen shows, so the app's own colors stay.
- Pick the poster at the moment the phone shows the result (the notification), not frame 0.
- Center the caption over the desktop side, `x=(margin+W_mac/2-text_w/2)`, so it never sits on the phone.

## Landing page

- A CSP with `default-src 'none'` blocks `<video>` until `media-src 'self'` is added. The poster falls under `img-src`.
- Use `<video muted loop playsinline controls poster preload="metadata">` with no `autoplay` attribute. A small deferred script plays it with an `IntersectionObserver` when `prefers-reduced-motion: no-preference` matches, and pauses it off screen. With no script, visitors get the poster and controls.
- A silent demo needs only play/pause: the script removes `controls` and shows one `<button>` (hidden in the HTML) with an `aria-label` that follows the state. Clicking the video toggles too. Autoplay over 5 s needs a way to pause it (WCAG 2.2.2), so do not drop the button.
- In the observer, test `entries.at(-1).intersectionRatio >= threshold`, not `isIntersecting`: that is true at the first visible pixel, so the video would start at 1% on screen.
- Make a visitor's pause stick: flag the pauses the observer makes, and treat every other `pause` event (the button, media keys, the OS) as "do not resume on scroll".
- Show the button only on hover with a mouse: under `@media (hover: hover)` give it `opacity: 0` and `opacity: 1` on `<player>:hover` and `:focus-visible`, so a keyboard user still sees it. Under `@media (hover: none)` (touch screens) keep it, faded (`opacity: 0.6`), since there is no hover to bring it back. Checked 2026-11-25 in Chrome through Playwright, mouse, Tab and touch emulation.
- Cloudflare Workers static assets answered a `Range: bytes=0-99` request with `200` and the whole file, both on a custom domain and in `wrangler dev` (2026-11-25). Safari in the iOS Simulator still played a 2 MB `-movflags +faststart` MP4 from it. Not checked on a real iPhone or with a large file.

### Video in a PhotoSwipe lightbox (PhotoSwipe 5.4.4, checked 2026-11-25 in Chrome)

For a tap on the video (and the screenshots next to it) that opens them big, one slide per card.

- The video is an `html` slide. Build it with attributes, not properties: `muted` as a property is not written into `outerHTML`, so the copy would not autoplay. `setAttribute` for `muted`, `loop`, `playsinline` and `controls`.
- Do not call `play()` in `contentActivate`: PhotoSwipe moves the element while opening and the move pauses it. Play the current slide's video on `openingAnimationEnd` and on `change`, and pause the one you left.
- Start it where the inline video was: set `currentTime` once, after `loadedmetadata` if `readyState` is 0.
- Native controls inside the slide: a drag on the seek bar swipes to the next slide. Cancel PhotoSwipe's gesture there with `pswp.on('pointerDown', e => ...)` and `e.preventDefault()` when the pointer is in the bottom 64 px of the video. The rest of the video still swipes. A click on an html slide fires no `bgClickAction`, so it does not close.
- Pause the inline video while the lightbox is open (as an observer pause, so it is not taken as the visitor's) and resume on `destroy` only if it was wanted and is on screen. PhotoSwipe scrolls the page back on close.
- Load PhotoSwipe on the first tap, guard against a second tap while it loads (two lightboxes stack), and let Ctrl, Cmd and Shift clicks through for a new tab. Wrap each screenshot in `<a href="<image>">` so it opens with no script and by keyboard.
- Respect `prefers-reduced-motion` in the lightbox too: show the video with its controls but do not start it.
- A focus ring over a video: white outline plus a dark halo (`box-shadow`), not the theme accent, which can match the dark frame.
- In a CSS grid, give the column `minmax(0, 1fr)` so a `<video width="1920">` cannot widen the track.
- Put the video right under the hero text. A decorative animation of the same idea above it pushes the real demo below the first screen; drop the animation.
- Make the whole download chip the link (`<a>` wrapping icon, name and action), not only the small text. At phone width lay the chips out as a two-column grid with `minmax(0, 1fr)`, so they do not stack raggedly.

## Recording a web page for a 9:16 video (verified 2026-11-25, Playwright 1.65 with the system Chrome)

- `uv run --with playwright <script>.py` with `chromium.launch(channel='chrome')` uses the installed Chrome, no browser download.
- Viewport 432x768 CSS px at `device_scale_factor=2.5` gives 1080x1920 frames.
- Set the scroll yourself for each frame (`window.scrollTo` with an ease curve), take a screenshot, and give each frame 1/30 s in an ffmpeg concat list (`file`, `duration` lines, the last file repeated). The scroll is smooth however slow the screenshots are.
- For a real-time part (a tap and its feedback animation), take screenshots in a loop and give each one its measured time.
- Add `html { scroll-behavior: auto !important; }` first, or `scrollTo` animates by itself. Scroll down and back once before the first frame so lazy images are loaded.
- Serve the built site from a local port (Python `http.server` on port 0 in a thread) rather than the live site, so analytics and ads do not load.
- Place the page so the caption band of the video does not cover what the take shows (for example scroll the form to the top of the frame).

Not verified yet: the iOS side (a simulator or `xcrun devicectl` capture), Windows window capture, and Xiaomi or Pixel pop-up settings.

## App screen in a card on a light page (verified 2026-11-25, ffmpeg 8.0.1, headless Chrome)

A layout for a 9:16 feature video that does not look like the usual full-bleed screen with text on top: a light page, the title at the top, the app screen in a rounded card under it.

- Render the page as a PNG with a see-through hole where the screen goes. In HTML, one absolutely placed box with `border-radius` and `box-shadow: 0 0 0 10px #fff, 0 34px 80px 10px rgba(0,0,0,.25), 0 0 0 4000px <page colour>` paints the white rim, the drop shadow and the whole page around it, and the hole stays transparent. Screenshot with `--default-background-color=00000000`.
- Render the title as a second transparent PNG so it can slide in on its own.
- In ffmpeg: scale and crop the screen to the hole size, `pad=1080:1920:<x>:<y>:color=<page colour>`, overlay the page PNG, then the title PNG. The rounded corners come from the page PNG, no mask needed.
- An upright phone screen: 900 px wide, running past the bottom edge so its lower corners are out of the frame, and crop off the status bar. A screen the app draws sideways: show it whole, about 1000 px wide (only about 490 px tall), so nothing is cut.

### A 16:9 copy for a normal YouTube upload (verified 2026-11-25)

YouTube files a vertical or square video of 3 minutes or less as a Short (its rule since October 2024, from YouTube's help pages, not tested here). For a regular video, rebuild the same scenes at 1920x1080 rather than padding the 9:16 file with bars.

- Make the frame size a setting of the build, not a constant: the screenshot window size, the `pad` canvas and the hole maths all read it. Rebuild the 9:16 plan to a new file name afterwards and compare frames (`psnr` on a few PNGs gives `inf` when identical), so the portrait video does not change.
- Upright screen: a card about 680 px wide on the right, from about 90 px down past the bottom edge. Title and subtitle in the left column, vertically centred, with a gap of about 100 px to the card.
- A sideways screen does not fit beside a side title (about 900x440 px): put a one-line title on top and the screen about 1460 px wide under it (about 710 px tall). Move the brand to the top right for those scenes.
- The CSS that sizes the page for 9:16 usually fixes `width` too: override both `width` and `height`, or the rim and shadow are cut at the old width.
- Check decorations from the 9:16 layout: a corner circle that sat above the screen in 9:16 overlapped the card in 16:9 (move it to a free corner).
- End page: logo, title and site on the left, the QR on the right.
- The silent audio track stays. Music is added in YouTube Studio (Editor, Audio) from the Audio Library, filtered by "Attribution not required". Not checked yet: whether a track added there passes Content ID with no claim.
