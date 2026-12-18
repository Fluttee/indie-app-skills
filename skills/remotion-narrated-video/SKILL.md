---
name: remotion-narrated-video
description: Build a narrated explainer video, or a silent multi-format UI demo, in code with Remotion, a local TTS model and ffmpeg. Covers silent product demos in 16:9, 9:16 and 1:1 from one scene tree (PNG frames, seamless cuts, SVG key symbols), syncing scenes to narration, loudness normalization to -14 LUFS and automatic QA (black frames, frozen picture, true peak), Remotion package versions and lesser-known APIs, sound effects under narration, map math for true-size comparisons, and YouTube limits. Use when generating YouTube-style videos from a script, or a product demo video, without manual editing.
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
- **ffmpeg `bandpass` width is a Q factor by default** (`width_type` defaults to `q`, checked 2026-11-24 on ffmpeg 8.0.1). `bandpass=f=1500:w=2500` without `t=h` is a band so narrow that pink noise turns into a whistle at 1500 Hz, and a viewer heard every transition whoosh as a flute. Pass `t=h` whenever `w` is meant in Hz. Check each synthesized effect with `showspectrumpic`: one bright horizontal line means a tone, not noise.
- **zsh loops**: `for p in "a 1" "b 2"; do set -- $p` does not split in zsh. Use `for id f in a 1 b 2; do ...; done`.
- **Speed (M1)**: Kokoro took about 35 to 100 s for 62 s of speech. Remotion took about 2.5 min for 62 s of 1080p30 with SVG scenes. An 8.5-minute video took about 6 min (checked 2026-11-22), so long videos scale better than linear.
- **Checking scenes fast**: `npx remotion still <entry>` re-bundles on every call. Bundle once with `npx remotion bundle <entry> --public-dir=<dir> --out-dir=<bundle>`, then call `npx remotion still <bundle> <CompId> out.jpg --frame=N` per scene. Tile the stills with `ffmpeg -framerate 1 -i %02d.jpg -vf "scale=960:-1,tile=2x4" sheet.jpg` to review many scenes in one image. Re-bundle after every code change.
- **Layout checks that stills caught (2026-11-22)**: labels on a timeline overlapping when two events sit close together, wide art spilling past the frame edge, a banner hiding a grid unless the grid fades to about 15% opacity, and fast cycloid trails merging into a solid band (slow the angular speed).
- **Disk**: Remotion `node_modules` with its headless Chrome is about 1 GB. The Kokoro model is about 340 MB.

## Loudness and QA (ffmpeg only)
- Run two-pass `loudnorm` with `I=-14:TP=-1.5:LRA=11`. Pass 2 uses the measured values with `linear=true`, copies the video stream and encodes AAC at 320k.
  - **ffmpeg's native AAC encoder overshoots true peak at 192k** (checked 2026-11-28, ffmpeg 8.0.1, a 7.5 min narration mix): a float mix at -1.5 dBTP measured -0.1 dBTP after AAC 192k, failing a -0.5 limit. The same mix as s16 input gave -1.3. At 320k it measured -1.4. Target -1.5 and encode at 320k rather than tightening TP further.
- Parse the measurement with a regex for the JSON block that contains `"input_i"`, not the last brace in the log. Abort if `input_i` is `-inf` (silent audio).
- Run QA on the final file in one decode: `blackdetect=d=0.5:pix_th=0.05,freezedetect=n=0.001:d=2` plus `ebur128=peak=true`.
  - In the ebur128 summary, the last `I:` value is integrated loudness and the last `Peak:` value is true peak.
  - Fail when loudness is more than 1 LU off target, or true peak is above -0.5 dBFS (AAC can overshoot).
  - Fail on any black segment that is not entirely inside the first or last second.

## Small fixes without a full re-render (checked 2026-11-28, Remotion 4.0.545, kokoro-onnx 0.6.1)
A one-line script fix (a corrected number) should not cost a full TTS run and a full render.
- **Cache TTS per segment.** Kokoro output is deterministic: a re-run gave byte-identical wavs. Keep a `cache.json` next to the clips with a sha256 of each segment's `tts`, voice, speed, language and the model files' name and size. Reuse a clip when its key matches and the wav exists; rebuild the narration, timeline and captions from all clips every run (pauses stay outside the cache). One changed line on a 7.5 min script took 3.7 s instead of 663 s, with output identical to a full run.
  - Drop a segment's old key from `cache.json` on disk before overwriting its wav, and delete `cache.json` on a no-cache run, so a crash mid-run can never pair new audio with an old key.
