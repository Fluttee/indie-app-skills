# Flutter 3.50 / Dart 3.14: material_ui migration and Android toolchain

Checked 2026-11-12 with Flutter 3.50.0, Dart 3.14.0, Xcode 27.1. Verified means: `flutter analyze` clean, iOS simulator build and Android debug APK build pass. An Android release app bundle (R8) also builds. Runtime behavior of the legacy-type boundary and of the release build on a device were NOT verified.

## material_ui / cupertino_ui

`package:material_ui` and `package:cupertino_ui` replace `package:flutter/material.dart` and `cupertino.dart`. They declare their own classes (`ThemeData`, `ThemeMode`, `TextTheme`, `InputDecoration`, `InputBorder`, `Material`, `Theme`...). These are different types from the `flutter/material` ones, so mixing them is a compile error.

- `material_ui` 1.11.0 and `cupertino_ui` 1.1.6 need `sdk: ^3.13.0` and `flutter: ">=3.47.0"`. A published package that depends on them should declare a caret constraint and raise its own `environment`, not `any`.
- Declare `flutter_localizations` as `sdk: flutter`. `flutter_localizations: any` makes `pub get` look for it on pub.dev and fail.
- Ambiguous import: both `flutter_localizations` and `material_ui` / `cupertino_ui` export `GlobalMaterialLocalizations` and `GlobalCupertinoLocalizations`. Take those two from `material_ui` / `cupertino_ui`, and import only what is missing from `flutter_localizations`:
  ```dart
  import 'package:flutter_localizations/flutter_localizations.dart'
      show GlobalWidgetsLocalizations;
  ```
  Generated localization files (custom locales delegates) need the same fix.
- `intl_utils` 2.8.17 (checked 2026-11-12) still writes `import 'package:flutter/material.dart';` into the generated `l10n.dart`, so `flutter analyze` reports it as deprecated. Until `intl_utils` supports `material_ui`, rewrite the import in the same script that runs the generator, so a later regenerate does not bring it back (verified: analyze clean after regenerate):
  ```sh
  dart run intl_utils:generate
  perl -0pi -e "s|import 'package:flutter/material.dart';\nimport 'package:intl/intl.dart';\n|import 'package:intl/intl.dart';\nimport 'package:material_ui/material_ui.dart';\n\n|" <generated-dir>/l10n.dart
  ```
  Any other script that regenerates localizations must call that script, not `intl_utils:generate` directly.
- Packages already migrated (checked 2026-11-12): `dropdown_search` 8.1.0, `adaptive_theme` 3.8.0, `google_fonts` 9.0.0 (`GoogleFonts.getTextTheme` takes and returns the `material_ui` `TextTheme`). Bump these instead of converting types.
- Packages still on `flutter/material` (checked 2026-11-12): `flutter_stripe` 14.x (`SetupPaymentSheetParameters.style` is the legacy `ThemeMode`), `country_pickers` 3.0.1, `intl_phone_number_input`. For values passed into them, build the legacy type at the call site:
  ```dart
  // <package> still uses the legacy Material InputDecoration.
  // ignore: deprecated_member_use
  import 'package:flutter/material.dart' as legacy show InputDecoration;
  ...
  searchInputDecoration: legacy.InputDecoration(hintText: ...),
  ```
  There is no built-in converter. When an existing `material_ui` value must be passed, write a small mapper that copies the fields actually used (for `InputDecoration`, map each `InputBorder` subtype too).
- Not verified: legacy widgets inside these packages (`TextField`, `InkWell`) look up a legacy `Material` / `Theme` ancestor. Without one, debug shows "No Material widget found" and the widget may ignore the app theme or dark mode. Open each such screen in light and dark mode before release.
- Packages inside the repo (path dependencies, submodules) keep their own `pubspec.lock`: run `flutter pub get` in each after a bump, or the analyzer reports errors from the old version.
- Localizations (verified 2026-11-12 in widget tests): `flutter gen-l10n` on 3.50 still generates `localizationsDelegates` with the `flutter_localizations` delegates. A `material_ui` `MaterialApp` then only has its English default, so any other locale throws "No MaterialLocalizations found" (`AppBar`, `SelectionArea`) and reports that no Material or Cupertino delegate supports the locale. English-only tests pass. Fix: one shared list used by every `MaterialApp`:
  ```dart
  const appLocalizationsDelegates = <LocalizationsDelegate<dynamic>>[
    ...AppLocalizations.localizationsDelegates,
    ...GlobalMaterialLocalizations.delegates, // from material_ui: Material, Cupertino, widgets
  ];
  ```
  Test it: pump each app language and expect `tester.takeException()` to be null, plus one translated string (`MaterialLocalizations.of(context).cancelButtonLabel` is `Abbrechen` in `de`, `Huỷ` in `vi`, not `Hủy`).
