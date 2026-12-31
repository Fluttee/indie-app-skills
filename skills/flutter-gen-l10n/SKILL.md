---
name: flutter-gen-l10n
description: Localize a Flutter app with the standard gen-l10n (ARB files) and a Language setting that follows the device by default and falls back to English. Covers l10n.yaml, reading the saved language before the first frame, testable system locales, strings for code without a BuildContext (view models, tray, notifications, background handlers), keeping core free of UI text, ICU plural and apostrophe traps, splitting the work across parallel agents, right-to-left, tests that catch missing keys and overflow in every language, native Android and iOS text (per-app language, widgets, keyboard, notifications, string catalogs), and moving off the discontinued intl_utils / Flutter Intl plugin. Use when adding languages to a Flutter app, moving its hard-coded strings to ARB files, or replacing intl_utils.
---

# Flutter gen-l10n with a Language setting

Checked 2026-11-09 on Flutter 3.47.7, intl 0.20, an Android phone in Arabic (gen-l10n from `flutter_localizations`, `intl`), Riverpod 3. 13 languages: en, vi, zh, es, pt, fr, de, ja, ko, ru, hi, id, ar.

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

- Generated code can be gitignored; `flutter test` and builds run gen-l10n first, `flutter analyze` does not (checked 2026-12-09, Flutter 3.50.1). After a pull or rebase that adds ARB keys, analyze reports the new getters as undefined until `flutter gen-l10n` runs. CI that analyzes needs `flutter gen-l10n` before it.
- Put `en` first in the supported list (`preferred-supported-locales: [en]` in `l10n.yaml`): Flutter's default locale resolution falls back to the first supported locale, and gen-l10n sorts the list alphabetically.
- Default resolution matches by language when the country does not match: pt-PT gets the `pt` file, zh-TW gets `zh`. Name the file's variant in the language list (Português (Brasil), 简体中文) if that matters.
- **Chinese by script** (checked 2026-12-13, Flutter 3.50, unit and widget tests): ship `app_zh.arb` (Simplified, also the fallback for any `zh`) and `app_zh_Hant.arb`. The generated lookup returns the Hant class for `Locale.fromSubtags(languageCode: 'zh', scriptCode: 'Hant')`. A custom resolver must map by script first, then by region when the system gives none: `zh_TW`, `zh_HK`, `zh_MO` (Android often sends no script) go to Hant, `zh_CN`, `zh_SG`, `zh-Hans-*` and bare `zh` to Simplified. Save the setting as `zh_Hant` (language plus script) and build the locale with `Locale.fromSubtags`, not `Locale(code)`; a picker that compares only `languageCode` shows the wrong row as checked.
  - Which one first: when the app is not sold in China mainland (App Store China needs a game license for games with in-app purchases; Google Play is not there), most Chinese readers left are in Taiwan, Hong Kong and Macau, who read Traditional. Do Traditional first, Simplified second (Singapore, Malaysia).
  - iOS folders are `zh-Hans.lproj` and `zh-Hant.lproj`, in `CFBundleLocalizations` and the project's `knownRegions` (quoted, `"zh-Hant"`, because of the dash).
  - Not verified: intl's `DateFormat` given `'zh_Hant'` (from `Localizations.localeOf(context).toString()`) has no data under that name and is expected to fall back to `zh`. Month, day and weekday characters are the same in both scripts, so it should not show.
- `build/l10n_untranslated.json` lists keys a language lacks; empty means complete.

## 2. The Language setting

