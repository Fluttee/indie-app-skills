# Store screenshots

## Sizes and rules (check the current store help before relying on numbers)

| Set | Size used | Rules |
|---|---|---|
| Google Play phone | 1080x1920 (9:16) | 2 to 8 images, each side 320 to 3,840 px, the long side at most twice the short side, up to 8 MB. At least 4 images of 1080 px or more make the app eligible for more promotion formats |
| Google Play 7-inch and 10-inch tablet | 9:16 or 16:9, 10-inch sides at least 1,080 px | up to 8 each |
| App Store "iPhone with Dynamic Island (medium display)" (6.1 and 6.3-inch) | 1206x2622 (also 1179x2556) | up to 10. This was the required iPhone tab in late 2026, with no 6.9-inch tab |
| App Store iPhone 6.9-inch | 1320x2868 (also 1290x2796) | only when the console shows a 6.9-inch tab |
| App Store iPad 13-inch | 2064x2752 (also 2048x2732) | required when the app supports iPad |

App Store: screenshots must show the app in use (guideline 2.3.3). Do not wrap iPhone screenshots in a non-Apple device frame.

**Read the sizes from App Store Connect before rendering.** Apple changes the device tabs (new devices add tabs, old sizes go away). Open App > Distribution > the version being prepared > Previews and Screenshots, click every device tab and copy its "Supported sizes" line. Render one preset per tab the console asks for, and ask the user to paste the line for any tab not listed here. "File dimensions are invalid" means the files do not match the tab they were dropped on, not that they are broken.

Quick fix when a set exists at another iPhone size with nearly the same aspect ratio (1320x2868 and 1206x2622 differ by about 0.07%): resize copies into a new folder, never over the originals, and check one at full size: `sips -z 2622 1206 <src>.png --out <dst_dir>/<name>.png`. Re-render instead when the aspect ratio differs by more than about 1%.

## 1. Capture

- Use the device that is already running. A 6.3-inch iPhone simulator capture (1206x2622) is used 1:1 for the medium iPhone App Store tab and renders sharp at Play and 6.9-inch sizes when the device takes about 72 to 85% of the image width.
- **No ads, no Pro.** Captures show the free app as a new user sees it, with no ad banner, no test ad and no Pro badge or unlocked Pro feature. Turn ads off and leave Pro off. Do not switch Pro on to hide ads.
  - Best: at runtime, through the app's own ads switch (for Flutter, an `eval` with flutter-vm-drive, for example finding the widget that holds the ads service and calling its policy's update with ads off). Nothing in the repo changes.
  - Otherwise through the app's config for the capture build, restoring the file when done. Do not hot reload a build that should keep the capture config.
  - Leaving a screen that shows an interstitial on exit: hot restart instead of tapping the exit button.
- Status bar: `xcrun simctl status_bar <udid> override --time 9:41 --batteryState charged --batteryLevel 100 --cellularBars 4 --wifiBars 3`; clear it after (`... status_bar <udid> clear`). Android emulator: demo mode (`adb shell settings put global sysui_demo_allowed 1` then the `com.android.systemui.demo` broadcasts).
- Physical Android phone without demo mode (it is a system setting; leave it to the user): crop the status bar and the navigation bar off instead, and frame the rest with a rounded card. Find the status bar edge by sampling pixel rows; the navigation bar is 48 dp. Checked Nov 2026, 1080x2408 at 450 dpi, Android 13: top 68 px, bottom 135 px. With the 3-button bar in the page color, no edge is visible, so use the dp value.
- Flutter debug banner: capture a profile build (`flutter build apk --profile`, no banner) or set `debugShowCheckedModeBanner: false`. When the profile build type has no release signing it is signed with the debug key, so `adb install -r` over the debug build keeps the signed-in session (checked Nov 2026).
- Caption font must cover every caption language. A website's woff2 is often subset to basic Latin: a 2026-12 check found a landing page's woff2 without Vietnamese glyphs (ộ, đ, ể), while the app's bundled ttf had them. Check with fontTools (`TTFont(f).getBestCmap()`) before rendering, and point the fonts CSS at the app's font files.
- Caption font = the app font. With google_fonts the app caches the files at runtime: on a debuggable build, `adb shell run-as <package> ls files` lists `<Family>_<weight>_<hash>.ttf`, and `adb exec-out run-as <package> cat files/<name> > <dst>.ttf` copies one (checked Nov 2026 on a debug build). Check the license in the font's name table (ID 13 and 14) and that it covers the caption languages before committing it.
- Screenshot: `xcrun simctl io <udid> screenshot <file>.png` or `adb exec-out screencap -p > <file>.png`.
- Never use `booted` in `simctl` commands: when a second simulator starts, they silently act on the wrong device. Always pass the UDID (seen 2026-12-22).
- Mac app window: `screencapture -x -o -l <window id> <file>.png` saves the color profile of the display the window is on, so shots from an external display do not match shots from the built-in one. Convert them to one profile: `sips -m "/System/Library/ColorSync/Profiles/Display P3.icc" <file>.png` (checked on macOS 26, 2026-12-22).
- Before a capture run resets or changes an app that already has data on a shared simulator, stop the app, copy its data container (`simctl get_app_container <udid> <bundle id> data`), and copy it back after.
- Drive the app by script where possible, so captures are repeatable. Flutter: the flutter-vm-drive skill (tap by text, jump lists, type, push a route through the router with `eval`, screenshot). Other stacks: the platform UI test tools. Find tap targets by visible text and confirm they are hit-testable before tapping.
- A shot in the middle of a gesture (a drag held down, the core action of a puzzle game) from a Flutter `integration_test`: the live test binding paints a green crosshair under every `TestGesture` pointer that is down, and it shows in `binding.takeScreenshot`. Send the events as device events instead (checked 2026-12, Flutter 3.50, iOS simulator):
  - `binding.shouldPropagateDevicePointerEvents = true`, a `TestPointer(<unused id>)`, and `binding.handlePointerEventForSource(pointer.down(pos) / .move(pos) / .up(), source: TestBindingEventSource.device)`. Logical positions from `tester.getRect` work as they are.
  - Move in small steps with a `pump` after each, so the pan passes its slop and sees every target. Do not `pumpAndSettle` while the pointer is down when the held state animates; take the shot after a fixed `pump`.
  - Send `up()` and restore the flag in a `finally`. If letting go changes saved state, wait for the app's pending writes (`tester.runAsync`) before seeding again for the next shots.
