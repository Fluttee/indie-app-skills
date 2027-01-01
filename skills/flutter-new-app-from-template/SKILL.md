---
name: flutter-new-app-from-template
description: Start a new Flutter app (Android, iOS, web) from the owner's Flutter App Template instead of `flutter create`, so it begins with layers, feature switches, l10n, splash, settings, ads, purchases, accounts, push, links and the release tools already wired. Covers making the repo from the template, renaming ids once with tool/new_app.sh, choosing ids that stores never let change, keeping only the features the app uses, filling .env with public values, and what to set up next. Use when the owner says "start a new app", "new Flutter project", "reuse the template project", or "dùng lại project template".
---

# New Flutter app from the template

The template: GitHub `Fluttee/Flutter-App-Template` (a template repository, MIT). Its `docs/NEW_APP.md`, `FEATURES.md`, `README.md` and `AGENTS.md` are the source of truth: read them in the new repo and follow them over this summary. Written 2026-11-30 from those docs, refreshed 2026-12-16; `tool/new_app.sh` was re-run on a clone on 2026-12-16.

Without access to that repository, use the steps with your own template repository that has the same rename script, `FEATURES.md` and `AGENTS.md`.

## 1. Ask first

The ids never change after the first store upload (Play and the App Store refuse it). Before anything, confirm with the owner:

- the Dart name in snake_case (`<dart_name>`, e.g. `habit_log`), not a Dart, Java or Kotlin keyword and not a package the app depends on;
- the org prefix (`<org>`, e.g. `com.example`);
- the display name (`"<App Name>"`), without `" \ & < > { }` or a leading `@` or `?`;
- the repo owner, name and visibility.

Check the id **before** renaming or calling it decided (learned 2026-12-30: another app on the App Store already had the chosen id, found only at the first signed device build, after Firebase and the landing site were set up):

1. App Store: `curl -s "https://itunes.apple.com/lookup?bundleId=<id>&country=us"`, and one or two more countries. `resultCount` 1 means taken, and the answer names the app and its seller. When a name search finds an app with the same name, look at its `bundleId` too.
2. Google Play: `https://play.google.com/store/apps/details?id=<id>` answers 404 when no public app has it.
3. Both only show published apps. The proof is registering it with Apple on the team that will ship the app (Certificates, Identifiers & Profiles, or a signed `flutter build ios`). "Cannot be registered ... because it is not available" means another team holds it, and Apple does not say who.

Two parts are enough (`app.<name>`): Android needs at least two, iOS accepts it. A reversed domain the owner really has is the least likely to clash.

Android gets `<org>.<dart_name>`. Apple ids cannot hold `_`, so iOS and macOS get `<org>.<dartName>` in camelCase.

When the owner wants ids that do not end in the Dart name (for example `com.<name>.app` on every platform), do not make the Dart name `app`: the link scheme would become `app://`. Run `new_app.sh` with the real Dart name, then a second `package_rename` pass (done and checked 2026-12-23, package_rename 1.10.1, `dart analyze` and `flutter test` clean):

```yaml
# a temporary config outside the repo; run: dart pub global run package_rename --path <file>
package_rename_config:
  android:
    package_name: <new id>
    override_old_package: <org>.<dart_name>
    lang: kotlin
  ios:
    package_name: <new id>
  macos:
    package_name: <new id>
```

It moves `MainActivity` and sets `namespace`, `applicationId` and the Apple bundle ids (`RunnerTests` follows). Then replace the old ids in `landing/` (`.well-known` files, store links), which the second pass does not touch, and check with `git grep` that neither old id is left.

## 2. Make the repo and rename once

```sh
gh repo create <owner>/<repo> --private --template Fluttee/Flutter-App-Template --clone
cd <repo>
tool/new_app.sh <dart_name> <org> "<App Name>"
git diff            # review, then commit
```

- `new_app.sh` needs a clean tree and runs once. It ends by listing any file that still holds a template id and fails if one is left. Undo a half run with `git restore . && git clean -fd`.
- It runs `package_rename` through `dart pub global`, so the app gets no extra dependency.
- It names the app's link scheme after the Dart name without `_` (`<dart_name>` `habit_log` gives `habitlog://open/<page>`), in `app_link.dart`, `Info.plist` and `AndroidManifest.xml`, and refuses a name that makes a system scheme (`maps`, `mailto`).
- It also renames the landing site's placeholders (app name, Android and iOS ids) and the Cloudflare site name in `landing/wrangler.jsonc` (`<dart-name>-site`).

## 3. Make it the app's own

