---
name: flutter-adaptive-list-detail
description: A Flutter list-detail screen (Settings, a mail box, a catalog) that is a menu of rows on a phone, each row pushing its page, and a side menu with the picked page beside it on a wide window (tablet, desktop, an opened foldable). Covers keeping each page's state in an IndexedStack (children are matched by position, so the list must only grow), building pages only once picked, unfolding a foldable while a pushed page is open (two levels of the screen, back lands on the wide one), waiting for a dialog before removing a route, what a NavigatorObserver reports, the detail pane's own AppBar beside a full-height side menu (and a hidden macOS title bar), a foot pinned to the side menu's bottom, and widget-test finders for hidden IndexedStack children. Use when building such a screen, when a side page loses its scroll or text after another one is picked, or when unfolding or rotating shows the screen twice.
---

# A list-detail screen for phones and wide windows

Checked 2026-11-27 with Flutter 3.50.1 (SDK source read, widget tests run). The unfold case is covered by widget tests that resize the window, not yet on a real foldable.

## Layout

- Below the breakpoint (for example 600 wide, Material's medium window class): the screen is the menu. A row pushes a page route that shows that one section.
- From the breakpoint up: a side menu on the left, the picked section on the right, in one route. Picking a section is a `setState`, not a push.
- A link to a section: picked in the side menu when wide, the page alone on a phone, where back goes where the link came from.

## Keep each section's state: an IndexedStack that only grows

An `IndexedStack` keeps the hidden sections built (their scroll, text being typed, a save still running), so put the shown sections in one.

`IndexedStack.build` wraps every child in an unkeyed `_VisibilityScope` and `ExcludeFocus` (read in `widgets/indexed_stack.dart`). The wrappers are matched to the old ones by position, so a `Key` on your child does not help: it is compared only with the old child inside the same wrapper.

So when the children are listed in the menu's order and a section is added in the middle, every section after it is matched to the wrong element and is rebuilt from scratch.

```dart
// State: sections in the order first picked. Only grows.
final _shown = <Section>[];

// build:
if (!_shown.contains(picked)) _shown.add(picked);
// Drop ones no longer offered here (a device change), keep the order.
final shown = [for (final s in _shown) if (sections.contains(s)) s];
IndexedStack(
  index: shown.indexOf(picked),
  children: [for (final s in shown) SectionPage(s, key: ValueKey(s))],
);
```

This also builds a section only once it is picked, so opening the screen does not build all of them.

Removing a section from the middle still shifts the ones after it. That only happens when the offered sections change, which is rare; accept it or keep the slot with an empty box.

## Unfolding (or rotating) on a pushed page

On a phone the stack is `menu route -> section page route`. When the window turns wide, both routes build the wide layout: the user sees the side menu, and back lands on a second side menu.

Fix, with no new route:

1. The menu records the section a row opens, before pushing, so the menu route has it picked when it turns wide.
2. The pushed page, once it builds wide, removes its own route after the frame. The menu route under it is now on top, showing that section.
3. Only when the page is the current route. A dialog over it would stay open over the menu, and its `await` would end in a disposed state. Calling `ModalRoute.isCurrentOf(context)` in `build` makes the page rebuild when the dialog closes, so it tries again then.

```dart
// In the page's build:
if (fromMenu && !compact && (ModalRoute.isCurrentOf(context) ?? false)) {
  _leaveForMenu();
}

void _leaveForMenu() {
  if (_leaving) return;
  _leaving = true;
  WidgetsBinding.instance.addPostFrameCallback((_) {
    _leaving = false;
    // Popped, or folded again, before this frame ended.
    if (!mounted || isCompact(context)) return;
    final route = ModalRoute.of(context);
    if (route != null && route.isCurrent) {
      Navigator.of(context).removeRoute(route);
    }
  });
}
```

- Check `mounted` before any use of `context` in the callback: the page may have been popped in that frame, and looking up an ancestor from an unmounted element asserts in debug.
- `removeRoute` has no exit animation (it goes to `remove`, not `pop`), so the switch looks instant.
- Do work that the menu route already does (loading data) only in the menu route, or it runs twice on the way in.
- Folding back does the opposite only partly: the wide route turns into the menu, not into the picked section's page. Decide if that is fine.

## The detail pane's own bar, and a foot pinned to the side menu

Checked 2026-11-27 with Flutter 3.50.1 on macOS, in a debug run and in widget tests.

- **Bar.** To give the detail pane its own `AppBar` (the section's name and a back button) beside a side menu that runs to the window's top, put the pane in a nested `Scaffold(appBar: ...)`. Do not put the `AppBar` in a `Column`. Outside the Scaffold slot its height is unbounded, so a `flexibleSpace` that expands (a drag area, for example) throws "given an infinite size during layout" and the pane stays empty.
- **SnackBars.** A nested `Scaffold` is not a root one, so `ScaffoldMessenger` still shows SnackBars on the outer Scaffold, across the whole window.
- **Foot.** For a foot (app icon, credits) at the bottom of the side menu that scrolls after the rows when the window is short, use a `CustomScrollView`:
  - a `SliverList` of the rows;
  - then `SliverFillRemaining(hasScrollBody: false, child: Align(alignment: Alignment.bottomCenter, child: foot))`.
  - The foot's `Column` needs `mainAxisSize: MainAxisSize.min`. With the default `max` it fills all the room left and its content sits at the top, right under the rows.
  - A test that measures the foot widget's box still finds it at the bottom, so it passes anyway. Measure a line inside it, or check that the foot is short.
- **No title bar (macOS).** When the window hides its title bar, the window buttons sit over the content's top. If the app keeps a draggable strip over every route there, the screen with the side menu must take that strip while it is wide. Otherwise the strip covers the top of the pane's bar and takes the clicks on its back button.
  - The screen takes the strip post-frame from `didChangeDependencies`, only while `TickerMode.valuesOf(context).enabled` is true, so a page pushed over it gets the strip back.
  - It gives the strip back post-frame on dispose.
  - Put a drag area as the bar's `flexibleSpace`, and an empty strip with a drag area at the top of the side menu, under the window buttons.

## Back handling inside a hidden section

Checked 2026-11-29 with Flutter 3.50.1, in a widget test that failed before the fix.

A section that blocks back while it is in a mode, such as `PopScope(canPop: !selecting)` for a multi-select, keeps blocking it while hidden in the `IndexedStack`. The hidden section is still built, so its `PopScope` stays registered with the route. If the user picks another section and presses back or Escape, the hidden scope vetoes the pop and quietly ends its own mode. The user has to press back a second time.

- Let a hidden section pop: `canPop: !selecting || !Visibility.of(context)`. `Visibility.of` reads the `_VisibilityScope` that `IndexedStack` puts around each child, and it registers a dependency, so the section rebuilds when it is shown or hidden.
- `TickerMode.valuesOf(context).enabled` does not work here. `IndexedStack` leaves hidden children's tickers on (see `flutter-pause-hidden-animations`), so it reads true.
- Test it: open a section, enter the mode, pick another section, send Escape, and expect the screen to be gone.

## Analytics

A `NavigatorObserver` gets `didRemove(route, previousRoute)` from `removeRoute`. An observer that logs the new top route logs the menu route again on every unfold. Picking a section on a wide window changes no route, so a route-based screen view does not count it: log it yourself if it matters.

## Widget tests

- Finders skip hidden `IndexedStack` children (they count as offstage). Pass `skipOffstage: false` to the finder, and to the inner finders of `find.descendant` or `find.ancestor` too.
- Resize with `tester.view.physicalSize` (and reset it in `addTearDown`) to test both layouts and the unfold.
- `tester.pageBack()` finds the back button by its English tooltip. In a test running another language, tap `find.byType(BackButton)`.
- To prove the position matching: type into a field in section A, pick a section that comes before A in the menu, pick A again, expect the text kept. It fails when the children follow the menu's order.