- The generated `app_localizations.dart` still imports `flutter_localizations`, so `dart analyze` shows `deprecated_member_use` infos on its `GlobalMaterialLocalizations.delegate` and `GlobalCupertinoLocalizations.delegate` lines (checked 2026-11-13, Flutter 3.50.0). Keep `flutter_localizations` (the generated file needs it) and exclude the generated files under `analyzer: exclude:` (for example `<l10n-dir>/app_localizations*.dart`).
- `dart fix --apply --code=migrate_design_widgets` may append `material_ui: any` at the end of `dependencies`, after unrelated comments. Move it and use a caret constraint.
- In a workspace of path packages, `dart fix --apply` (the migration and the import-tidy codes) also added every package a file imports but the pubspec does not list, as `<name>: any`: 15 to 45 lines per pubspec, including other path packages, `flutter_localizations: any`, and a dev dependency moved into `dependencies` (seen 2026-11-29, Flutter 3.50.1). `any` means pub.dev, so resolution breaks in a different package that pulls both: `every version of <a> from path depends on <x> from path and every version of <b> from path depends on <x> from hosted`. Copy each `pubspec.yaml` before `dart fix` and restore it after, then add only the deps you meant. Check with `git diff -- '*pubspec.yaml'`.
- `easy_localization` 3.0.8 `context.localizationDelegates` returns only the `flutter_localizations` (legacy) delegates, the same gap as gen-l10n. Add `GlobalMaterialLocalizations.delegate` from `material_ui` and `GlobalCupertinoLocalizations.delegate` from `cupertino_ui` to each `MaterialApp` (read from source and analyzed 2026-11-29; non-English runtime not tested).
- Widget tests: `find.byType(SelectableText)` (or any type) from `material_ui` does not find a widget that a legacy package builds, because the types differ. `flutter_markdown` 0.7.7+1 renders the legacy `SelectableText`, so a test that reads the text gets an empty string. Find the legacy type: `import 'package:flutter/material.dart' as legacy show SelectableText;` with `// ignore: deprecated_member_use`, then `find.byType(legacy.SelectableText)` (verified 2026-11-29).
- A root widget from a legacy package (for example `macos_ui` 2.2.2 `MacosApp`, which builds a legacy `CupertinoApp`) takes legacy `ThemeMode` / `VisualDensity`: build them with a `legacy.` prefix (`legacy.ThemeMode.values.byName(mode.name)`). Put the `material_ui` `Theme` above that root, so a bridge in its `builder` maps the app theme rather than the default one.
- `material_ui` marks `showDialog` and similar `@awaitNotRequired`, so `unnecessary_unawaited` infos appear. `dart fix --code=unnecessary_unawaited` left broken code (`showDialog(...),` then a lone `;`): fix those by hand. `dart format` reports them as parse errors.
- `MaterialUiCompatibilityBridge` (in `material_ui`, deprecated as a temporary utility) wraps a subtree in a legacy `Theme` mapped from the modern one (color scheme, text theme, platform, density only) and a `Localizations.override` with the legacy delegates. That override merges with the inherited delegates, and it adds a `Directionality` from the UI locale. So put any content-direction `Directionality` inside the bridge, and read the legacy theme from a `Builder` under it (`legacy.Theme.of(context)`). Verified with `flutter_markdown_plus` 1.0.12 (`MarkdownStyleSheet.fromTheme` takes the legacy `ThemeData`) and `flutter_widget_from_html_core` 0.17.4. Wrap only the subtree that needs it when one or two widgets need it. When legacy widgets sit across many screens (a pull-to-refresh header, phone inputs, pickers), put it in `MaterialApp.builder`, with the gaps below closed.
- Gaps of `MaterialUiCompatibilityBridge` at app root (verified 2026-11-12, Flutter 3.50.0, `material_ui` 1.11.0, widget tests):
  - The symptom without it: a legacy widget throws "No MaterialLocalizations found" in release too, so the screen stays blank (seen with `pull_to_refresh` 2.0.0 `MaterialClassicHeader`).
  - Default `delegates` are only the `flutter_localizations` ones. A locale the app supports through its own modern delegates (one Flutter does not ship) has no legacy Material or Cupertino localizations, so legacy widgets throw in that locale. Pass `delegates:` with legacy-typed copies of those delegates. Passing it replaces the defaults, so list the `flutter_localizations` ones too. The first supported delegate per type wins.
  - It gives no legacy `Material` and no legacy `ScaffoldMessenger`. Legacy `InkWell`, `IconButton`, `TextField` and `ListTile` throw "No Material widget found" (`ListTile` during build), and legacy `ScaffoldMessenger.of` throws. Put `legacy.ScaffoldMessenger(child: legacy.Material(type: legacy.MaterialType.transparency, child: ...))` inside the bridge. Legacy ripples then paint on that root `Material`, hidden behind opaque pages, but taps work. A legacy `showSnackBar` shows on a legacy `Scaffold`; with none on screen it asserts in debug.
  - A nested `MaterialApp` hides the bridge: give each `MaterialApp.builder` its own.
  - The bridge's `Localizations.override` reloads every inherited delegate, so an async app delegate adds one async load under the bridge (read from source, not measured).