- A `flutter drive` run can sit after "Xcode build done" with no output for hours (seen once, 2026-12); the next run with the same command passed in about 4 minutes. Run it with a time limit (`timeout 540 ...`) instead of leaving it in the background.
- To reach a screen deep in the app, push its route through the router (`eval` on the widget that holds `routerConfig`) instead of tapping through many screens.
- Data: realistic progress, not empty and not perfect. Ask before using data that looks staged (impossible timings or scores).
- **Sample data build, not a real test account** (checked Nov 2026, Flutter 3.50). Captures from a real test account show test leftovers (test messages, strikes, mixed-language names) and need hand cleanup in the live backend before every retake. When the app has in-memory fakes for its repositories (used without backend config), add a build flag that forces them:
  - `const sampleDataBuild = bool.fromEnvironment('SAMPLE_DATA');` in the config loader returns an empty config (no backend, no push) instead of reading the env file. Build with `flutter build apk --profile --dart-define=SAMPLE_DATA=true`. Nothing in the repo is edited for a capture, and the real backend is never touched.
  - Give every fake a `.sample()` with data that agrees across screens (the members of a group test the same apps the home list shows, the same group id and day in history). A screen whose fake is empty (no group) leaves a store shot blank, and fills other screens less (no group progress on home).
  - Keep tests on empty fakes by default (override the provider in the shared test pump helper), so existing tests do not start seeing the sample.
  - The fake sign-in signs in at once, so captures need no real account. Reinstall the normal build after the capture. Never pass the flag to a release build: nothing stops that build from shipping fakes.
  - Write the command, the sign-in step and the screens to open in the store README.
- **Flutter without a device: draw the screens in a golden test** (checked 2026-12, Flutter 3.50: 20 captures in 2 languages in about 12 seconds). Use it when the repositories have in-memory fakes. No simulator, no network, no status bar to clean, and a retake is one command.
  - A file such as `test/store/store_shots.dart` pumps the real app per locale and route with sample data in the fakes, then `matchesGoldenFile` writes the PNG. Run it with `flutter test --update-goldens <file>`. Leave `_test` out of the file name so the normal suite skips it.
  - Set `tester.view.physicalSize` and `devicePixelRatio` to a real phone (1080x2205 at 2.625 is a 1080x2408 phone without its bars).
  - Load every font weight the app uses with `FontLoader`, under the family names the app asks for, and the icon fonts. Without that the text renders as boxes.
  - Fix the clock where the app allows it. A place that reads `DateTime.now()` itself needs sample dates relative to now, or it shows things like "1h left".
  - Match sample numbers to the live config (rewards, group sizes), not to the code's defaults.
  - It shows no system UI, maps, web views or other platform views: capture those on a device.