- Store `null` for System, else a language code. `MaterialApp(locale: null)` follows the device; any other value forces it.
- Save the code with its case (`zh_TW`). Country matching is case-sensitive: `Locale('zh', 'tw')` resolves to `zh`, so a lowercased saved code shows the base language after a restart, with no error (checked 2026-11-23, Flutter 3.50.1, `basicLocaleListResolution`).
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
- Do not put `=1{...}` and `one{...}` in the same plural: gen-l10n maps both to the same `one` case and only one survives (seen 2026-11-09 in de, hi and ru drafts). Pick one. gen-l10n prints "The plural part specified below is overridden by a later plural part" for it (Flutter 3.50.1, 2026-12-01). In ru, `one` already covers 1 (and 21, 31): write the 1 case there.
- Two plurals in one message (`{a, plural, ...} {b, plural, ...}`) generate fine (Flutter 3.50.1, 2026-12-01).
- A lone ASCII `'` starts ICU quoting and can swallow a `{placeholder}`. Use the typographic `’` in text (French `l’image`).
- Placeholders of a plural need `"type": "int"` in the template's `@key`.
- A percent built in code (`'$score%'`) is wrong in some languages. `intl`'s own patterns (0.20, read 2026-12-31): tr puts the sign first (`%98`), de, fr, es and ru put a no-break space before it, en, it, pt and id have none. Use one ARB key with the number as placeholder (`percentValue`) everywhere, count-up animations and `Semantics` labels too, and search for `}%'` to find the rest. One app ships the tr order and keeps the sign tight in the others.
- Add an `@key` `description` for every one-word label, verb vs noun, and what a placeholder holds: translators (human or model) read it.

## 7. Many agents on one template

The template ARB is one big shared file, so parallel edits clash. Give each agent its own fragment file (flat ARB JSON) and a small merge script that rebuilds `app_en.arb` from a base file plus all fragments, reports duplicate keys with different text, then runs `flutter gen-l10n`. A `--only a,b` flag lets one commit hold only some areas. Translators each write only their own `app_<code>.arb`, in the template's key order.

A script that adds keys must not `json.load` and `json.dump` an ARB that people format by hand (one-line `@key` blocks): the round trip rewrites every line and buries the real change in a diff of thousands of lines (seen 2026-11-30). Insert the new lines as text before the closing `}` (add a comma to the old last key), and only replace the exact line of a renamed value. Parse the result once to check it is still valid JSON.

## 8. Right-to-left

- `Positioned` with `left`/`right`, `EdgeInsets.only(left:)` and `Alignment.centerLeft` do not mirror. Use `PositionedDirectional(start:, end:)`, `EdgeInsetsDirectional`, `AlignmentDirectional`.
- Symmetric padding and `left: 0, right: 0` need no change.
- User content (a copied text, a web page's title, Markdown) takes the UI's direction unless told otherwise: an English line in an Arabic UI gets its final period and its ellipsis on the wrong side. Set `textDirection:` from the content itself: `intl`'s `Bidi.estimateDirectionOfText(text)` (counts words; numbers and URLs count as weak LTR; `UNKNOWN` when nothing is strong, then keep the UI's). Sample the first ~1000 characters of a long text. For a Markdown or HTML widget, wrap it in a `Directionality`, and make its blockquote border `BorderDirectional(start:)`.
- Numbers with Latin units or an `×` inside an RTL sentence reorder: "339 KB" shows "KB 339", "1932 × 1804" shows "1804 × 1932". Wrap the value in a left-to-right isolate (`\u2066` ... `\u2069`) only when `Bidi.isRtlLanguage(localeName)`, so LTR strings and their tests stay the same. Pass `W × H` as one `{dimensions}` String placeholder built in code, not as `{width} × {height}` in each ARB.
- User text interpolated into a translated sentence (a snack bar "Sending “…”"): wrap it in a first-strong isolate (`\u2068` ... `\u2069`) in RTL languages.
- Write these characters as `'\u2066'` escapes: a literal one in Dart source raises the analyzer warning `text_direction_code_point_in_literal`.
- Widget tests that find text do not see reordering: look at RTL on a device (found these there, not in tests).

## 9. Tests worth having

- **Key parity**: read every `lib/l10n/app_*.arb` from disk, drop keys starting with `@`, and compare the set with English. Both missing and extra keys fail.
- **Every language renders**: pump a long screen (Settings) in each language at a narrow width (360 px). A RenderFlex overflow fails a widget test on its own, but only for what is laid out:
  - make the view tall enough and assert the list's `ScrollableState.position.maxScrollExtent` is 0, so nothing stays unbuilt below the view
  - pump `const SizedBox()` between languages, so a new `ProviderScope` reads the saved language again
  - the test font (Ahem) has one width per character, so this catches long strings, not real glyph widths
- Existing tests that find English text keep passing when the English stays exactly the same.
- **Sweep the whole suite per language** after adding languages (checked 2026-11-26, Flutter 3.50.1): change the default `locale` of the shared pump helper to `de`, then `ru`, `fr`, `hi`, run all tests, and search the output for `overflowed by` with the `Row:file:///...` line under it. Tests that find English text fail and can be ignored. Overflows still show up, mostly in the existing "fits at 320dp / 2x text" tests. Restore the helper afterwards. Typical fixes:
  - a button beside an `Expanded` text: cap it at a share of the row (`LayoutBuilder`, `maxWidth: constraints.maxWidth * 0.45`) with a one-line ellipsized label
  - `Text + Spacer + Text` (dates such as `DateFormat.MMMd` give "26. Nov." in de): two `Flexible` ellipsized texts with `spaceBetween`
  - a one-word button label (ru "Отправить") cannot wrap, as Flutter does not hyphenate, and an ellipsis cuts the only word: put it under the cap in `FittedBox(fit: BoxFit.scaleDown)` so it shrinks only when it does not fit (checked 2026-12-04, Flutter 3.50, widget test at text scale 2 on 360 px)
  - a row of icon buttons with names under them (a toolbar, a power-up bar) laid out with `spaceAround`: each name widens its column until the row overflows (de "Rückgängig", es "Deshacer"). Give each button an `Expanded` cell and put its one-line name in `FittedBox(fit: BoxFit.scaleDown)`. On a tablet the cells spread over the whole row, so keep the row inside the app's max content width (checked 2026-12-13, Flutter 3.50)
  - `Spacer` then Skip and Next buttons: swap the `Spacer` for `Expanded(child: Align(alignment: AlignmentDirectional.centerEnd, child: FittedBox(fit: BoxFit.scaleDown, child: Row(mainAxisSize: MainAxisSize.min, ...))))`. The buttons shrink only in the language that needs it. Their tap area shrinks with them, so shorten the word if it shrinks a lot
  - a trailing value in a settings row ("Bahasa Indonesia" beside "Bahasa"): the title is `Expanded` and gets the width left over, so a long value squeezes it to one letter per line. Cap the value (`ConstrainedBox(maxWidth: ...)`, one line, ellipsis)
