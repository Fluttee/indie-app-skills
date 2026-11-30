---
name: avatar-initials-fills
description: Give initials avatars (no photo) background colors that never repeat inside one group (a team, a chat, a member list) and stay the same for a person on every screen. Covers why a hashed palette repeats (Google's letter tiles too), splitting the color wheel evenly per group in HCT with two alternating tones, keeping clear of a status color, and where the group must come from so screens agree. Use when users say avatar colors repeat, or one person shows different colors on different screens.
---

# Initials avatar fills that never repeat

Checked 2026-11-27 in a Flutter app (unit tests, a rendered swatch of 10 and 15 fills, and an Android phone). The method is framework-agnostic; the code notes are Flutter.

## Why a hashed palette repeats

`palette[hash(userId) % N]` is stable, but with N colors and k people two share a color very often (birthday problem: 12 colors and 10 people repeat over 99% of the time). Android's contact letter tiles (AOSP `LetterTileDrawable`) work the same way, a small fixed palette picked by hash, so they repeat too. Hashing straight to a hue (0 to 360) does not help: two hues 5 degrees apart look the same.

A bigger fixed palette with "next free color" only moves the limit: a group bigger than the palette repeats again, and 16+ hand-picked pastels have pairs that look alike.

## Method: split the wheel evenly per group

```text
fills(groupMembers):
  ids = unique ids of the members who still count (leave out removed members), sorted
  for i, id in ids:
    t   = i / ids.length                        # 0..1, evenly spaced
    hue = statusHue + gap/2 + t * (360 - gap)   # skip a band round the status color
    tone = tones[i % 2]                         # e.g. 82 and 70: next hues differ in lightness too
    result[id] = HCT(hue, chroma 36, tone)
```

- Any group size gets distinct colors, as far apart as the wheel allows (15 people: about 21 degrees apart, plus the tone step between neighbours).
- Use a perceptual color space (HCT or OKLCH), not HSL: at one HSL lightness yellow looks much brighter than blue. In Flutter, HCT is in `material_color_utilities` (already pinned by the Flutter SDK; add it as a direct dependency with `any` to import it): `Color(Hct.from(hue, chroma, tone).toInt())`.
- Alternate two tones. With one tone, 15 fills had runs of three greens or three blues that looked alike; alternating 82 and 70 made neighbours clearly different, and dark initials still read on tone 70.
- Leave a band (about 40 degrees) round any color the UI uses for state, such as a "done" ring, so a fill is never mistaken for it. Compute the band from the theme color's own HCT hue.
- Sorting by id makes the result the same whatever order a screen lists people in.
- Fallback for a person outside any group: `t = hash(id) / 2^32`, tone from one hash bit. Use a hash that is the same on every platform (FNV-1a over code units, masked to 32 bits); a built-in string hash can differ per run.

## Every screen must use the same group

Colors only match across screens when each screen computes them from the same member set:

- A header that shows people from several groups: compute fills per group and merge, first group wins (`putIfAbsent`). Do not compute one set from the merged list.
- A screen that shows only some members (active ones, the first 5): pass the fills computed from the whole group, not from the shown subset.
- The user's own avatar on a profile screen: take the fill from their current group, falling back to the hash fill.
- Sample people on a demo or onboarding screen are a group too: give them the group fills. Through the hash fallback, short ids that differ in one character (`'0'` to `'7'`) land within about 10 degrees of each other with FNV-1a, because the last character only moves the low bits, so all of them look the same color (computed 2026-11-30). Real UUIDs spread fine.
- Screens that only know a name (an inbox, a report row) can stay on the hash fill; note it as a known difference.

## Trade-off

When someone joins or leaves, the wheel is split again and everyone's color shifts a little. Accepted for initials fills. If colors must never move, store a color per member when they join, picking the hue furthest from the ones already taken.
