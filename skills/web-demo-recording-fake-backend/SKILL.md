---
name: web-demo-recording-fake-backend
description: Record a sharp demo video of a web app on made-up data, with no real backend, account or key - Playwright routes the app's API calls to fixtures in the script, the DevTools screencast captures 2x frames, and the system ffmpeg joins them into an MP4 plus a poster still. Use when asked for a demo video or GIF of a web tool (dashboard, scanner, SaaS page) that should show good and bad cases with fake data, or when Playwright's recordVideo asks to download its own ffmpeg.
---

# Web demo recording on a fake backend

Checked 2026-11-30: macOS 26, Node 22, `playwright-core` 1.65 driving the installed Google Chrome (`channel: "chrome"`), Homebrew ffmpeg, a Vite + React app in dev mode.

## Setup

- `playwright-core` only (a dev dependency), no browser download: `chromium.launch({ channel: "chrome" })` uses the installed Chrome.
- Fake the backend with `context.route("https://*.<api-host>/**", handler)`: look up `METHOD path` in a fixtures object, `route.fulfill({ status, headers, body })`. Unknown paths answer the way the real API answers a miss, so the app's error paths stay realistic.
- Drop every other non-local request with an abort route, so nothing leaves the machine and `waitForLoadState("networkidle")` cannot hang on a third-party script.
- A random delay per fixture response (tens to hundreds of ms) keeps the "Loading" state visible on camera.
- Show two cases back to back (a bad project, then a good one) with a caption pill injected into the page (`position: fixed`, bottom center). Say "made-up data" in the caption.

## CORS on fulfilled responses

- The page reads fulfilled responses under normal CORS rules: set `Access-Control-Allow-Origin: *` and `Access-Control-Expose-Headers` for any header the app reads (for example `Content-Range`).
- `Access-Control-Allow-Headers: *` does not cover `Authorization` (Fetch spec). List the headers the app sends. Answer `OPTIONS` with 204 and the same headers. Not verified: whether Chrome's preflight even reaches the route handler; listing them works either way.

## Recording

- `recordVideo` needs Playwright's own ffmpeg (`npx playwright install ffmpeg`) and its VP8 output is soft. Instead:
  1. `context.newCDPSession(page)`, `Page.startScreencast` with `format: "jpeg"`, `quality: 92`, `maxWidth/maxHeight` at 2x the viewport, and `deviceScaleFactor: 2` on the context.
  2. On each `Page.screencastFrame`, keep `data` and `metadata.timestamp` (wall-clock seconds, same unit as `Date.now()/1000`) and send `Page.screencastFrameAck`.
  3. Frames arrive only when the page changes. Write them as JPEGs and an ffmpeg concat list with `duration <next.at - this.at>` per frame, then repeat the last file line (concat ignores the last duration otherwise).
  4. `ffmpeg -f concat -safe 0 -i frames.txt -vf "fps=30,scale=W:H:flags=lanczos,format=yuv420p" -c:v libx264 -crf 28 -preset slow -movflags +faststart out.mp4`.
- Poster: `page.screenshot()` at the moment worth showing (it lands in the video too).
- Wrap the run in `try/finally { browser.close() }` and fail clearly when no frame arrived.

## Sizes that worked

- Viewport 960x600 at 2x, output 1280x800: a 720 px wide app column fills the frame; a 1280 px viewport left wide empty margins.
- A 31 s text-heavy take with smooth scrolling: about 1.8 MB at CRF 28.
- Smooth scroll: a `requestAnimationFrame` loop with an ease-in-out curve inside `page.evaluate`. `scrollIntoView({ behavior: "smooth" })` gives no control over speed.

## Keep it reproducible

Commit the script (fixtures included) and a README with the exact commands next to it; git-ignore the output folder and copy the outputs where they are used, with the copy command written down there.
