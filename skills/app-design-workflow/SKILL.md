---
name: app-design-workflow
description: The order to follow before any UI code for a new app or a redesign. Design first, show the owner a few options from real apps, let the owner pick, mock every screen in the picked style, get the full set approved, then code. Also: changes to an approved mockup go back to the owner, and the designs are exported into the repo. Use before building a new app's screens, before a redesign, or when asked to "just fix the design and push".
---

# Design before code

Decided by the owner on 2026-11-25, after a redesign where mockup decisions were made and code was pushed and merged without the owner seeing the full set first. Project-agnostic.

## New app

1. No screen code until the design exists. Start from the product description and the screen list.
2. Show 2 to 4 style options, each drawn after a real app the owner knows (name the app it borrows from). Not a generic "AI" style: see `mobile-ui-anti-slop`.
   - A game in an established genre: draw every option in the look players of that genre expect (for casual puzzles: glossy 3D tiles, bright colors, rounded bold numbers), and vary palette, layout and details inside it. Flat or editorial app styles were all rejected for a casual number puzzle (2026-12-10). Keep each option distinct from any one game's colors, layout and names.
   - When the owner likes more than one option, offer them as themes the player picks, instead of forcing one.
3. The owner picks one. Write its tokens and rules into a spec (`docs/design/DESIGN.md` or similar).
4. Mock every screen in that style, with its states (loading, empty, error, offline, dark mode). Then the owner reviews the full set.
5. Only after the owner approves the full set: code, screen by screen, against the mockups.
6. Before saying a screen is done, run it on a simulator or device and compare a screenshot with the mockup and with the reference screenshots the owner gave. The core interaction counts too (a drag, a selection, an animation), captured mid-gesture. A mockup can drift from the references without anyone noticing: in a chain puzzle, the mockup drew the chain line over the tiles, with no line following the finger and picked tiles that barely changed. The owner rejected it on the first run ("check the real UI against the demo", 2026-12-10). In that genre the bar sits under the tiles, a line runs from the last tile to the finger, picked tiles get a ring and a glow, and the result shows outside the board.

## Redesign

1. Look at reference apps first. Show the owner a few directions (one key screen each) and let the owner pick. Do not pick for the owner.
2. Redraw every screen in the picked direction, not only the key screen.
3. The owner reviews and approves the full set. Then code.
4. Never "fix the design, push the code and merge" in one go. A design change is reviewed as a design before any code for it.

## Changes to an approved mockup

- Any change to a screen the owner already picked (moving an element, dropping one, new wording) goes back to the owner as a before/after, even when a reviewer or second-opinion model suggested it. Write the open question down; do not apply it silently.
- Example of what went wrong: a countdown in the top-right corner of the picked screen was moved under the main number to make room for a bell icon. The owner only noticed it in the finished app.

## Keep the designs in the repo

- Mockups made in an online tool (a design canvas, Figma, an AI design artifact) must also live in the repo, so they stay readable if the tool is gone: the source files (HTML or exports) and an index page that previews them (live iframes of the HTML files, loaded lazily), plus a script with the exact command to rebuild the index. Skip PNG renders when the HTML is in the repo: they add megabytes to git history and repeat what the HTML shows. If images were committed by mistake on an unmerged branch, rewrite those commits (`git push --force-with-lease`) so they never reach main.
- Link the offline copy from the design spec.
- An app that shipped without mockups: draw the set from the code instead of redrawing it by hand. Flutter: widget tests open every screen and state with sample data and write images, light and dark, with one command and no device (how: `flutter-widget-test-gotchas`, section 18). Here the images are the design, so they do go in the repo: WebP keeps them small (94 screens, 176 images, 7.5 MB, 2026-12-24), grouped so one group can be retaken alone, with a static index page and a README that lists what the set does not cover. Name the capture files without `_test`, so the normal suite skips them. Look at every image once: a fake that is empty, a missing back button, or a Pro lock that the default no-op ads service hides all pass the test.

## Checks before writing UI code

- [ ] A picked style, chosen by the owner from options
- [ ] Every screen and state mocked in that style
- [ ] The owner approved the full set (date noted in the spec)
- [ ] Mockups exported into the repo
- [ ] No open design questions left that change a screen