- **Keep the sweep in the suite**: let the large-text tests loop over `AppLocalizations.supportedLocales` instead of a hand-picked list. A list of three (en, de, ar) missed a Russian overflow that the full list caught at once; 13 languages took the large-text tests from about 30 s to 100 s (checked 2026-12-04)
- A test that catches its own overflow with `expect(tester.takeException(), isNull)` prints no widget path. Comment that line out for one run to get the `Row:file:` location.

## 10. Before and after adding languages

- **The bundled font must have the script.** A display font bundled for its look (rounded game fonts and the like) often has only Latin, and maybe Vietnamese or Devanagari. Text in a script it lacks falls back to a system font, so a Japanese or Russian UI is drawn in two fonts. Check before choosing the languages: `python3 -c "from fontTools.ttLib import TTFont; m=TTFont('assets/fonts/X.ttf').getBestCmap(); print([c for c in 'ãçßœİışğДあ한中' if ord(c) not in m])"`. Do the languages the font covers first, and decide how to handle the others (system font, or an extra font per script) before you translate them. Checked 2026-12-13: Baloo 2 has Latin Extended (es, pt, de, fr, it, id, tr) but no Cyrillic, kana, Hangul or Han.
  - The cheap option is no extra font: Flutter falls back per glyph to the system font (iOS Hiragino, Apple SD Gothic Neo, PingFang; Android Noto CJK and Roboto), and digits and Latin letters stay in the bundled font. Bundled CJK fonts cost about 3 to 10 MB per weight per script. Not verified on devices yet: how the heavy weights (700, 800) look in the fallback (Android may fake bold) and how the baselines line up next to the display font. Widget tests have no CJK font, so only device screenshots show it. If the look is not good enough, bundle one rounded weight for the script that needs it (Cyrillic: Nunito, a few hundred KB, as `fontFamilyFallback`).
