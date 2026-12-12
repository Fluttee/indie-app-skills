---
name: flutter-app-rename
description: Rename a copy of a Flutter app or template into a new app (Android applicationId and namespace, iOS and macOS bundle ids, display names, the Dart package name and its imports) with the package_rename tool, and the gaps it leaves. Covers Apple ids that cannot hold "_", MainActivity moving with override_old_package, package_rename rewriting all of web/index.html, a failed platform still exiting 0, the stale package config the analyzer reads after the Dart rename, import order after the rename, and app names that break native files. Also a rebrand of an app with services already wired (Firebase app for the new package, Google Sign-In clients, assetlinks.json in a hidden folder, product ids, server-stored URLs). Use when starting a new app from a template, when writing a rename script, or when "package_rename did nothing on iOS" or "analyze shows hundreds of errors after the rename", or when changing an app's name, domain or bundle id before launch.
---

# Flutter app rename

Checked 2026-11-30 with package_rename 1.10.1 and Flutter 3.50.1 on macOS (Android debug build and `dart analyze` of the renamed copy). The iOS build of a renamed copy was not run.

## Activation triggers

- A new app from a template repo: new ids, name and Dart package.
- Writing or fixing a `new_app` style rename script.
- After a rename: the analyzer shows hundreds of `uri_does_not_exist`, or one platform kept the old id.

## Tool choice

- `package_rename` (pub.dev) changes the platform files: Android `build.gradle(.kts)` applicationId and namespace, the MainActivity folder, `AndroidManifest` label, iOS and macOS bundle ids and display names, Linux and Windows ids. Pin the version and run it as a global tool so the app does not keep it as a dependency:
  ```sh
  dart pub global activate package_rename 1.10.1
  dart pub global run package_rename --path <config.yaml>
  ```
  The config is a YAML file with a top `package_rename_config:` key and one block per platform (`android`, `ios`, `macos`, `web`, ...). List only the platforms to change.
- It does **not** rename the Dart package (`name:` in `pubspec.yaml`) or the `package:` imports. Do those in the script.

## Gaps and fixes

1. **Apple ids and `_`.** package_rename does not reject `_` in the iOS or macOS `package_name`, but a bundle id may only hold letters, digits, `-` and `.`. Use the Android id with the Dart name in camelCase for Apple (`com.example.habit_log` on Android, `com.example.habitLog` on iOS).
2. **MainActivity.** On Android set `override_old_package: <old applicationId>` and `lang: kotlin` (or `java`), or the activity stays in the old package folder. With the namespace changed, `.MainActivity` in the manifest then points to a class that does not exist (expected to crash on launch; not run).
3. **Web.** Its `web` block rewrites the whole `web/index.html` from its own template, dropping your edits. Skip the `web` block and replace the title in `web/index.html` and `web/manifest.json` yourself.
4. **Exit code.** A platform that fails is only logged; the tool still exits 0. After it, grep the tree for the old ids, name and title (camelCase form too) and fail the script on any hit outside docs.
5. **Stale package config.** After changing `name:` and the imports, the analyzer still resolves `package:<new_name>/` through `.dart_tool/package_config.json` from the last `pub get`, so everything looks broken. Run `flutter pub get` before `dart analyze`. The same applies to any release script that analyzes: run `pub get` first.
6. **Import order.** The new package name sorts the `package:` imports into another place: `dart fix --apply --code=directives_ordering` after `pub get`.
7. **App name checks.** The display name goes into XML, plist, HTML and JSON. Reject `" \ & < > { }`, control characters and a leading `@` or `?` (Android string resources read `@` and `?` as references). An apostrophe was checked to build on Android. Pass the name to `perl -pi` through `$ENV{...}` rather than inside the expression, so `$`, `/` and `'` need no escaping.
8. **Reserved words.** Reject Dart, Java and Kotlin keywords (`new`, `class`, `fun`, `in`, `is`, `object`, `val`, `when`, ...) in every id part and in the Dart name: they break the Kotlin package or the Dart import.
9. **Tests that hold the name.** A test that expects the app title in a Dart string breaks when the title has `'` or `$`. Read the title from the l10n lookup in the test (`lookupAppLocalizations(const Locale('en')).appTitle`) instead of rewriting tests.

## Rebrand of a wired app (name, domain, ids) before the first store upload

Checked 2026-12-11 with Flutter 3.50.1 and firebase-tools on macOS: Android debug build, launch, App Links intent filter and the new Firebase config. Google Sign-In with the new id was run on 2026-12-12 (Android device, new clients from the step below): the account sheet showed the new app name and sign-in worked.

