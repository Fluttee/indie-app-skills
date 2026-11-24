# Moving from intl_utils (Flutter Intl) to gen-l10n

Checked 2026-11-23 on Flutter 3.50.1, intl 0.20. Test app: 88 ARB files, about 1,360 keys, about 3,100 call sites.

## Why move

- Localizely discontinued `intl_utils` and the Flutter Intl IDE plugins in October 2026. The last release is 2.8.17 and pub.dev marks the package discontinued. Their guide: <https://localizely.com/blog/flutter-intl-to-gen-l10n/>.
- On Flutter 3.47 and later, its `l10n.dart` imports `package:flutter/material.dart`, which is now deprecated. That is only an info-level warning today, but it will break once material leaves the SDK, and no fix will come.
- gen-l10n ships with Flutter and imports only `flutter/widgets.dart`.
  - On 3.50.1 its optional `localizationsDelegates` list still names `GlobalMaterialLocalizations` and `GlobalCupertinoLocalizations` (info-level deprecation).
  - Do not use that list. Register your own delegates.

## Config that keeps the old API

```yaml
arb-dir: lib/l10n
template-arb-file: intl_en.arb   # keep the intl_ names, no renames
output-dir: lib/generated/l10n
output-class: S                  # or a different name, see "Keeping S.current"
nullable-getter: false           # S.of(context) stays non-null
use-deferred-loading: true       # same as intl_utils use_deferred_loading
preferred-supported-locales: [en]
```

- Keep `preferred-supported-locales: [en]`. gen-l10n sorts locales alphabetically, so `af` would come first, and an unsupported device language would show Afrikaans instead of English. intl_utils put the main locale first.
- `S.delegate.supportedLocales` becomes `S.supportedLocales`. Keeping a wrapper avoids this rename (see "Keeping S.current").

## Data problems gen-l10n catches (intl_utils did not)

Run `flutter gen-l10n` on a copy of the ARB files first. Each of these stopped generation:

| Error | Cause | Fix |
|---|---|---|
| `ICU Lexing Error: Unexpected character` | A machine translation translated the placeholder name (`{값}` for `{value}`). intl_utils showed the raw braces to users | Put the English placeholder name back |
| `ICU Syntax Error` | Broken braces (`{count {count}`) | Fix the text |
| `Arb file for a fallback, pt, does not exist` | `pt_BR` and `pt_PT` with no `pt` | Add `intl_pt.arb`. To keep the old fallback, copy the variant that came first in the old supported list |

## Silent bug: argument order

- intl_utils orders method parameters by where they appear in the text. For untyped placeholders with no `@key` metadata, gen-l10n sorts them alphabetically.
- Example: `"{keyword} ({count} items)"` becomes `(Object count, Object keyword)`.
- Every parameter is `Object`, so old call sites still compile but show swapped values.
- Fix: for each key with 2 or more placeholders, add `"@key": {"placeholders": {"keyword": {}, "count": {}}}` to the template, in text order. gen-l10n keeps the metadata order.
- Find them by diffing method signatures between the old and new generated class. In the test app, 7 keys of about 1,360 were affected.
- Tools that read the template ARB must now skip every `@` key, not only `@@locale`. Otherwise they will send the metadata map to translation.

## Keeping `S.current` and runtime overrides

gen-l10n has no `S.current`, no `S.load`, and one subclass per locale. If the app uses those, or overrides strings at runtime:

- Generate the gen-l10n class under another name (`output-class: AppL10nBase`).
- A small script reads that generated abstract class and writes a concrete `S`:
  - Read the getters `String get key;` and the methods `String key(...);`. Parameter lists can span several lines.
  - Each member calls the base, through an override hook if you need one.
  - Add `of`, `maybeOf`, a static `current` set in the delegate's `load`, `delegate`, and `delegate.supportedLocales`.
- Make the script fail when its key set differs from the template ARB. Then a regex miss, or a forgotten `flutter gen-l10n` run, is an error rather than a missing string.
- Run both steps from one script (`flutter gen-l10n && dart run tool/generate_s.dart`). Document that `flutter gen-l10n` alone is not enough.
- Set `Intl.defaultLocale = base.localeName` in `load` if the old code relied on intl_utils setting it.
- No runtime overrides? Skip the script. Keep `output-class: S` and write a small custom delegate whose `load` awaits `S.delegate.load(locale)` and stores the result in a static `current` on another class. Then rename the `S.current` call sites. A small package with about 30 call sites took one regex pass.
- gen-l10n has no `S.maybeOf`. Use `Localizations.of<S>(context, S)` where null is expected.
- Packages that accepted every locale through intl_utils: in the custom delegate, return `true` from `isSupported` and load `Locale('en')` when `S.delegate.isSupported(locale)` is false. gen-l10n's own lookup throws for an unknown language.
- Drop `multiple_localization` and similar packages that merged several intl_utils message tables. Each gen-l10n class is independent.

## Tests

- With deferred loading, a widget test that pumps `Localizations` never finishes loading under fake async. Pump inside `tester.runAsync`, then `await tester.runAsync(() => Future<void>.delayed(Duration.zero))` and `tester.pump()`.
- Worth asserting:
  - `supportedLocales.first == Locale('en')`
  - one key with 2 placeholders formats in text order
  - a country locale (`pt_BR`, `zh_TW`) loads its own file
  - an override replaces both a getter and a method with arguments

## Not verified yet

- Whether `flutter pub get` or `flutter run` of the root app regenerates gen-l10n output for a path-dependency package. Treat it as no, and commit the generated files.