- **A longer language list in a bottom sheet**: past about 12 languages the last rows sit below a 740 px test view. A test that taps one needs `tester.ensureVisible(...)` and `pumpAndSettle()` first, or the tap misses with only a warning.
- **A title between two icon buttons** (a screen header in a `Row` with `spaceBetween`) overflows with a long translation (ru "Ежедневная #12" on 360 px). Wrap it in `Flexible(child: FittedBox(fit: BoxFit.scaleDown, child: ...))`, and shorten the translation if it shrinks a lot (checked 2026-12-13, Flutter 3.50).
- **Store listings follow the build that has the language.** On the App Store, a version's localizations cannot be edited while it is Waiting for Review: changing them means pulling the build from review (only Promotional Text can be edited at any time). On Play, a translated listing goes live as soon as it is approved, so it can advertise a language the live build does not have yet. Write the listing files in the repo now, and paste them in with the next version. Fix the line in the old listings that names the languages, and the "What's new" text, at the same time.
- A store shows the default language's screenshots for a language that has none. Localized screenshots are an improvement, not a blocker.

## 11. Moving from intl_utils

`intl_utils` and the Flutter Intl plugins are discontinued (October 2026). The migration keeps the `intl_*.arb` files. Read [references/migrate-from-intl-utils.md](references/migrate-from-intl-utils.md) before switching. It covers placeholders sorted alphabetically (silent swapped arguments), translated placeholder names that gen-l10n rejects, the base-language file rule, keeping `S.current` and runtime overrides, and widget tests with deferred loading.

### Shipping only some languages from one source

A build tool can drop languages before the build: delete the ARB files that are not wanted, then run `flutter gen-l10n` in that package (checked 2026-12-25, Flutter 3.50, deferred loading).

- Keep the template ARB, and the base file of every kept variant (`pt` for `pt_BR`). Without the base the command fails and leaves the old generated files as they were.
- `flutter gen-l10n` needs no `pub get` first.
- A build script that still runs `intl_utils:generate` on a gen-l10n source exits 0 and changes no translation in use, so the app silently ships every language. Check the generated locale list, not the exit code.
- The generated file of a dropped language can stay on disk: nothing imports it.

## 12. Not covered by gen-l10n

- Native texts: Android `res/values-<code>/strings.xml` with the per-app language (Android 13), iOS string catalogs in the app and each extension. Services, widgets and a keyboard do not get the per-app language on their own: see [references/native-text.md](references/native-text.md)
- Server auth errors: map the error's code to ARB keys, then the plain message for older servers that send no code, and keep the server's words for anything unknown. For Supabase Auth (`AuthException.code`, `gotrue` 2.18): `invalid_credentials`, `otp_expired`, `over_email_send_rate_limit`, `over_request_rate_limit`, `weak_password`, `same_password`, `email_address_invalid`, `signup_disabled`, `user_banned`, `reauthentication_needed`, `session_expired` / `session_not_found` / `refresh_token_not_found`. Old-server messages: "Invalid login credentials", "Token has expired or is invalid", "Signups not allowed…". Checked by unit tests 2026-11-09; not every code checked against a live server. Callers that branch on the raw message (a resend wait, an hourly email limit) must still see the exception, not the mapped text
- A placeholder name stored on the server (a device saved as "Unknown Device" when the OS gives none): keep the stored English value, as other devices and languages read it, as one constant in domain. Translate it at display in every path: lists, dialogs (a rename field's hint too), notifications, native widgets fed from Dart, and the background push handler (pass it a `String Function(String)` so the service stays free of l10n)
- A notice already on screen keeps its language until it is rebuilt. A view model that stores the text: keep how to word it (the enum, or a `String Function(AppLocalizations)`) and re-word it from a `ref.listen` on the localizations provider, only while the shown text is still the one it made (not a server's words). Generated sample rows: rebuild them with the time they were first made, keeping pins and deletions by id
- A web page the app serves (an OAuth loopback page): set `<html lang dir>`. `AppLocalizations.localeName` uses `_` (`pt_BR`); HTML wants `-`

Not verified yet: OS setting labels quoted in text (for example iOS keyboard Full Access) in each language on real devices. macOS Login Items names per locale: see `macos-login-items-path`.
