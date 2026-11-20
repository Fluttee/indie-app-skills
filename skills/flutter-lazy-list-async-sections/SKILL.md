---
name: flutter-lazy-list-async-sections
description: Flutter screens built as a lazy ListView/SliverList whose sections load data async (FutureBuilder, initState loads) and jump when the user scrolls back up. Covers why the section is disposed, why its loading placeholder moves the content, the keep-alive fix and a regression test that fails without it. Use when a long dashboard or home screen "jumps" or "snaps down" after scrolling to the end and dragging up a little.
---

# Lazy list sections that reload and jump

Checked 2026-11-19 with Flutter 3.50.0 (bug fixed in an app, regression widget test fails before the fix and passes after).

## Symptom

A screen is a `ListView(children: [...])` (or `SliverList`) of sections. Scroll to the very end, then drag up a little: the content jumps down at once instead of following the finger. It only happens on a long enough scroll and with a slow enough load.

## Cause

`ListView(children:)` is still lazy. A child further than `cacheExtent` (250 px by default) above the viewport is unmounted, so its `State` is disposed. Dragging back up builds it again with a fresh `State`:

1. `initState` starts a new `Future`, and the `FutureBuilder` shows its waiting state.
2. The waiting state is shorter than the loaded section (often `SizedBox.shrink()` or a small loading card).
3. When the data arrives, the section grows. It sits above the visible items, so the sliver shifts everything below it down by the difference. That is the jump.

Notes:
- `addAutomaticKeepAlives: true` (the default) wraps each child in `AutomaticKeepAlive`, but it keeps a child only when something inside asks for it.
- The sliver keeps the leading child that covers `scrollOffset - cacheExtent`. If the next section is one tall child (for example a whole list of rows in one `Column`), the section above it can stay mounted. So the bug may only appear with certain content lengths or screen sizes.

## Fix (preferred): keep the async sections alive

Add `AutomaticKeepAliveClientMixin` to the `State` of each section that loads data:

```dart
class _SectionState extends State<Section>
    with AutomaticKeepAliveClientMixin {
  late Future<Data?> _future = _load();

  // A lazy list would otherwise reload the section when it scrolls back in,
  // and the shorter loading state would jump the content below.
  @override
  bool get wantKeepAlive => true;

  @override
  Widget build(BuildContext context) {
    super.build(context); // first statement, before every return path
    return FutureBuilder<Data?>(future: _future, builder: ...);
  }
}
```

- `didUpdateWidget` still runs on parent rebuilds, so refresh tokens and changed inputs still reload.
- Outside a lazy list the mixin does nothing, so other uses of the widget are safe.

Other options:
- Replace the `ListView` with `SingleChildScrollView` + `Column` when the screen is short. Nothing is ever disposed, but it builds everything at once and changes the screen structure.
- Cache the loaded data outside the widget (repository, cubit) so a rebuilt section renders at full height on its first frame.
- A loading placeholder with the same height only works if the height is known in advance.

## Regression test

Count the loads with a fake repository, scroll fully to the end, then back up until the section is built again:

```dart
tester.view.physicalSize = const Size(400, 500); // short, so sections leave the list
tester.view.devicePixelRatio = 1;
addTearDown(tester.view.reset);
// ... pump the screen with enough content below the async section
await tester.pumpAndSettle();
final loads = repository.loads;

final list = find.byKey(const Key('<list-key>'));
// A lazy list only learns its full length on the way down.
for (var i = 0; i < 5; i++) {
  await tester.drag(list, const Offset(0, -1000));
  await tester.pumpAndSettle();
}
await tester.drag(list, const Offset(0, 700));
await tester.pumpAndSettle();
expect(find.byType(Section, skipOffstage: false), findsOneWidget);
expect(repository.loads, loads); // a reload would show the empty state first
```

Gotchas found while writing it:
- One long `drag(Offset(0, -5000))` did not reach the end: the lazy list's estimated max extent grows while scrolling. Drag several times.
- Finders skip offstage widgets by default, and children in the cache area count as offstage. Pass `skipOffstage: false` when checking whether a section is mounted.
- Check that the test fails without the fix: if a tall following child keeps the section mounted, the test passes for the wrong reason.