- Migrated (checked 2026-11-12): `rfw` 2.0.0 (API unchanged), `pin_code_fields` 10.0.0+ (reads the `material_ui` `Theme`; `MaterialPinThemeExtension` goes on the `material_ui` `ThemeData`), `sms_autofill` 2.6.1 (fixes "No Material widget found" in `PinFieldAutoFill`). For a small package you fork, `dart fix --apply --code=migrate_design_widgets` inside it may only swap the imports (true for `pull_to_refresh`); do not `dart format` the whole fork in the same commit.
- More package status (checked 2026-11-12): `flutter_slidable` 5.2.0 is on `material_ui`. Still on `flutter/material`: `flutter_markdown_plus` 1.0.12, `flutter_widget_from_html_core` 0.17.4, `pretty_qr_code` 3.6.0, `multi_split_view` 3.6.2, `mobile_scanner` 7.5.0. The last three read no Material theme when given their own decoration or theme.
- Checked 2026-11-13: `go_router` 18.0.0 moves to `material_ui` (Flutter 3.44+). From 16.x, the only breaking change on the way (17.0.0) is that `ShellRoute` navigation now notifies the router's observers. `flutter_widget_from_html_core` 0.17.4 reads the legacy theme only for link color (`tag_a.dart`): bridge it only where the HTML has links. Without the bridge, links get the default theme's primary color. `pretty_qr_code` 3.6.0 reads its `PrettyQrTheme` extension from the legacy theme and falls back to defaults. `flutter_confetti` 0.9.2, `google_mobile_ads` 9.x and `flutter_dotenv` 6.0.1 import `flutter/material` but read no Material theme.
- An app that only used `flutter_localizations` for the three `Global*Localizations` delegates can use `localizationsDelegates: GlobalMaterialLocalizations.delegates` from `material_ui` (Cupertino, Material, widgets) and drop the `flutter_localizations` dependency. A fixed-locale app (for example `vi` only) needs this too. Otherwise it gets the same "No MaterialLocalizations found" crash.
- `dart fix --code=migrate_design_widgets` added the new packages as `material_ui: any` and `cupertino_ui: any` at the end of `dependencies`. In one case it left a file on `flutter/material.dart` (it used only `ScaffoldMessenger` and `BuildContext`) and the analyzer reported nothing for it. Run `rg -l "package:flutter/(material|cupertino).dart" lib test` afterwards.
- An app that pins `intl: ^0.19.x` blocks `material_ui`: with `material_ui: any`, pub silently resolves the placeholder `0.0.1`; with `^1.11.0` it fails with `material_ui >=0.0.2 depends on intl ^0.20.2`. Bump `intl` to `^0.20.2` first (`DateFormat` use unchanged in one app), then check the resolved version with `flutter pub deps --style=compact | rg material_ui` (checked 2026-11-13). Do not run a general `dart fix --apply` while `pub get` fails: it rewrote unrelated code against the old resolution.
- After the migration, `dart fix --apply <dir>` fixes the `directives_ordering` and `unnecessary_import` infos (for example a leftover `flutter/rendering.dart`). A comment right above an import (like `// ignore: deprecated_member_use`) moves with it.
- New debug error "ListTile background color or ink splashes may be invisible" (verified 2026-11-29, Flutter 3.50.1, in both the `material_ui` and the legacy `ListTile`). The tile paints its tile color and ink on the nearest `Material`. When a `ColoredBox` or a `DecoratedBox` with a color sits between them (a `Container(color: ...)` row stripe, a selected-card tint, a popup box), it reports the error. It runs only when the tile has `onTap` or `onLongPress`, or an opaque tile color, so `ExpansionTile` and `RadioListTile` trigger it too. Fix: put `Material(type: MaterialType.transparency, child: <tile or list>)` under the colored box. It paints nothing, so colors stay the same and the ink shows above the tint. One wrapper around a `ListView` covers all of its tiles. The error comes from wherever the tile is built: a builder that embeds a second app's widgets (for example a preview) shows the error from that app's code too.
- Tests after moving from intl_utils to gen-l10n, plus a legacy bridge (verified 2026-12-24, Flutter 3.50.4): a hand-written `S` wrapper over gen-l10n may have no public constructor, so `S()` in a test stops compiling. Load it with `await tester.runAsync(() => S.delegate.load(const Locale('en')))`. A widget test that pumps a legacy package (for example `reorderables`) needs the same bridge the app has at its root, or it throws "No MaterialLocalizations found" only in the test.
- `dependency_overrides` count only in the package where `pub get` runs. When a path package moves to a new major (seen with `google_fonts` 9 against a transitive `^8`), the app resolves with its root override while `pub get` inside each module fails. Repeat the override in every module that is resolved or tested alone (verified 2026-12-24).
- `flutter_lints` alone does not turn on `directives_ordering`, so `dart fix` leaves the swapped `material_ui` import out of order. Turn the rule on in `analysis_options.yaml`, run `dart fix --apply --code=directives_ordering`, then turn it off again if the project does not want it (checked 2026-11-13).