0. Before any screen, write `docs/DESCRIPTION.md` (idea, scope, what never to build, phases with exit criteria; `product-idea-research`) and `docs/TASKS.md` (this phase's tasks, what waits for the owner).
1. Keep only the features the app uses in `lib/src/core/features/app_features.dart`, then remove the packages and native parts of the others, row by row in `FEATURES.md` (`AGENTS.md`, Drop a feature), including their entries in `ios/Runner/PrivacyInfo.xcprivacy`. Do it before the first release: an unused SDK still ships and can still need store forms. The welcome pages (`onboarding`) and reminders are features too; a game usually drops them. **Keep the link scheme of `appLinks` in an app for the App Store**, even with no domain: an In-App Event cannot be submitted without a deep link, and an app that dropped it needs a new version first. Without a domain, remove only the domain parts (the `FEATURES.md` row lists them apart).
2. Fill `.env` from `.env.example` with **public client values only** (URLs, publishable keys, ad unit ids). `.env` is bundled into the app and tracked. Never a secret, a service role key or a signing key. **Set `FEEDBACK_URL` before the first release** (`mailto:<address>?subject=<App>%20feedback`, or a form link): the template ships it empty, and while it is empty the Send feedback row stays hidden with no warning, so users can only complain in a store review (found 2026-12-31: every app made from the template had missed it).
3. Set up each service kept (README sections Firebase, Ads, Purchases, Accounts, Push), with the **new** ids. Purchases: App Store product IDs are unique across the whole Apple developer account and a clash blocks a later App Transfer for good, so every App Store product ID starts with the iOS bundle id (`<bundle_id>.pro_monthly`), never the template's or another app's short IDs (`revenuecat-iap-launch`, "Plan the catalog"). Never copy another app's `google-services.json`, `GoogleService-Info.plist`, keystore or `key.properties`: they stay out of git and belong to one app. **Ads: once the app is in AdMob, link it to Firebase for Android and for iOS** (AdMob > Settings > Linked services; `admob-ads-launch`, step 2b), or GA4 never gets its ad revenue. iOS: the template sets no Apple team, so pick the app's team in Xcode (Runner, Signing & Capabilities).
4. Rewrite `README.md`, the title of `AGENTS.md`, the descriptions in `pubspec.yaml` and `web/index.html`, and the macOS copyright (`PRODUCT_COPYRIGHT` in `macos/Runner/Configs/AppInfo.xcconfig`).
5. Before the first real screen, pick state management with `flutter-state-management-choice` (`docs/STATE_MANAGEMENT.md`).
6. Icon and splash: `assets/branding/README.md`, then `tool/branding.sh`. An app with one theme on every device drops `color_dark` from `flutter_native_splash.yaml` and the Android `*night*` folders; the template's native splash test then checks none is left.
7. List the app's analytics events in `AppEvents` and `docs/ANALYTICS.md`, in the same change as the code that logs them.
8. Add each screen a link, push or shortcut may open to `linkRoutes` (`link_routes.dart`): the template lists Settings only, and any other page name is ignored.
9. Landing site: the Fill in list in `landing/README.md` (store ids, AdMob publisher id in `app-ads.txt`, the domain in `wrangler.jsonc`, app link files).
10. Refresh the copied skills with `tool/sync_skills.sh` when 1AppFlow has newer ones (it copies 1AppFlow's committed HEAD, the list is `.claude/skills/SKILLS.txt`).

## Working in it

- `dart analyze`, not `flutter analyze`: only the first runs the `import_rules` plugin that enforces the layers (`flutter-layer-import-rules`).
- `flutter run --dart-define=SAMPLE_DATA=true` runs with everything in memory, no `.env` needed.
- Remote Config switches a feature off with `off_<feature>`, but never purchases: a no-op purchase service would take Pro and Restore from people who paid. To stop selling, remove the product in the store.
- No CI: the template has none since 2026-12-25 (the owner's choice). Run the analyzer and the tests on the Mac before a push, and do not add a workflow unless the owner asks.
- A new service or feature switch follows the steps in `AGENTS.md` (interface in domain, adapter in data, wiring in app, a `FEATURES.md` row).
- Keep the app's own data (saved games, progress, notes) out of the settings store. Settings' Reset calls `clear()` on that store, which removes every key under its prefix, so data saved there is lost with the theme and language. Give the data a store of its own under another prefix (for example a second `SharedPreferencesSettingsStore` with prefix `<area>.`), and a test that each store's `clear()` leaves the other's keys. Make sure no prefix starts with another, since `clear()` matches by `startsWith`. Checked 2026-12-10 against the template's `SettingsController.reset()`.
