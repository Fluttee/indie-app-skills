---
name: flutter-html-hidden-marks
description: Show a short text with <b>, <i>, <u> or <s> marks that stay invisible until a flag turns them on, using one HtmlWidget from flutter_widget_from_html_core with customStylesBuilder. Covers the style order, why "font-weight: normal" does not hide <b>, why the marks do not appear when the flag flips on a mounted widget unless rebuildTriggers lists it, and why marked strings look different from plain ones under the system Bold Text setting. Use when text must look plain at first and gain emphasis later (a quiz answer revealed after picking, a spoiler, a hint).
---

# Marks that show only after a flag

Goal: one string such as `Xe <b>trên 28 chỗ</b>, <u>xe buýt</u>.` that reads exactly like plain text while a flag is off, and shows the bold and underline once it is on. Same widget, same layout, so nothing shifts when the marks appear.

Checked on flutter_widget_from_html_core 0.17.4 with Flutter 3.50 stable (2026-11-17, Bold Text part 2026-12-13), in widget tests.

## How

```dart
class MarkedText extends StatelessWidget {
  const MarkedText(this.text, {required this.revealed, this.style, super.key});

  final String text;
  final bool revealed;
  final TextStyle? style;

  static const _markTags = {'b', 'strong', 'i', 'em', 'u', 's', 'del'};

  @override
  Widget build(BuildContext context) {
    if (!text.contains('<')) return Text(text, style: style);
    // Text applies the system Bold Text setting, RichText does not.
    final boldText = MediaQuery.boldTextOf(context);
    final effective = boldText
        ? (style ?? const TextStyle())
            .merge(const TextStyle(fontWeight: FontWeight.bold))
        : style;
    final plain = {
      // A number, not "normal": see below.
      'font-weight': '${(effective?.fontWeight ?? FontWeight.normal).value}',
      'font-style': 'normal',
      'text-decoration': 'none',
    };
    return HtmlWidget(
      text,
      textStyle: effective,
      // Without this, flipping [revealed] reuses the cached tree.
      rebuildTriggers: [revealed, boldText],
      customStylesBuilder: (element) =>
          !revealed && _markTags.contains(element.localName) ? plain : null,
    );
  }
}
```

## Gotchas

- **Style order.** For each element the package applies the tag's default style (`<b>` sets bold), then `customStylesBuilder`, then the inline `style` attribute. Later wins, so the builder can undo a tag's default, but an inline `style="..."` in the data would override it. Keep the data to bare tags and validate it.
- **`font-weight: normal` is ignored.** The parser accepts only numbers and `bold`. Pass the numeric weight of the base style (`FontWeight.value`, e.g. `400`, or `700` when the whole text is already bold).
- **The flag must be a rebuild trigger.** `HtmlWidget` caches its built tree and rebuilds only when `baseUrl`, `buildAsync`, `enableCaching`, `html`, `renderMode` or `textStyle` change. A new `customStylesBuilder` closure does not count. If the flag flips on a widget that stays mounted (same key, same text, same style), the marks stay hidden. Add the flag (and any other input of the builder) to `rebuildTriggers`, or key the widget on it.
- **Test the flip, not two fresh widgets.** A test that pumps `revealed: false` and `revealed: true` as separate widgets passes even with the cache bug. Pump the same widget twice in one test and check the spans of the `RichText`.
- **Bold Text makes the two paths differ.** `Text` merges `FontWeight.bold` when `MediaQuery.boldTextOf(context)` is true (iOS Settings > Accessibility > Bold Text). `HtmlWidget` draws with a bare `RichText`, which skips that step. So with the setting on, plain strings turn bold and marked strings stay regular, and in a quiz that points at the marked (often correct) answer. Merge bold into the `HtmlWidget` base style when `boldTextOf` is true, as above. Test it by wrapping the widget in `MediaQuery(data: MediaQuery.of(context).copyWith(boldText: true))` and checking that no span of either path is regular. Seen on iOS (2026-12-13). Android's bold text setting not checked.
- **Text without `<` can stay a plain `Text`.** This keeps semantics and layout of untouched strings identical. Whitespace inside HTML collapses, so do not rely on double spaces or newlines in marked strings.
- **Emphasis on already bold text.** When the base style is bold, a `<b>` mark does not stand out. Better drop the bold base style once the marks show than switch the mark to underline.
- **Underline next to strikethrough.** If one text marks the right part and another text marks a wrong part, underline and strikethrough look alike at a glance. Use bold for the right part and strikethrough for the wrong part (UX choice, 2026-11-18, not user tested).

## Data guard

Validate marked strings at build time: allow only bare `<b>`, `<i>`, `<u>`, `<s>` (no attributes, no nesting, balanced), reject `&` and any stray `<` or `>`, and check that the text with tags stripped equals the original wording.
