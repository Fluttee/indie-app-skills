---
name: video-frames-per-item
description: Cut one still picture per item (lesson, situation, question) from a long compilation video with ffmpeg scene detection, map segments to item ids, crop overlays, and keep it reproducible. Use when an app needs N pictures and the source is one video holding N clips back to back.
---

# One picture per item from a compilation video

Verified 2026-11-30 with ffmpeg 7 and yt-dlp 2026.11.23 on macOS.

## Steps

1. **Get the video** at 720p or better (`yt-dlp -J <url>` lists formats; `-f <id>` picks one). Do not commit it; record the URL and format id in a README.
2. **Find the cuts** on a downscaled copy (fast, about 1 min per hour of video):
   ```sh
   ffmpeg -i video.mp4 -an -vf "scale=160:-1,select='gt(scene,0.35)',showinfo" -f null - 2>&1 \
     | rg -o "pts_time:[0-9.]+" | cut -d: -f2 > cuts.txt
   ```
   Hard cuts often come as 2 to 3 hits within a second. Merge hits closer than about 2.5 s and start each segment at the last hit of a cluster.
3. **Check the count and the odd lengths.** Print segments much shorter or longer than the median. Short ones are usually not items: a countdown, a title card, an intro. Long ones may hold two items with a fade between them. A single extra segment shifts every later id by one, so find each such spot and record the offset.
4. **Look before trusting the index.** Make labelled contact sheets (4 frames per segment at 30/50/70/90 %, 10 segments per sheet) with `magick montage -label ... -font <ttf path>`. Pass the font path explicitly, otherwise montage can fail with a font error. Compare each segment against the item text, not only the number: an official list can be renumbered or rewritten relative to the video, and then index matching gives wrong pictures.
5. **Keep a map file** (`frames.json`: id, segment, start, end, `at` second). Default `at` to about 60 % of the segment and override per item where the subject shows best.
6. **Crop overlays.** Re-uploads often carry a channel mark or captions along one edge. Crop a fixed box that avoids them (for example `crop=1138:640:71:80` on 1280x720 keeps 16:9 and drops the top 80 px). Then scale to the app width and encode WebP: `-vf "<crop>,scale=800:-2" -c:v libwebp -quality 72` gives about 25 KB a picture.
7. **Data stays honest.** Have the data build fill the picture path only when the file exists, so items without a match keep the placeholder instead of a wrong picture.
8. Review all output pictures on one or two sheets before shipping, then spot check in the app.

## Gotchas

- `select` + `showinfo` prints the times on stderr, so add `2>&1` before the pipe.
- Seek with `-ss` before `-i` for speed; it is frame accurate enough for stills.
- A re-upload by a third party adds its own marks and timing (countdowns, slow motion). Prefer the official source when one is reachable.
- Not verified: whether `scene` 0.35 holds for sources with fades or dissolves. Tune it if the count is far from N.
