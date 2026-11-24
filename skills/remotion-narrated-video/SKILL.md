---
name: remotion-narrated-video
description: Build a narrated explainer video in code with Remotion, a local TTS model and ffmpeg. Covers syncing scenes to narration, loudness normalization to -14 LUFS and automatic QA (black frames, frozen picture, true peak). Use when generating YouTube-style videos from a script without manual editing.
---

# Narrated video with Remotion + local TTS + ffmpeg

Verified 2026-11-21 on Apple M1 16 GB, macOS, Remotion 4.0.545, kokoro-onnx 0.6.1 (Kokoro v1.0), ffmpeg 8.0.1.

## Pipeline shape
1. **Script as data**: one JSON file with segments `{id, scene, tts, caption, pauseAfter}`. `tts` spells numbers for the voice ("twelve hundred"), `caption` keeps digits for the screen and SRT.
2. **TTS per segment**, not per whole script. Trim leading and trailing silence of each clip, then add pauses from the JSON. This gives exact timings without a speech-to-text pass (no Whisper download needed).
3. **Timeline from sample counts**: advance the cursor by the exact number of samples written (lead-in rounded once, each clip, each pause rounded). Floats summed from durations drift.
4. **Remotion reads the timeline in `calculateMetadata`** via `fetch(staticFile('timeline.json'))`, and the render uses `--public-dir=<video folder>`. One Remotion project can then render many videos, each with its own folder of audio and data.
5. **Scenes**: group consecutive segments with the same `scene` key. A scene runs until the next scene starts, so pauses never show a blank frame. Inside a scene, time each animation to its segment's local start frame.
6. **Look up segments by id and throw if missing**. A silent fallback (for example to the first segment) makes an edited script sync animations to the wrong line without any error.

## Gotchas
- **Frozen picture**: code-drawn scenes often sit still for 2 seconds or more while the narrator talks. A slow push-in (scale 1.0 to about 1.035 over the scene) on every scene removed all `freezedetect` hits.
- **Sequence keys**: key scenes by name plus start frame, since a scene name can repeat.
- **SVG ids**: `useId()` on React 19.2 returns ids like `_r_0_`, which are safe inside `url(#...)`. Strip `:` if an older React returns `:r0:`.
- **Determinism**: no `Math.random`, `Date` or state in components. Drive every motion from `useCurrentFrame()`.
- **Fonts**: `@remotion/google-fonts/<Family>` with `loadFont('normal', {weights, subsets})` works in renders. Fonts are OFL.
- **US map**: the `us-atlas` package `states-albers-10m.json` is pre-projected (975x610). Draw it with `geoPath()` and no projection.
- **Ambience bed**: synthesized brown noise from ffmpeg (`anoisesrc=color=brown`, lowpass about 500 Hz, slow tremolo) needs no license. Set `loop` on the `<Audio>` so a longer script never goes silent.
- **zsh loops**: `for p in "a 1" "b 2"; do set -- $p` does not split in zsh. Use `for id f in a 1 b 2; do ...; done`.
- **Speed (M1)**: Kokoro took about 35 to 100 s for 62 s of speech. Remotion took about 2.5 min for 62 s of 1080p30 with SVG scenes. An 8.5-minute video took about 6 min (checked 2026-11-22), so long videos scale better than linear.
- **Checking scenes fast**: `npx remotion still <entry>` re-bundles on every call. Bundle once with `npx remotion bundle <entry> --public-dir=<dir> --out-dir=<bundle>`, then call `npx remotion still <bundle> <CompId> out.jpg --frame=N` per scene. Tile the stills with `ffmpeg -framerate 1 -i %02d.jpg -vf "scale=960:-1,tile=2x4" sheet.jpg` to review many scenes in one image. Re-bundle after every code change.
- **Layout checks that stills caught (2026-11-22)**: labels on a timeline overlapping when two events sit close together, wide art spilling past the frame edge, a banner hiding a grid unless the grid fades to about 15% opacity, and fast cycloid trails merging into a solid band (slow the angular speed).
- **Disk**: Remotion `node_modules` with its headless Chrome is about 1 GB. The Kokoro model is about 340 MB.

## Loudness and QA (ffmpeg only)
- Run two-pass `loudnorm` with `I=-14:TP=-1:LRA=11`. Pass 2 uses the measured values with `linear=true`, copies the video stream and encodes AAC 192k.
- Parse the measurement with a regex for the JSON block that contains `"input_i"`, not the last brace in the log. Abort if `input_i` is `-inf` (silent audio).
- Run QA on the final file in one decode: `blackdetect=d=0.5:pix_th=0.05,freezedetect=n=0.001:d=2` plus `ebur128=peak=true`.
  - In the ebur128 summary, the last `I:` value is integrated loudness and the last `Peak:` value is true peak.
  - Fail when loudness is more than 1 LU off target, or true peak is above -0.5 dBFS (AAC can overshoot).
  - Fail on any black segment that is not entirely inside the first or last second.

## Pre-upload review (checked 2026-11-22)
- **Narration check with Whisper**: transcribe the narration and diff each segment against its caption to catch TTS misreads. `faster-whisper==1.1.1` with model `small.en`, `compute_type="int8"` on CPU took a few minutes for 8.5 min of audio.
  - Its PyAV decoder failed with `open() got an unexpected keyword argument 'metadata_errors'` (newer PyAV), and pinning `av<15` tried to build from source. Fix: decode with `ffmpeg -ac 1 -ar 16000 -f f32le -` and pass the numpy float32 array to `model.transcribe()`.
  - Expect noise in the diff: numbers as words ("one" vs "1"), "mph" read as "miles per hour", and the first word of a segment falling just outside its time window. Real misreads stand out against that.
- **Scene sweep**: grab 3 frames per scene (start + 0.9 s, middle, end - 0.9 s) from the final MP4 and tile them 3x3. That caught labels sitting on artwork, labels outside a panel, a fact line breaking at a hyphen, and a funnel that grew from mid-air instead of from the ground.
- **YouTube chapters**: the first chapter must be 0:00 and every chapter must last at least 10 s, or YouTube drops all chapters (YouTube Help rule, not re-tested here). Short section headers (2 to 3 s) must merge into the next chapter, and very short items must merge with a neighbor. Compute chapter times from the timeline and flag anything under 10 s.
- **Thumbnails**: render them as Remotion `<Still>` compositions (1280x720) that reuse the video's components, so style matches and the inputs stay in code. Use a brighter sky than the video backdrop so the image does not sink into YouTube's dark UI. Check readability at about 168x94 (phone list size). Make 3 variants for Test & Compare.

## Licensing notes (checked 2026-11-21)
- Remotion is free for individuals and companies of up to 3 people. Larger teams need a company license.
- Kokoro-82M weights are Apache-2.0 and kokoro-onnx code is MIT, so commercial use is allowed.
- Not verified: the provenance of individual Kokoro voices.