- Do it before the first store upload: after that the store keeps the package forever and the old domain must keep redirecting.
- **Hidden files.** `rg` skips hidden folders, so `site/.well-known/assetlinks.json` keeps the old package and App Links stop verifying. Search with `rg --hidden -g '!.git/**'` or `git grep`.
- **Firebase.** A new package needs a new Firebase Android app; the CLI does it without the console:
  ```sh
  firebase apps:create ANDROID "<Name> Android" --package-name <new.id> --project <project>
  firebase apps:android:sha:create <app-id> <SHA-1 or SHA-256> --project <project>   # debug and upload keys
  firebase apps:sdkconfig ANDROID <app-id> --project <project> -o android/app/google-services.json
  ```
  The API key stayed the same; only the app id changed. Without a client for the new package in `google-services.json` the Gradle plugin fails the build.
- **Google Sign-In.** The Android OAuth clients in Google Cloud are keyed by package and SHA-1. Create new Android clients for the new package with the same SHA-1s rather than editing the old ones, so builds already on testers' phones keep signing in; nothing reads an Android client id. Edit the iOS client's bundle id in place (its id is in `.env` and the URL scheme). Then re-download `google-services.json` to pick up the new clients. Without the new clients sign-in with the new package fails.
- **Product ids** that start with the bundle id change too (app, server webhook, tests). Rename before any store product exists: store product ids cannot be renamed. Deploy the webhook and sync functions with the new ids at the moment the purchase backend (offerings) points to the new products: in between, a purchase succeeds in the store but the server ignores it.
- **Server-stored URLs** (remote config): add a new migration that replaces only the exact old default, so a value edited in a dashboard wins. Never edit the old migration. If main gets a newer migration that already ran on the database before the branch merges, give the branch migration a newer timestamp, or `db push` refuses the order.
- **Images with the name or URL**: link preview, blog previews, QR codes. Re-run their scripts and look at one of each.
- **Domain held by another Cloudflare account** (checked 2026-12-12, wrangler 4.173): a Worker custom domain and an R2 custom domain must be in the same account as the zone. Move the Worker there (set `account_id` in `wrangler.jsonc` when you see several accounts); a bucket that stays behind keeps its old domain. A member invited as "Domain Administrator" gets 403 on every Workers call: ask for Administrator or a Workers role. After accepting an invite, run `wrangler login` again: the old OAuth token does not list the new account.
- **Supabase hosted settings** are not read from `config.toml`: change Site URL and Redirect URLs (Authentication, URL Configuration), the hosted email templates and subjects, the SMTP sender name and any secret holding the public URL in the dashboard or CLI. Supabase CLI 3.x (3.6.0) waits silently for a confirmation on hosted commands when no terminal is attached (`functions deploy`, `db push`, `secrets set`): pass `--yes`.
- **Internal names** (Dart package, class names, worker names, repo name, cloud display names): users do not see them, so it is the owner's call. Cloud project ids never change. If the owner wants them renamed (done 2026-12-13, Flutter 3.50.1, wrangler 4, gh 2.x):
  - Dart package: with relative imports in `lib/`, only `test/` uses `package:<old>/`; change `name:` in `pubspec.yaml`, replace the prefix in tests, `flutter pub get`, then analyze and the full test run.
  - Worker: change `name` in `wrangler.jsonc` and `wrangler deploy`. A `custom_domain` route already attached to the old Worker moved to the new one in the same deploy (non-interactive, no error, site answered 200 right after). Check the domains answer, then `wrangler delete --name <old> --force`. Copy secrets and vars first if the old Worker had any (`wrangler secret list --name <old>`).
  - GitHub: `gh repo rename <new> -R <owner>/<old> --yes`, then `git remote set-url origin <new url>`; GitHub redirects the old URL.
  - Display names: Firebase project name (also renames the Google Cloud project), Supabase project name, RevenueCat project name, each in its settings page.
- **Old ids after the rename**: delete the Google Cloud Android OAuth clients of the old packages (restorable for 30 days; the console asks to type DELETE) and remove the old Firebase apps (deleted for good after 30 days), then drop the old package's block from `google-services.json`; the Gradle Google Services task still passes with only the new package. Builds made before the rename then lose Google sign-in and push. RevenueCat products cannot be deleted, only made Inactive (row menu, "Make inactive").
- **Dates**: privacy and terms "updated" line, sitemap `lastmod`, a changed post's `updated`.

## Script shape

- Require a clean git tree, and check the package is still the template's name, so a second run stops. On failure print the undo: `git restore . && git clean -fd`.
- Refuse a Dart name that is already a dependency in `pubspec.yaml`.
- Use `git grep -l -F` to find files, then `perl -pi`, so ignored and build files are not touched. Exclude placeholder docs that should keep their placeholders (pathspec `':!path/README.md'`).
- End with `flutter pub get`, `dart fix`, the leftover grep, then `dart analyze` and the tests by hand.

## Checklist

- [ ] Android id `org.dart_name`, Apple ids `org.dartName`
- [ ] `override_old_package` and `lang` set for Android
- [ ] No `web` block; web title replaced by the script
- [ ] Leftover grep fails the script
- [ ] `flutter pub get`, then `dart fix --apply --code=directives_ordering`
- [ ] `dart analyze`, tests, an Android build; iOS build not verified here
