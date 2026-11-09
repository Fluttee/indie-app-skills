---
name: flutter-gen-l10n
description: Localize a Flutter app with the standard gen-l10n (ARB files) and a Language setting that follows the device by default and falls back to English. Covers l10n.yaml, reading the saved language before the first frame, testable system locales, strings for code without a BuildContext (view models, tray, notifications, background handlers), keeping core free of UI text, ICU plural and apostrophe traps, splitting the work across parallel agents, right-to-left, and tests that catch missing keys and overflow in every language. Use when adding languages to a Flutter app or moving its hard-coded strings to ARB files.
---

# Flutter gen-l10n with a Language setting

Checked 2026-11-09 on Flutter 3.47.7 (gen-l10n from `flutter_localizations`, `intl`), Riverpod 3. 13 languages: en, vi, zh, es, pt, fr, de, ja, ko, ru, hi, id, ar.

## 1. Setup

`pubspec.yaml`: `flutter_localizations: {sdk: flutter}`, `intl: any`, and `flutter: generate: true`.

`l10n.yaml`:

```yaml
arb-dir: lib/l10n
template-arb-file: app_en.arb
output-dir: lib/l10n/generated   # in lib, the synthetic package is gone
nullable-getter: false           # AppLocalizations.of(context) is not nullable
untranslated-messages-file: build/l10n_untranslated.json
```

- Generated code can be gitignored; `flutter test`, `flutter analyze` and builds run gen-l10n first. CI that runs `dart analyze` alone needs `flutter gen-l10n` before it.
- Put `en` first in the supported list: Flutter's default locale resolution falls back to the first supported locale.
- Default resolution matches by language when the country does not match: pt-PT gets the `pt` file, zh-TW gets `zh`. Name the file's variant in the language list (Português (Brasil), 简体中文) if that matters.
- `build/l10n_untranslated.json` lists keys a language lacks; empty means complete.

## 2. The Language setting

- Store `null` for System, else a language code. `MaterialApp(locale: null)` follows the device; any other value forces it.
- Read the saved language **before `runApp`** (await a `loaded` future on the view model through a `ProviderContainer`, then `UncontrolledProviderScope`). Otherwise the first frame is English and then switches.
- Name each language in itself in the list (Deutsch, 日本語, العربية), so a user lost in the wrong language finds their own.

## 3. System locales you can test

- Read `WidgetsBinding.instance.platformDispatcher.locales`, not `PlatformDispatcher.instance.locales`: in a widget test only the binding's dispatcher takes `tester.platformDispatcher.localesTestValue`.
- Follow changes while running with a `WidgetsBindingObserver.didChangeLocales`.
- A pure-Dart test of a view model that reads it needs `TestWidgetsFlutterBinding.ensureInitialized()` at the top of `main()`.
- A test of a locale change while running is easier as a plain `test` plus `pumpEventQueue()`: under `testWidgets`, a Riverpod refresh timer can stay pending and fail the test.

## 4. Strings without a BuildContext

- Widgets: an extension `context.l10n` that falls back to `lookupAppLocalizations(const Locale('en'))` when no `Localizations` is above, so bare widget tests still work.
- View models, tray menu, notifications: a provider that returns `lookupAppLocalizations(currentLocale)`, rebuilt when the setting or the system language changes.
- Background handlers (push in a background isolate, notification replies) have no app state: read the saved language from storage with a short timeout (1 s), else the system language, else English.

## 5. Keep UI text out of core

Core and domain return an enum or a kind (a rule broken, a notice, a result), never a sentence. Presentation maps it to text. A small "texts" class passed into a service (tray labels, notification titles) keeps the service free of `AppLocalizations` and testable.

## 6. ICU traps

- One key per full sentence with placeholders; never concatenate translated pieces (word order changes).
- Plurals per CLDR: ru `one few many other`, ar `zero one two few many other`, fr/es/pt/de/hi `one other`, zh/ja/ko/vi/id `other` only. Every plural keeps `other`.
- Do not put `=1{...}` and `one{...}` in the same plural: gen-l10n maps both to the same `one` case and only one survives (seen 2026-11-09 in de, hi and ru drafts). Pick one.
- A lone ASCII `'` starts ICU quoting and can swallow a `{placeholder}`. Use the typographic `’` in text (French `l’image`).
- Placeholders of a plural need `"type": "int"` in the template's `@key`.
- Add an `@key` `description` for every one-word label, verb vs noun, and what a placeholder holds: translators (human or model) read it.

## 7. Many agents on one template

The template ARB is one big shared file, so parallel edits clash. Give each agent its own fragment file (flat ARB JSON) and a small merge script that rebuilds `app_en.arb` from a base file plus all fragments, reports duplicate keys with different text, then runs `flutter gen-l10n`. A `--only a,b` flag lets one commit hold only some areas. Translators each write only their own `app_<code>.arb`, in the template's key order.

## 8. Right-to-left

- `Positioned` with `left`/`right`, `EdgeInsets.only(left:)` and `Alignment.centerLeft` do not mirror. Use `PositionedDirectional(start:, end:)`, `EdgeInsetsDirectional`, `AlignmentDirectional`.
- Symmetric padding and `left: 0, right: 0` need no change. Content shown as the user wrote it (Markdown, a copied text) follows its own direction.

## 9. Tests worth having

- **Key parity**: read every `lib/l10n/app_*.arb` from disk, drop keys starting with `@`, and compare the set with English. Both missing and extra keys fail.
- **Every language renders**: pump a long screen (Settings) in each language at a narrow width (360 px). A RenderFlex overflow fails a widget test on its own, but only for what is laid out:
  - make the view tall enough and assert the list's `ScrollableState.position.maxScrollExtent` is 0, so nothing stays unbuilt below the view
  - pump `const SizedBox()` between languages, so a new `ProviderScope` reads the saved language again
  - the test font (Ahem) has one width per character, so this catches long strings, not real glyph widths
- Existing tests that find English text keep passing when the English stays exactly the same.

## 10. Not covered by gen-l10n

- Native texts: iOS `InfoPlist.strings` per `.lproj` (permission prompts, Shortcuts, widgets), Android `res/values-<code>/strings.xml` (widgets, notification channels set natively)
- Server messages (auth errors) and names stored on the server
- A notice already on screen keeps its language until it is rebuilt; build text from the enum at display time, not when the event arrives

Not verified yet: OS setting labels quoted in text (for example macOS Login Items, iOS keyboard Full Access) in each language on real devices.