## Android: Gradle 9 / AGP 9

Flutter 3.50 refuses to build below Gradle 9.3.1, AGP 9.1.1, KGP 2.4.10 (Java 17), and warns below Gradle 9.5.0, AGP 9.3.1, KGP 2.4.20 (read from `DependencyVersionChecker.kt` in the Flutter tool, 2026-11-12). The `flutter create` template uses the warn level (AGP 9.3.1), not the newest version Flutter accepts. Verified 2026-11-12 with Gradle 9.5.0, AGP 9.3.3, KGP 2.4.20: debug APK and release app bundle build.

- AGP 9.3.0 and 9.3.1: a release build fails in `:<plugin>:lintVitalAnalyzeRelease` with `NoSuchMethodError: List.removeLast()` when Gradle runs on JDK 17 (Flutter's default `jdk-dir`). Debug builds pass. Fixed in AGP 9.3.2 (Google issue 522845800): use 9.3.2 or later. Flutter 3.50 accepts an AGP newer than its known 9.3.1 (trace log only). Do not turn release lint off to work around it. A project that already has `lint { checkReleaseBuilds = false }` hides this bug, so a passing release build there does not prove the AGP version is fine.
- The AGP version sets the minimum Android Studio for everyone who opens the project (checked 2026-11-12 on the Android Studio / AGP compatibility table): AGP 9.3 needs Android Studio Quail 2 (2026.1.2) or later. Panda 4 (2025.3.4) supports up to AGP 9.2. An older Android Studio reports the AGP version as incompatible when it syncs (not tested here). Before raising AGP above the Flutter minimum, check which Android Studio the team and customers use, and write the Android Studio minimum where the project lists its toolchain versions.

| Error | Cause | Fix |
|---|---|---|
| `defaultConfig contains custom resource values, but the feature is disabled` | AGP 9 turns `resValues` off by default | `android { buildFeatures { resValues = true } }` in the app module |
| `getDefaultProguardFile('proguard-android.txt') is no longer supported` (from a plugin) | AGP 9 rejects `proguard-android.txt` | Temporary: `android.r8.proguardAndroidTxt.disallowed=false` in `gradle.properties` until the plugin moves to `proguard-android-optimize.txt` |
| `Could not find method jcenter()` (from a plugin) | Gradle 9 removed `jcenter()` | Fix the plugin (fork): `jcenter()` to `mavenCentral()`, add `namespace '<package>'`, remove `package=` from its `AndroidManifest.xml`. Pin the fork by commit hash |

- Dotfile assets (`.env` for `flutter_dotenv`) are missing from the APK and AAB on Flutter 3.50 (verified 2026-11-12: same app, 3.47.7 packages `assets/flutter_assets/.env`, 3.50.0 does not). The build passes and `AssetManifest.bin` still lists the file, so the app fails only at runtime. Cause: since flutter/flutter#192488, AGP merges `flutter_assets` as a generated assets source and applies `androidResources.ignoreAssetsPattern`, whose default `!.svn:!.git:!.ds_store:!*.scc:.*:<dir>_*:!CVS:!thumbs.db:!picasa.ini:!*~` drops every `.*` file (and, not verified, `_*` directories). Before 3.50 Flutter copied the assets after the merge. iOS and macOS are not affected. Check with `unzip -l <apk> | rg 'flutter_assets/\.'`. Fix: in the app module, set the default pattern without `.*`:
  ```kotlin
  androidResources {
      ignoreAssetsPattern =
          "!.svn:!.git:!.ds_store:!*.scc:<dir>_*:!CVS:!thumbs.db:!picasa.ini:!*~"
  }
  ```
  Not reported upstream as of 2026-11-12.
- Web, not specific to 3.50: `flutter build web` keeps the dotfile at `build/web/assets/.env` (checked 2026-11-30, Flutter 3.50.1), but the `firebase.json` that `firebase init hosting` writes has `"ignore": ["firebase.json", "**/.*", "**/node_modules/**"]`, so a Firebase Hosting deploy leaves it out and `dotenv.load()` fails at runtime. Not verified with a real deploy. Fix: drop `**/.*` from `ignore`, or name the asset without a leading dot and pass that name to `dotenv.load(fileName: ...)`.
- Release builds lose resources that code reads only by name (`Resources.getIdentifier("<name>", "string", ...)`). AGP 9 sets `android.r8.optimizedResourceShrinking` to `true` by default (read from `BooleanOption` in the AGP 9.3.1 jar, 2026-11-13), and Flutter turns on `isShrinkResources` for release app builds. The old shrinker's safe mode kept resources whose names appear as string constants; the R8 shrinker removed them in this check. Debug builds keep them, so only release fails, at runtime. Known case: `google_sign_in_android` 7.x reads `default_web_client_id` (generated from `google-services.json`) as the `serverClientId`, so sign-in fails with `serverClientId must be provided on Android` even though the JSON has a `client_type: 3` client. Verified 2026-11-13 with AGP 9.3.1 on release APKs: missing by default, present with `-Pandroid.r8.optimizedResourceShrinking=false`, present with the fix below. Check with `aapt2 dump resources <apk> | rg '<name>'`. Fix: keep the resource in `android/app/src/main/res/raw/keep.xml`:
  ```xml
  <resources xmlns:tools="http://schemas.android.com/tools"
      tools:keep="@string/default_web_client_id" />
  ```
  Turning the flag off also works but is temporary (AGP 10 removes it). The Android docs do not mention `getIdentifier` or `keep.xml` for the R8 shrinker. With the fix, the release APK opens the Google account picker on an Android 13 phone (2026-11-13); completing sign-in to a backend was not tested.
- Plugins that still apply the Kotlin Gradle Plugin: the build passes with `android.builtInKotlin=false` in `gradle.properties`, but Flutter prints a warning listing them and says future versions will fail. Bump each plugin once it supports Built-in Kotlin.
  - The app module and plugins inside the repo are listed too when their `build.gradle.kts` has `id("kotlin-android")` in `plugins {}`. Remove that line. While `builtInKotlin` is false, Flutter applies `kotlin-android` itself to subprojects without it (`detectApplyingKotlinGradlePlugin` in the Flutter Gradle plugin), and the `kotlin { compilerOptions { ... } }` block still compiles. The Flutter 3.50 `flutter create` templates (app and plugin) have no `kotlin-android` line. Verified 2026-11-13: debug APK builds, the in-repo plugin's Kotlin unit tests pass, and neither is listed in the warning any more.
  - Plugins that guard the apply (for example `firebase_*` 4.15 and 5.x apply it only when `builtInKotlin` is false) are still listed. It looks like the list comes from the build file text, not from what is applied (inferred, not checked in the Flutter source).
- To find these issues before a slow build, read every plugin's `android/build.gradle*` from `.flutter-plugins-dependencies` and grep for `jcenter()`, `proguard-android.txt` and a missing `namespace`. Plugins without `namespace` still built in this check.
- A tracked file under `android/build/` (for example `reports/problems/problems-report.html`) changes on every build: untrack it and ignore `/build/` in `android/.gitignore`.

## iOS

- `Unable to resolve module dependency: '<plugin>'` after dependency changes: the Pods are stale. Run `pod install` in `ios/`.
- With `enable-swift-package-manager: false` in the machine's `flutter config`, `pub get` writes a `Podfile` and puts `#include? "Pods/..."` back in `ios/Flutter/*.xcconfig`, even when the project uses Swift Package Manager. Pin it in the pubspec, which wins over the machine setting:
  ```yaml
  flutter:
    config:
      enable-swift-package-manager: true
  ```
  Then delete the `Podfile` and the Pods includes (run `pod deintegrate` first if `pod install` ever ran). Verified 2026-11-13 on Flutter 3.50.0: after that, `pub get` and `flutter build ios --config-only --no-codesign` did not bring the `Podfile` back. This holds only when every iOS plugin supports Swift Package Manager.

## Platform folders: diff against a fresh template (checked 2026-11-30, Flutter 3.50.1)

- In a scratch folder, run `flutter create --org <org> --project-name <name> --platforms <platforms> ref` with the app's own org and name, then `diff -rq <platform> ref/<platform>` (filter out `Pods`, `ephemeral`, `xcuserdata`, generated registrants). Matching names keep the diff down to real template changes. When a `project.pbxproj` differs only in template lines, copying the template file over it is safe; otherwise apply the lines by hand.
- What the 3.50.1 template changed against an app created on an older Flutter (3.2x, Groovy Gradle):
  - Android: Groovy `*.gradle` replaced by `*.gradle.kts`, Java/JVM target 17 through `kotlin { compilerOptions { jvmTarget = JvmTarget.JVM_17 } }` (no `kotlinOptions`), no `kotlin-android` in the app module, `layout.buildDirectory` instead of `buildDir`, `gradle.properties` with `android.newDsl=false` and `android.builtInKotlin=false`, no `android.enableJetifier`, `.cxx/` in `android/.gitignore`. Replacing the four Gradle files with the template ones (keeping `namespace`/`applicationId`) built a debug APK.
  - iOS: UIScene lifecycle. `AppDelegate` adopts `FlutterImplicitEngineDelegate` and registers plugins in `didInitializeImplicitFlutterEngine(_:)` with `engineBridge.pluginRegistry` (not `register(with: self)` in `didFinishLaunching`), a new `SceneDelegate.swift` (`class SceneDelegate: FlutterSceneDelegate {}`, must be added to the Runner target in `project.pbxproj`), and `UIApplicationSceneManifest` in `Info.plist` with `UISceneDelegateClassName = $(PRODUCT_MODULE_NAME).SceneDelegate` and storyboard `Main`. `IPHONEOS_DEPLOYMENT_TARGET = 15.0`, `MinimumOSVersion` removed from `ios/Flutter/AppFrameworkInfo.plist`, scheme gets `customLLDBInitFile = "$(SRCROOT)/Flutter/ephemeral/flutter_lldbinit"`.
  - macOS: `MACOSX_DEPLOYMENT_TARGET = 12.0`, `AppDelegate` overrides `applicationSupportsSecureRestorableState` returning `true`.
  - Web: `index.html` uses `mobile-web-app-capable` instead of `apple-mobile-web-app-capable`.
  - `RunnerTests.swift` moved to Swift Testing (`import Testing`, `struct`). Optional: XCTest still builds.
- Verified: after these changes, Android debug APK, iOS simulator, macOS debug and web builds pass on 3.50.1, for an app with no plugins. Not verified: apps whose plugins or native code rely on the `AppDelegate` window or `didFinishLaunching` plugin registration (check each plugin for UIScene support).
- A build on 3.50.1 removed `lib/generated_plugin_registrant.dart` from the root `.gitignore` (the file is no longer generated). Commit it with the upgrade.

## Publishing a package for Flutter 3.50 (checked 2026-11-12)

- A package that depends on `material_ui` / `cupertino_ui` must say so in `environment`: `sdk: ^3.13.0` and `flutter: ">=3.47.0"`. Pin them with a caret (`material_ui: ^1.11.0`, `cupertino_ui: ^1.1.6`); `any` gives a `pub publish` warning. Removed public types and the new minimum Flutter are a breaking change: bump the major version.
- A package that only uses `WidgetsBinding` or other widget APIs should import `package:flutter/widgets.dart`, not `flutter/material.dart`. No new dependency is needed and older Flutter versions keep working.
- Raising the `sdk` lower bound to `^3.13.0` changes the language version, which has three side effects:
  - `dart format` uses the newer style and rewraps code: put it in its own commit.
  - The lints `one_member_abstracts` and `avoid_private_typedef_functions` become `deprecated_lint` warnings: remove them from `analysis_options.yaml`.
  - `flutter_lints` 6 adds `use_null_aware_elements`: `dart fix --apply` rewrites `if (x != null) 'k': x` to `'k': ?x` (same behavior).
- The same applies to an app that raises `sdk` to `^3.14.0` (checked 2026-11-13, Flutter 3.50.0):
  - More `deprecated_lint` warnings: `avoid_null_checks_in_equality_operators`, `unnecessary_await_in_return`, `use_if_null_to_convert_nulls_to_bools`.
  - Dart 3.14 allows private named parameters, so `prefer_initializing_formals` now reports `{String apiKey = x}) : _apiKey = apiKey`. `dart fix --apply --code=prefer_initializing_formals` rewrites it to `{this._apiKey = x}`; callers still pass `apiKey:` and defaults stay the same.
- `flutter pub get` on Flutter 3.50 prints `Upgrading analysis_options.yaml to exclude build and platform directories.` and adds `analyzer: exclude: [build/**, android/**, ios/**]`. It inserts the block above `include:`. Moving it below `include:` is fine: once an `exclude` exists, `pub get` does not add it again. Commit it with the upgrade.
  - On 3.50.1 (seen 2026-11-30), a file that already had an `analyzer: exclude:` list without them got `build/**` plus one `<platform>/**` per platform folder present (`android`, `ios`, `web`, `macos`) appended to that list. Nothing is added while the file has a YAML parse error.
- Before a publish, run `flutter pub publish --dry-run`. `.pubignore` keeps private folders out of the upload, and the file tree in the output confirms it.
- Files that are untracked but not git-ignored (for example a local `example/assets/credentials.json`) are uploaded. Check the dry-run tree for keys and local config before every publish.
- A `.pubignore` replaces the `.gitignore` of its own folder for pub. A `.pubignore` with one line drops every other rule there (`.env*`, `build/`, ...). Prefer adding the file to `.gitignore`; if a `.pubignore` is needed, copy the folder's `.gitignore` rules into it first.
- With warnings, a dry-run ends with `Failed to update packages.` (exit code 65). That is not an error.
- A real publish waits at `Do you want to publish ... (y/N)?` after the long file tree; it is easy to miss and looks like a hang.
- On Flutter 3.50, `flutter pub publish` stayed idle after typing `y` (no OAuth refresh, credentials file not updated). `dart pub publish` from the same folder worked. Likely cause, not verified: the Flutter tool passes stdin to `dart pub` through a pipe and the answer did not reach it. Use `dart pub publish` (or `flutter pub publish --force` after a clean dry-run).
