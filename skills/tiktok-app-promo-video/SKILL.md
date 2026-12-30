---
name: tiktok-app-promo-video
description: How small app makers get organic views on TikTok with a redrawn-screen promo video (a "desk POV" motion video of their app on a computer and a phone), and how to read a reference channel's numbers before copying its style. Covers format, length, the first second, headline and caption text, music, colour per section, the ending, post text, and getting a public TikTok video's stats and frames without downloading it. Use when planning or reviewing a TikTok or Reels promo for an app, or when the owner says "học style kênh này", "làm video giống kênh tiktok này".
---

# TikTok promo video for an app

Learned on 2026-12-30 from one Vietnamese desktop-utility channel (8 videos, 15.8K to 120K views
each, from an account with about 300 followers). One channel is a small sample: treat these as
patterns to test, not rules. The video is built with the Remotion setup in `remotion-narrated-video`.

## Copy one reference video per video (owner decision, 2026-12-30)
Pick one of the reference channel's videos for each of your videos and copy its structure: its
opening, text layers, colours, pace and ending. Do not merge the strongest bits of several videos
into one template and apply it to every video: the channel itself varies these per video, and a
mixed template drifts from every model at once. Keep a table in the repo of which reference video
each of your videos copies.
- **Keep the reference's intro.** Viewers do not know the app yet: an opening that shows the logo,
  the name and what it handles tells them. A cold open on the product (from another reference video)
  was rejected for this reason (owner, 2026-12-30). Extras from other videos (headlines, colours,
  stores at the end) go in only when the owner asks, on top of the base video's structure.

## What the channel's videos had in common
- **Redraw the screens in code**, do not record them: a monitor or laptop plus a real-looking phone,
  a clean UI, the camera zooming to where the action is. Keep one look across all videos.
- **Landscape 16:9 at 50 to 105 s did well.** Their only short square video (34 s) had the lowest
  likes per view (1% against 4 to 8%). Do not assume TikTok needs 9:16 or under 30 s.
- **Music in every video.** None was silent. Either bake a licensed or self-made track in, or
  post silent and pick a sound in the TikTok app (trending sounds can only be added there).
- **Short sentences with a full stop**, one at a time.

## What differed per video (so copy it from the one you follow)
- **Opening**: the best video (120K) opened with its logo blurring in, then the logo beside a
  rolling list of features. Another (71K) opened on the product, then a problem in big words
  ("You left your desk." / "Your PC still needs you."). Others opened on a one-line situation or
  on "Introducing" plus the logo.
- **Text**: the best video used only a small pill caption at the bottom and one spaced-out title.
  The 71K one added big bold headlines typed in word by word at the top left.
- **Colour**: the 71K one changed the background per feature; the best one stayed light.
- **Ending**: logo, one device and a caption, or a row of app screens with a store line and QR.
- **Post text**: start with "POV:" or the situation, then 2 or 3 hashtags (platform, category, brand).
- "POV: your computer has X" (wanting the setup) beat a practical how-to story. Saves ran at about
  a quarter of likes on the best video: useful tools get saved.

## Reading a reference channel (checked 2026-12-30, TikTok web, signed out)
- Stats, length, frame size, sound and post text: open each video page in a browser and read
  `__UNIVERSAL_DATA_FOR_REHYDRATION__` -> `__DEFAULT_SCOPE__['webapp.video-detail'].itemInfo.itemStruct`
  (`stats`, `video.duration`, `video.width/height`, `music`, `desc`, `createTime`).
  `fetch()` of the same URL from the page returned no item; a real navigation did.
- Refetching the signed `/api/post/item_list/` URL from the page returned an empty body.
- Frames without downloading: pause the page's `<video>`, set `currentTime`, then take a zoomed
  screenshot of its rect. Screenshot coordinates can be scaled from CSS pixels: convert the rect
  by the screenshot frame size before zooming.
- `music.original: true` with a `tt2dsp` song mapping means a commercial song was baked into the
  upload, not silence.
- Comments need a signed-in session: not read. Newer videos have had less time: compare with care.
- Do not download or reuse their footage, music or assets; copy the pattern, not the work.
