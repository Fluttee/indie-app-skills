---
name: mobile-ui-anti-slop
description: Why a mobile app UI gets called "AI slop" and what to change: hero blocks with decorative rings, floating pill nav bars, tinted icon tiles, uniform big radii, random letter-icon colors, low density. Records that only toning these down was still rejected, and how to start again. Use when users or reviewers say the app looks generic, AI-made or like a Dribbble shot, or before designing a new app's main screens.
---

# Mobile UI that does not look AI-made

From one Flutter app redesign (2026-11-24) after an end user called the UI "AI slop", plus the sources below. The patterns were found on the old screens and removed; the new screens were checked on an Android phone in light and dark mode and at large text. The owner rejected the first redesign as still generic (see below).

## Patterns that read as slop

1. **One shape for everything**: white cards with 24 to 28px radius on a tinted background, even around a single line.
2. **Hero block with a decorative chart**: a saturated block with a ring or dots that repeats a number already shown next to it.
3. **Floating pill nav bar**: dark pill with a white pill for the active tab. Dribbble look, and it covers content.
4. **Large headers**: floating round buttons plus a 34px title taking 15 to 20% of the screen on every inner screen.
5. **Letter icons in random hashed colors**: looks like fake data.
6. **Icons everywhere**: tinted icon tiles on every menu row, a separate icon for each rule or bullet.
7. **Tint inside tint**: a tinted banner holding a tinted pill button.
8. **Low density**: a 10-person list where only 7 fit, in an app people check daily.
9. **Warm cream "editorial" backgrounds** on a functional app.
10. **A blurred colored glow behind a hero item** (CSS `drop-shadow` or Flutter `BoxShadow` with a large blur in gold or the accent): on a light background it reads as a muddy smudge. The owner of a game called it odd on a share card mockup (2026-12-22) and picked the bare item over sharp-edged options (rays, a medal disc). On a dark background the glow looks fine, so check a glow in the light theme first.

## Toning it down is not enough

A first redesign kept the same parts and made them quieter: neutral gray page, white groups with 12px radius and hairline rows, a big figure with a thin segmented bar instead of the hero, a fixed bottom bar with a 2px accent line, outlined secondary buttons, letter icons on a neutral fill, fewer Lucide icons. The owner still called it slop ("vẫn slop", 2026-11-24): white rounded cards on gray, letter tiles, Lucide icons, a blue primary button and small labels over each group are the default output of AI design tools (Google Stitch and similar), however quiet.

What to do instead (the second attempt is **not verified yet**):

- Do not take the look from AI design tools or generic design checklists, including this one.
- Start from 2 or 3 real, shipped apps the owner likes, close to the app's job (daily tracking, group work). Study their structure, type and color, not only their surface.
- Show 2 or 3 directions for one key screen as mockups and let the owner pick before changing code.
- Change the component vocabulary itself (how a list row, a status and the main action look), not only colors and radii.

## Checks

- Every color means one thing (green done, amber in progress, red problem, accent = action or current).
- Count cards per screen: a card only when it groups rows or holds an action.
- Large text (scale 2) at 320 to 360dp wide: no overflow, labels wrap, nothing cut.
- Dark mode: the page and groups differ by tone, not by shadow.
- Look at real screenshots on a phone, not only tests: layout bugs such as a bar with 0 height pass text-based tests (see `flutter-childless-box-in-row`).

## Sources

- Skill `redesign-existing-projects` (card overuse, uniform radius, default icon set, pill badges).
- Refero anti-AI-slop guide and "Spot the Slop" (world.hey.com, 2026): cards only with interaction, each color with one meaning, density fit for the task.
- Linear mobile and desktop: dense hairline lists, hierarchy by tone.
