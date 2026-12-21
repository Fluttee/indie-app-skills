---
name: flutter-theme-contrast
description: Find and fix parts of a Flutter UI that disappear in one of several themes, such as a Switch that turns invisible when off, icon tiles, segmented tabs or dots that vanish on a card. The usual cause is one color token used both on the page background and inside cards, set to a see-through white in a light theme. Use when a user says a control "disappears", "is gone when off" or "can't be seen" on one theme or one device, or before shipping an app with more than one theme. Also covers a bottom sheet that keeps the old theme's colors after a theme change.
---

# Controls that vanish in one theme

Verified 2026-12-11 with Flutter 3.50.1 on a game with 6 themes (Material 3 `Switch`, Android and iOS).

## Cause

- A "track" or "well" token, such as a level bar track, is made a see-through white (`0x99FFFFFF`) in a pastel theme. That reads fine on the page gradient.
- The same token is reused inside white cards: a Switch track when off, icon tile backgrounds, segmented control backgrounds, week or progress dots. White on white is invisible.
- A Material 3 `Switch` themed with `thumbColor: Colors.white` for every state and `trackOutlineColor: transparent` has nothing left to draw when off on a light track: the white thumb on a white card is gone. The default M3 off-state draws an outline and a darker thumb, and custom colors remove both.
- It is not platform-specific. It shows wherever that theme is picked. It is often reported from one device only because that tester picked the theme.

## Fix

1. Split the token by where it sits: one for the page (bars, tracks on the background) and one for wells inside cards (`inset`). The inset token must be an opaque color a little darker than the card in every theme. A getter that falls back to the old token keeps the themes that were fine untouched:

   ```dart
   final Color? insetColor;            // set only where the track is see-through
   Color get inset => insetColor ?? barTrack;
   ```

2. Switch off-state: give it a visible thumb and edge.

   ```dart
   Switch(
     thumbColor: WidgetStateProperty.resolveWith((s) =>
         s.contains(WidgetState.selected) ? Colors.white : palette.muted),
     trackColor: WidgetStateProperty.resolveWith((s) =>
         s.contains(WidgetState.selected) ? palette.accent : palette.inset),
     trackOutlineColor: WidgetStateProperty.resolveWith((s) =>
         s.contains(WidgetState.selected)
             ? Colors.transparent
             : palette.muted.withValues(alpha: 0.6)),
     ...
   )
   ```

3. Replace the old token at every use inside a card: search the presentation code for the token name and check each use against what is behind it.

## A sheet keeps the theme it opened with

Seen 2026-12-21, Flutter 3.50.1. `showModalBottomSheet(backgroundColor: palette.sheet, ...)` and colors read from `context` before the builder are taken once, when the sheet opens. A theme picker in a sheet that changes the theme and then pops closes with a white sheet over a dark page for its exit animation (and stays wrong if the sheet stays open). Fix: set `bottomSheetTheme: BottomSheetThemeData(backgroundColor: ..., modalBackgroundColor: ...)` in each theme's `ThemeData`, drop `backgroundColor` from the call, and read colors with the builder's own `context`. `MaterialApp`'s theme is above the navigator, so the open route follows it. Test: open the sheet, change the theme, `pumpAndSettle`, then expect the new color on the sheet's `Material`. Read it only after settling: `MaterialApp` animates a theme change, so a read 100 ms in gets a blend of the two.

## Check before shipping

- Open every screen with each theme, with every switch in both states. Locked themes too (a debug unlock or a dev tools entry helps).
- Be wary of any token with alpha below 1 that is used on more than one surface.
- A theme preview list (tiles only) does not catch this. Settings and cards do.