- **Re-render only the changed scenes.** After each full render, save a snapshot of the timeline (and a hash of the narration wav) next to the raw MP4. Next time, group both timelines into scene blocks with the same frame math as the composition (JS `Math.round` rounds halves up, unlike Python's `round()`; first block from 0, last to `ceil(total * fps)`).
  - Match unchanged blocks from the start and from the end. Allow 1 frame of difference per mark: a line that gets shorter moves later lines by a time that is rarely whole frames, so later marks shift by N or N+1 frames. Use one shift for the whole tail and pad or trim its last frame (`tpad=stop_mode=clone`).
  - Render the changed range with `remotion render <bundle> <Comp> part.mp4 --frames=A-B --muted --crf=12`, and the whole audio with `--codec=wav` (fast, no frames), then splice old head + part + old tail in one ffmpeg graph and re-encode (x264 CRF 17). Give the tail its own `-i` decoder of the old file so frames do not queue in memory.
  - Guard before splicing: render a few stills in the middle of reused blocks and compare them with the same frames of the old file (PSNR). A threshold of 32 dB passed real matches at 38 to 41 dB. A failure means code outside the changed range changed: do a full render. A change to shared code (HUD, composition file) always needs a full render.
  - If no scene changed but the narration hash did (a respelling of the same length), replace only the audio with `-c:v copy`.
  - Measured on a 7.5 min 1080p30 video, M1: 5.5 min instead of about 24 min, average PSNR 47.8 dB against a full render; the few frames under 30 dB were cuts moved by 1 frame. Audio-only replace: 1.7 min. Each patch re-encodes the reused part once more, so do a full render after several patches.
  - Write the new file next to the old one first, then rename old to `*.prev.mp4` and new into place (same disk), so a full disk never leaves no raw file.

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

## Measuring edit pace against reference videos (checked 2026-11-24)
- **Tool**: PySceneDetect 0.7.3 (`uv run --no-project --with scenedetect==0.7.3`). It pulls in `opencv-python`, so do not add `opencv-python-headless` too.
  - `detect(path, ContentDetector(threshold=27), stats_file_path=..., end_time=120.0)`: an int `end_time` counts frames, a float counts seconds. `end_time=120` analysed only 4 s at 30 fps.
  - Use `FrameTimecode.seconds`; `get_seconds()` is deprecated.
  - The stats CSV has `Timecode` (`HH:MM:SS.mmm`) and `content_val` per frame. Pass a temp path for `stats_file_path`, or the CSV lands wherever you point it, for example next to the source video.
- **Cuts alone mislead**: animated explainers with a moving camera showed 0.4 cuts per minute while feeling busy. Add "still seconds": a second counts as still when its mean `content_val` is under 0.3 (picked by hand on a few videos, not calibrated). Count per minute and report the longest still run.
- **Contact sheets**: one frame per shot misses everything in long shots. Take one frame per shot, plus one every 10 s inside shots longer than 10 s.
- **Downloading a reference (yt-dlp Python API)**: `download_ranges=download_range_func(None, [(0, until)])` fetches only the start. Format `bv*[height<=720][vcodec^=avc1]/bv*[height<=720]/b[height<=720]` gives H.264 that every OpenCV build decodes. Fetch captions (`writeautomaticsub`, `subtitlesformat: json3`) in a separate call inside try/except: YouTube often answers HTTP 429 for subtitle files, and that should not kill the analysis. Analysis only, never reuse the footage.

## More final-file checks (checked 2026-11-24, ffmpeg 8.0.1)
- **Silent gaps**: add `silencedetect=noise=-45dB:d=2` to the QA audio chain. Count only the silent part outside the first second and the last 3 s, so a long silent lead-in still warns. A gap means narration and music both stopped: warn, do not fail, since it can be on purpose.
- **Review images**: `fps=30/<duration>,scale=320:-2,tile=6x5` gives one 30-frame sheet of the whole video. `-t 30` with `fps=8/30,scale=480:-2,tile=4x2` gives a phone-width strip of the first 30 s. Small overlay text that is hard to read on that strip is too small for phones.
- **Thumbnail check**: paste your thumbnail among 10 or so rival thumbnails at 320x180 (home feed) and 168x94 (side list and phone search), with rounded corners on a dark page. Dedupe rivals by file hash, since a channel page and a search often return the same image.

## Narration text lint before TTS (decided 2026-11-24, not tested against a TTS model)
Flag as errors: digits, symbols (% $ & / + = °), parentheses, semicolons and dashes used as pauses. Flag as warnings: sentences over about 25 words (join segments that end with a comma before counting), all-caps words (check how the voice says them), uncontracted pairs such as "it is" or "do not" that sound stiff, and three sentences in a row with the same first word. Compare a new script with earlier ones (opening words similarity, shared 5-word phrases, repeated sentences) to catch a reused template.

AI-writing tells as warnings, never errors (added 2026-11-24, tested only on made-up samples): contrast reveals ("not just X, it's Y"), short staged questions ("The result?"), era openers ("In today's"), "Imagine" openers, throat-clearing ("Here's the thing", "Let's dive in"), self-narration ("This is where it gets"), recap words ("Ultimately", "At the end of the day"), unnamed authority ("experts say"), filler links ("Moreover"), stock AI words (delve, crucial, pivotal, testament, showcase), runs of 3 short fragments. Treat abbreviations such as "St." and "Dr." as non-final dots, or they create fake one-word sentences. Count "not X but Y", "rather than" and "instead of" together across the script (cap about 2, a starting value), since banning one form breeds the others ("without the" is too often literal to count); a real correction ("not a tornado but a funnel cloud") stays fine. Leave "landscape" and "highlight" out: nature and map narration uses them literally. proselint 0.16 (checked 2026-11-24) catches clichés such as "at the end of the day" but none of the other tells, so it does not replace this check.

## Audience questions from YouTube comments (checked 2026-11-24, yt-dlp 2026.11.23)
`yt-dlp <url> --skip-download --write-comments --extractor-args "youtube:comment_sort=top;max_comments=40,40,0" -o "<dir>/%(id)s.%(ext)s"` writes the top 40 comments into `<id>.info.json` (`comments` list with `text` and `like_count`). Quote comments verbatim with their like counts; if fewer than about 3 real questions turn up, write "nothing solid" instead of inventing what viewers think.

## MapLibre maps in Remotion (not verified, read in the Remotion maps skill 2026-11-24)
Set `interactive: false`, `fadeDuration: 0`, `preserveDrawingBuffer: true`, render with `--gl=angle`, hold `delayRender` until the first camera is set and the map fires `idle`, and never call `map.remove()` in a cleanup. Moving the live camera every frame makes tiles shimmer: render one fixed oversized plate (each side at most about 4096 px) at the highest zoom the shot needs and move it with a CSS translate and scale of at most 1, applying the same transform to overlays. Plain SVG maps with d3-geo avoid all of this when no tile look is needed.

## Remotion packages and APIs (checked 2026-11-24 on the installed 4.0.545 types and CLI help)
- **Three tiers of `@remotion/*` packages.** A package can sit in `node_modules` only because another package depends on it (on that install: `@remotion/media`, `media-utils`, `paths`, `effects`, `captions`). Importing it works today and breaks on the next upgrade. Add it to `package.json` at the exact same version as `remotion` first. Every Remotion package uses one exact version, no `^`.
- **Easing wrappers work.** `Easing.inOut(Easing.cubic)` and `Easing.bezier(...)` both exist and render. A public skill claiming the wrapper form crashes is wrong for plain Remotion.
- **`interpolate` has a `posterize` option**: the value changes only every N frames, for a stop-motion or hand-drawn feel (not tried in a video yet).
- **`Sequence` has `premountFor` and `postmountFor`**: mount a scene's media early so a scene that opens on video does not stall.
- **`@remotion/media` `Video` and `Audio`** take `trimBefore`, `playbackRate`, `loop`, `volume`, `muted`, `objectFit`, `toneFrequency` and `disallowFallbackToOffthreadVideo` (fail loudly on an unsupported file instead of silently switching path). Not compared with `OffthreadVideo` for speed or accuracy.
- **`@remotion/effects`** exports outline, roughen-edges, color-correction, levels, lut, vignette and light-leak. The `--preferred-effect-backend` flag picks the backend (installed help text: `auto` tries WebGPU, then WebGL2, then 2D, and the render fails if an effect has no supported implementation). `--gl=angle` also exists; whether effects need it was not verified. Render cost not measured.
- **Text measured in a component** with `getBoundingClientRect()` is scaled by the preview; divide by `useCurrentScale()`.
- **Render flags for quick checks**: `--frames=A-B` (one scene), `--muted`, `--scale=0.5`, `--props`, `still --frame=N`. Always pass the composition id; the interactive picker hangs in a script.
- **Transitions overlap scenes**, so total length is the sum of scenes minus the transition lengths. Timing built for hard cuts drifts from the narration if transitions are added without changing the duration math.

## Sound effects under narration (measured 2026-11-24, synthetic samples)
- At a quiet level (a whoosh normalized to -20 LUFS played at volume 0.06, about 22 dB under the voice), a cue placed under continuous speech changed the RMS of a 0.4 s window by 0.01 dB: effectively inaudible. Such cues are heard only in voice gaps.
- Place a cue that must be heard on a cut that falls in a pause, or add a short pause before it, instead of raising its gain.
- Check a cue by comparing the same short window (0.3 to 0.4 s) in the voice-only file and the mix: `ffmpeg -ss <t> -t 0.4 -i <file> -af astats=measure_overall=RMS_level:measure_perchannel=none -f null - 2>&1 | rg 'RMS level'`. Long windows hide short hits.

## Map math (d3-geo 3.1.2, exports checked 2026-11-24; method is standard, not yet used in a video)
- To show a country's true size at another latitude on a Mercator map, rotate its coordinates on the globe (`geoRotation`) and project again. Adding a constant to the latitudes or moving the drawn path keeps the wrong size. Drawn size scales by roughly cos(old latitude) / cos(new latitude).
- Compute every area or distance said on screen from the data (`geoArea` in steradians times the Earth radius squared, `geoDistance`), and keep "looks N times bigger on this map" (projected screen area) separate from the real ratio.
- Categorical map colors: a color-blind-safe palette, and never color alone (labels or patterns too).

## Silent UI demo in several aspect ratios (checked 2026-11-25, Remotion 4.0.542)
A product demo with drawn app screens, no audio, rendered as 16:9, 9:16 and 1:1 from one scene tree.
- **One tree, three compositions**: register one `<Composition>` per size and compute every box (open panel, text, picture) from `useVideoConfig()` in one layout helper. Scenes never branch on a format name outside that helper.
- **Render from Node, not the CLI**: bundle once with `bundle()`, then `selectComposition` and `renderMedia` per format. All three formats of a 37 s video took about 1 minute on an M-series Mac.
- **`renderMedia` ignores `remotion.config.ts`**. Its `imageFormat` defaults to JPEG, which smears flat UI edges and thin text. Pass `imageFormat: 'png'` (plus `codec: 'h264'`, `crf`, `pixelFormat: 'yuv420p'`, `muted: true`) in the call itself.
- **Inside `Series.Sequence`, `useVideoConfig().durationInFrames` is the sequence's own length**, not the whole video. Handy for "close at the end" timing in a scene.
- **Fonts from `@fontsource`**: wait for them with `delayRender`, then `.catch(console.error).finally(() => continueRender(handle))`, so a failed load cannot hang the render until timeout.
- **Key symbols ⌘ (U+2318), ↵ (U+21B5) and ⇥ (U+21E5) are not in the `latin` `unicode-range`** of fontsource Inter and JetBrains Mono (↑ and ↓ are), so they fall back to a system font that differs per machine. Draw them as small SVG icons. Check a symbol with `rg -o "unicode-range:[^;]*" node_modules/@fontsource/<font>/400.css`.
- **Deterministic noise** (scrambled cipher text, flicker): Remotion `random(seed)` with a frame bucket such as `Math.floor(frame / 3)` in the seed. `Math.random` and CSS transitions break renders.
- **Expanding a card out of a grid**: animate a `clip-path: inset(...)` from the card's box to the full panel, with the panel content laid out at full size from frame 0. Content never reflows while it grows. Draw the card's grid face on top at opacity `1 - open` so the cut into and out of the scene shows no blank card.
- **Seamless hard cuts**: end each scene in exactly the state the next scene starts in (same highlight, same box). Check every cut on the rendered MP4: extract the last frame of one scene and the first of the next (`ffmpeg -ss <t> -frames:v 2`) and compare them side by side.
- **Entrances that start at 0**: gate selection highlights and sweeps on `progress > 0` and grow cards from size 0, or frame 0 of a scene shows a sliver or a half-drawn card.
- **Learning from a reference video**: take principles (pace, one idea per scene, text revealed in step with the picture), not its layout, color or scene order. Put your contact sheet next to the reference's before finishing: a shared layout (device placement, title position, background glow) reads as a copy even when every element was redrawn.
- **Claims in drawn screens**: every button, label and flow drawn must match the app's source. Note the file each claim was checked in, in the video's README.
- **Renders stay out of git**: git-ignore the whole `out/` folder and keep the original MP4s in a cloud folder (for example Google Drive). The README links that folder and gives the exact render command. Only a web copy that the site serves from the repo goes into git.
- **Web copy for a landing page**: re-encode the wide render with `-c:v libx264 -preset slow -crf 26 -pix_fmt yuv420p -movflags +faststart -an` and take the poster from a frame that shows the main idea (`-ss <t> -frames:v 1 -q:v 4 poster.jpg`). A 37 s render went from 3.0 MB at crf 18 to 1.5 MB with no visible loss on flat UI. Put both commands in a script next to the project.
- **Phone width**: scaled to 360 px wide, a 16:9 UI video makes body text about 6 px high and hard to read. The 1:1 render read much better at the same width. Consider the square file for phones, or keep the 16:9 file's text larger.
- **One output path, one script**: when a new video replaces an old one on a site, change the old build script so it no longer writes to that path. Otherwise rerunning it silently brings the old video back.
- **A status that lives across scenes** (checked 2026-12-03, Remotion 4.0.542), such as a menu bar number that climbs in the intro and drops when a later scene quits an app: draw the overlay once outside `Series`, under the scenes, and drive it with one function of the whole video's frame. Keep scene lengths in one table, compute each scene's start from it, and export the in-scene frames of the events (the click, the quit) as constants that both the scene and the overlay read. The overlay and the scene then never disagree when a length changes.
- **`interpolate` throws on `Infinity` in the input range** ("inputRange must contain only finite numbers"). A default like `hideAt = Infinity` passed into `[hideAt, hideAt + 8]` breaks every frame; check `Number.isFinite` before building the range.
- **A drawn pointer click** must fall on a frame where the pointer is at rest on its target (add a key that holds the position over the click), or the click ring shows on the way. Keep a click and its ring (about 14 frames) inside one scene: a ring still growing at the cut vanishes in one frame. Time the UI's reaction (menu opens, highlight) from the same click constant.
- **Drawing UI at its real size in points** and scaling the whole drawing with one `transform: scale()` into the frame keeps text and hairlines sharp in every format. Set the text color on the drawing's root: parts drawn outside a panel otherwise inherit black and vanish on a dark backdrop, which only stills showed.
- **Stills for listings and store pages** (checked 2026-12-10): render them again from the current code (`still --frame=N` or the project's stills script) right before use. Do not reuse PNGs left in `out/`: that folder mixes renders from different code versions, and an older still showed a title in black with no panel while the final video was correct. Check each still against the same frame of the final MP4 with PSNR: matches measured 54 to 57 dB, a stale still with a missing panel 25 dB, and one with only a moved pointer 38 dB.
- **Soft music bed made from code** (checked 2026-12-18, numpy 2.2.6, scipy 1.17.0, ffmpeg 8.0.1), for a social post of a silent demo with no license to track: detuned sine pads per chord crossfading over each bar, an electric-piano arpeggio (fundamental plus faster-fading 2nd and 3rd harmonics), a low root, each low-passed (pad 1.8 kHz, keys 3.5 kHz, bass 400 Hz), plus convolution with exponentially decaying, low-passed noise as reverb. Seed the RNG so a rerun writes the same file.
  - Give every note and bass buffer a short release (50 to 200 ms) to zero. A note cut at the end of its buffer, or a bass that decays to only about 7 % before the next bar, leaves a step (a faint click or thump every bar).
  - Check that a note's start plus swing is still inside the buffer before adding it, or a note near the end causes a shape mismatch.
  - Mux into the existing render without re-encoding the picture: `-map 0:v -map 1:a -c:v copy -af loudnorm=I=-18:TP=-2:LRA=7 -c:a aac -b:a 192k -shortest -movflags +faststart`. For a steady bed, single-pass loudnorm measured -17.9 LUFS, 1.2 LU LRA and -6.2 dBTP after AAC. All three formats of a 40 s demo took about 30 s.
  - Check with `showspectrumpic`: energy should stay under about 3 kHz with no bright vertical lines (clicks). Not yet verified by ear on an X post.
- **Uploading to Google Drive from a browser agent** (checked 2026-11-25, Claude in Chrome): the Drive folder page has no `input[type=file]` in the DOM. "New, File upload" creates one and opens the native picker, which the agent cannot drive. Ask the user to drag the files in from Finder (`open -R <file>` reveals them), or use the Drive API or `rclone` if one is set up.

## Demos cut from real screen recordings (checked 2026-11-19, Remotion 4.0.532, ffmpeg 8.0)
App or web takes (simulator or browser recordings) placed in a drawn phone or browser frame, with scene clips cut by an ffmpeg script from event times the test flow logs.
- **Screen recordings are variable frame rate**: no frames come while the screen is idle. Put `fps=30` before `trim` in the filter graph, or a trim that starts on an idle stretch drops its leading time and the event cues drift about 1 s from the clip.
- **Never fast-forward an AI or loading wait** (owner decision 2026-11-18: a sped-up wait reads as fake). Keep about 0.8 s of the real wait (typing dots or spinner) at normal speed, then cut to where the answer starts: segments `[sent, sent+0.8]` then `[answer-0.8, done]`.
- **Do not downscale the take before the frame**: a 1320 px take cut to 720 px clips, then drawn into a phone about 540 px wide, was resampled twice and read soft. Keep the take's width (x264 CRF 16). The gain is modest: the real limit is the phone's size on screen, so zoom the frame when chat text is small.
- **Transitions cover the end of a scene**: with about 22-frame transitions, a scene as long as its clip hid the clip's last moment (the answer appearing). Make each scene at least clip length + about 0.75 s.
- **Looks as one token file**: colours, fonts, heading weight, the text colour on accent fills, and the logo path live in one look object picked by an env var, and scenes never name a colour or font. A site restyle is then one look entry and a render. Throw on an unknown look id instead of falling back, or a typo renders the default look without any error.
  - Give text on accent fills its own token: white on a light accent (pink `#ffbcca`) was unreadable in a chip, a URL pill and a transition label. Grep the kit for hardcoded white next to the accent before trusting a new light-accent look.
- **Poster frame**: take it from a scene's held state, not near a cut. A poster 10 times smaller than usual (14 KB against about 120 KB at 1080p) was a mid-transition frame that looked blank.

## Free-license footage traps (checked 2026-12-02)
- **Agency clips on Wikimedia Commons open with a title card or logo, then a short black gap** (a USGS clip: logo 0 to 5 s, black 5 to 5.9 s; another: title text over the picture until about 4.5 s). The black gap only showed up as a `blackdetect` hit in the render. Before picking start seconds, grab frames every 0.5 s over the first 10 s, and make the shot component throw when `start + length * rate` runs past the last clean second.
- **A public-domain archive film can hold third-party shots.** A US National Archives film of a 1980 eruption carried TV station and private footage, plus a painted model of the eruption. Read the film's credits and description before calling every shot public domain; when unsure, drop the film.
- **A CC BY YouTube upload can carry a CC BY-NC music track** listed in its end credits. Mute the clip (`-an`) and say so in the license ledger.
- **YouTube downloads are not byte-stable**: the same format can come back with a different hash. In a fetch script, check height and duration with `ffprobe` instead of SHA-256, and keep a copy that passed. Commons and NASA files do keep their hash.
- **Burned-in captions and logos**: crop them with a zoom anchored on the opposite edge (`transform-origin: 50% 0%` keeps the top, zoom 1.3 keeps the top 77 % of the frame). Measure where the caption box sits on a frame first; on one clip it sat at 82 to 87 % of the height.
- **Same place, wrong day**: when the clip is from a different day or year than the line it plays under, put the clip's real date in the on-screen chip, or blur it under a text card. A free clip with no filming date gets no year on screen.
- **Geodesic range circles** ("heard 4,600 km away") on an equirectangular map: compute points with the destination-point formula on a sphere (R 6371 km) and draw them as a path. A plain circle in screen pixels is wrong away from the equator.

## YouTube limits (YouTube Help, checked 2026-11-24)
- Shorts can be up to 3 minutes and must be vertical or square (answer 15424877).
- Hashtags: more than 60 on one video and YouTube ignores all of them; up to 3 show by the title (answer 6390658). Guides that say 15 are wrong.
- Description: up to 5,000 characters. A 100-character title limit is widely quoted but was not found on a Help page in this check (unverified).
