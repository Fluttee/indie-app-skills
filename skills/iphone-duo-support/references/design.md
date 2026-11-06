# Designing for the open book

Only for apps that want more than a correct layout on the open screen. Ask the user before starting. It is a design project per screen.

## Apple's guidance (HIG, "Designing for iPhone Duo", 2026-09)

Source: `https://developer.apple.com/design/human-interface-guidelines/designing-for-iphone-duo`. The page is rendered by JavaScript, so a plain fetch returns only the title. Fetch its data instead: `https://developer.apple.com/tutorials/data/design/human-interface-guidelines/designing-for-iphone-duo.json`. Read the current page before a design project. Points as of 2026-10:

- System controls (tab bar, toolbar, status bar, Dynamic Island) sit in a vertical column on the trailing edge on the cover and in the book pose. Open upright keeps horizontal bars. In Split View each app puts its controls on its outer edge, so the left app has its column on the left. The column stays on the same physical side in right-to-left languages.
- Reserved regions: the outer camera, the inner camera, and a folding region that exists only while partially folded. Alerts, context menus and sheets move away from the fold by themselves.
- Fully open: the leading pane may be narrower (Notes). Partially folded: equal panes on each side of the fold.
- Prefer even column counts in grids. Avoid extreme layout changes between poses: "don't reinvent your app when it resizes".
- Full-width layouts are fine for immersive screens that do not scroll (Calculator).
- Account for the asymmetry: use the safe areas so controls do not cover content.
- In a vertical toolbar, Back or Close goes at the top. Keep controls near the content they affect. Toolbar items overflow from bottom to top. Prefer symbols: a toolbar item with a text label stays in a horizontal bar.
- Native APIs: arrangement views (`ArrangementView`, `UIArrangementViewController`, split or overlay), toolbar visibility priority and compression. None has a Flutter or React Native binding yet.
- Same state and scroll position both ways: opening adds a level of hierarchy, it does not start over.

What iOS itself did on the simulator differs in one point: the SwiftUI navigation bar and its toolbar button stayed at the top in every pose (tested with one button only). Follow what iOS draws, and do not hand-draw a vertical toolbar.

## Postures

Decide from the window, in this order:

| Posture | Rule | Layout |
|---|---|---|
| Cover | Shortest side under 600 | The phone layout, unchanged |
| Book | Open (shortest side >= 600), landscape, long side under 1000 | Two pages around the hinge |
| Upright | Open, portrait, long side under 1000 | One column, or a ratio split with a hairline |
| Tablet | Long side 1000 or more (every iPad) | The existing tablet layout, no hinge, no pages |

The hinge is not reported by the frameworks yet (Flutter `displayFeatures` is empty). Take the middle of the book window as the hinge, or read it from a fold plugin.

## Pages around the hinge

Book pose, 951 x 669, system column 84 pt on the right, hinge at x = 475.5.

- Nothing to press or read on the fold. Leave a margin on each side of the hinge, and keep panes, text and controls inside one page. Images may run across it.
- Fully open, a wider leading page reads better than equal pages: equal pages leave an empty strip on the left, and the app cannot tell when the phone is partially folded (the case Apple gives for equal panes).
- Check the margins on screenshots at Duo size, not only in code.

## Patterns

- **List and detail:** on the book a tapped row does not push a page. The list narrows onto the leading page and the detail shows on the trailing page. The selected row reads as selected. Close gives the list its width back.
- **State follows the fold:** folding with a detail open shows that detail on the cover. Opening on a detail returns to the list with that item selected.
- **Screens with no second half** (forms, settings): a centered column of readable width, not stretched across both pages.
- **Grids:** even column counts (two on the cover, four on the book). Keep the item at the top of the screen in place when the count changes.
- **Tab bar:** iOS's own bar moves into the column. A drawn horizontal bar is acceptable: build a vertical rail only when the user asks.
- **Headers and long rows:** a centered title, a chat composer or a bottom action bar across the whole window lands on the fold. Keep them on one page.
- **Motion:** on fold, the cover shows the app only after the change, so the cover layout must settle at once. Sizes that shrink on fold should not animate, or they draw over the column for a few frames.
- **Already loaded images** draw at once at the new size, never fade in again.
- **Phones and the cover look as before.** Compare screenshots before and after.

## Measuring the native look

To see what iOS itself does, a tiny SwiftUI probe works: a `TabView` with three tabs, one with a `NavigationStack` title and a toolbar button, printing the window size, `safeAreaInsets` per side and the size classes on every change. Build it with `swiftc -target arm64-apple-ios27.0-simulator` (or an Xcode project), install it with `simctl install` and run it through every pose. Add several toolbar buttons to see whether a vertical toolbar ever appears.