- System permission dialogs (notifications) cannot be granted for all services with `simctl privacy`; ask the user to tap Allow.
- Remove in-app prompts and banners that compete with the screen's message by changing app state, not by editing pixels.
- Check every capture at full resolution for debug banners, the "back to <other app>" breadcrumb in the iOS status bar, and system chrome that differs between captures. Make the set consistent before rendering.

## 2. Lineup and captions

- First 3 images: the core action, the main screen with progress, the outcome. Then supporting features. At most 2 images of the same screen type.
- A headline on 2 lines: pick the split with the most even line widths, not a greedy wrap, so one word does not sit alone on the second line (common in Vietnamese and other long translations).
- Headline: 1 to 4 words, benefit, not feature name. Subtitle: one line with a concrete fact ("Syncs between phone and tablet").
- Keep a `shots.json` with `id`, `title`, `subtitle` and optional `stores` (to put an extra image only in the store that allows more).

```json
[
  {"id": "core", "title": "Plan your week", "subtitle": "Add a task in two taps"},
  {"id": "calendar", "title": "See every deadline", "subtitle": "Updated in real time", "stores": ["appstore_6_3"]}
]
```

## 3. Render

`python3 scripts/render_store_shots.py <raw_dir> <out_dir> <preset> --shots shots.json [--font-css fonts.css] [--bg '#174EA6']`

- One HTML page per image: caption on a brand color, the capture inside a rounded screen with a soft shadow. Corner radius about 55/402 of the screen's short side matches a modern iPhone.
- Presets: `play_phone`, `appstore_6_3`, `appstore_6_9`, `ipad_13`, and landscape `play_phone_land` (1920x1080) and `appstore_6_3_land` (2622x1206) for screens that only make sense on their side. Both stores accept a landscape image in a portrait set, but they show it differently (checked 2026-11):
  - Google Play shows it landscape. Use `play_phone_land`.
  - The App Store turns it 90 degrees to fit the portrait carousel, so its caption reads sideways. Render it with the portrait preset instead, same flags as the rest of the set (`--island`, `--flow`): the script turns a landscape capture upright (top of the phone at the top), so the caption reads normally and only the screen content lies on its side.
  - Both from one capture: put the landscape `<id>.png` in the raw folder and add `"landscape_in": ["play_phone"]` to that shot. `play_phone` then renders it with `play_phone_land`, `appstore_6_3` renders it turned.
- Keep the first 3 images portrait: they show in search results. Add a preset for Play tablets when needed.
- `--island`: iOS simulator screenshots have no Dynamic Island. Paint it so the screen reads as an iPhone (top of a portrait capture, left of a landscape one, so turn the phone with its top to the left before capturing).
- `--flow` (bleed presets only): the screen sits right under the caption, so its top moves with the number of caption lines. Use it to add images to a set made that way: measure the old set first (screen left, right and top edges on 2 images with different caption lines) and compare one re-render of an old image with the original before rendering new ones. Without it, the caption block has a fixed height and every screen starts at the same spot.
- Adding images to an existing set: render with the same font, colors, preset and options as the set, and check one re-rendered old image against the original. A font file path that moved (an old worktree) falls back silently to a system font, so look at the caption font in the output.
- Keep headlines to 2 lines and subtitles to 1: the caption block has a fixed height so the screen sits at the same spot on every image.
- `bleed` presets let the screen run off the bottom edge so the device stays large and identical on every image; it is fine for the bottom of the app to be cut.
- Fonts: a CSS file with `@font-face` rules (self-hosted woff2 from the website works well). `url()` paths may be relative to the CSS file, so the file can live in the app repo.
- Keep the inputs in the app repo, next to the store images: the raw captures (`raw/<id>.png`), one shots file per set (order and captions differ per store), the fonts CSS and a README with the exact render command and flags per set. Without them a later fix means hunting through old chats and temp folders, and lost captures must be taken again.
- Output files are numbered in store order: `01_<id>.png`.

## 4. Review

Build a contact sheet and show it with the full-size paths:

```python
from PIL import Image; import glob
files = sorted(glob.glob("out/play_phone/*.png")); w = 300
ims = [Image.open(f).convert("RGB") for f in files]; h = round(w * ims[0].height / ims[0].width)
rows = (len(ims) + 3) // 4
sheet = Image.new("RGB", (w * 4 + 50, rows * (h + 10) + 10), "white")
for i, im in enumerate(ims):
    sheet.paste(im.resize((w, h), Image.LANCZOS), (10 + (i % 4) * (w + 10), 10 + (i // 4) * (h + 10)))
sheet.save("out/sheet_play_phone.jpg", quality=88)
```

Check: same device size and position, no caption over 2 lines, corners and status bar consistent, nothing private or test-only visible. Verify sizes with PIL before copying into the repo.
