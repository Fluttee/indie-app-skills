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

## Landing page

- A CSP with `default-src 'none'` blocks `<video>` until `media-src 'self'` is added. The poster falls under `img-src`.
- Use `<video muted loop playsinline controls poster preload="metadata">` with no `autoplay` attribute. A small deferred script plays it with an `IntersectionObserver` when `prefers-reduced-motion: no-preference` matches, and pauses it off screen. With no script, visitors get the poster and controls.
- In a CSS grid, give the column `minmax(0, 1fr)` so a `<video width="1920">` cannot widen the track.

Not verified yet: the iOS side (a simulator or `xcrun devicectl` capture), Windows window capture, and Xiaomi or Pixel pop-up settings.
