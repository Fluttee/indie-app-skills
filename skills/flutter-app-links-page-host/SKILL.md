---
name: flutter-app-links-page-host
description: Make https links on your own domain open a Flutter app (Android App Links, iOS universal links) with a small static page host that also serves the fallback page, and use it for an email sign-in code link or a QR read by the phone's own camera. Covers the Cloudflare Workers static assets setup, assetlinks.json and AASA, the Android manifest with the app_links package, verifying on a device, a custom URL scheme with no domain (what an App Store In-App Event needs), a single link stream with a short handoff for cold starts, parsing a fragment without losing `+`, and why an email code link must never sign in by itself. Use when adding "open in app" links, a deep link for a store event, a "Sign in with a code" email link, a QR that should open the app from the system camera, or when App Links do not verify.
---

# Flutter App Links with a page host

Checked 2026-11-08 on Flutter 3.47.7 (custom scheme section: 2026-12-16, Flutter 3.50.1), `app_links` 7.2.2, Android 14 (Samsung), Wrangler 4, Cloudflare Workers static assets. Items marked **(not verified)** were not tested.

Placeholders: `<domain>` (for example `app.example.com`), `<package>` (Android application id), `<TEAMID>.<bundle id>`.

## Page host (Cloudflare Workers, assets only)

One Worker with no code, only `assets`. `wrangler.jsonc`:

```jsonc
{
  "name": "<site name>",
  "compatibility_date": "<date>",
  "assets": {
    "directory": "./public",
    "not_found_handling": "404-page",
    "html_handling": "drop-trailing-slash"
  },
  "routes": [{ "pattern": "<domain>", "custom_domain": true }]
}
```

- `drop-trailing-slash` serves `public/e.html` at `/e` with a 200 and no redirect, so the link's fragment survives (verified). `/e/` redirects to `/e`.
- The custom domain route creates the DNS record by itself on `wrangler deploy` (verified, the zone was already on Cloudflare).
- Right after the first deploy, the new custom domain can answer HTTP 500 with the plain body `error code: 1104` for a few minutes, then 200 with no change (verified 2026-11-09, wrangler 4). Wait and retry before debugging. Cloudflare's docs list 1104 only as an unrelated email error.
- `public/_headers` sets headers per path. The AASA file has no extension, so give it `Content-Type: application/json` there. A tight CSP works for a page that only reads `location.hash`: `default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'` (verified on the live host).
- Files under `public/.well-known/` are served (a dot folder is not skipped, verified).
- Add `.wrangler/` to the site's `.gitignore`: `wrangler dev` keeps local state there.

## Android App Links

`public/.well-known/assetlinks.json` lists the SHA-256 of **every key that signs an installed build**: the upload or release key, the debug keystore of each machine that installs debug builds, and Play App Signing's key once on Play (Play Console, App integrity). Read a keystore's with `keytool -list -v -keystore <file>`.

`AndroidManifest.xml`, on the main activity (`launchMode="singleTask"` keeps one instance):

```xml
<meta-data android:name="flutter_deeplinking_enabled" android:value="false"/>
<intent-filter android:autoVerify="true">
    <action android:name="android.intent.action.VIEW"/>
    <category android:name="android.intent.category.DEFAULT"/>
    <category android:name="android.intent.category.BROWSABLE"/>
    <data android:scheme="https"/>
    <data android:host="<domain>"/>
    <data android:path="/e"/>
    <data android:path="/l"/>
</intent-filter>
```

- `flutter_deeplinking_enabled` false: the links reach the app only through `app_links`, not as Navigator routes the app does not have. Decided, the opposite was **(not verified)**.
- List exact paths, so other pages on the domain stay in the browser.

Verify on a device:

```sh
adb shell pm verify-app-links --re-verify <package>
adb shell pm get-app-links <package>        # "<domain>: verified"
adb shell "am start -a android.intent.action.VIEW -d 'https://<domain>/e#c=123456&e=email@example.com'"
```

Quote the URL inside the adb shell string, or `&` and `#` are eaten by the device shell. Google's view of the file: `https://digitalassetlinks.googleapis.com/v1/statements:list?source.web.site=https://<domain>&relation=delegate_permission/common.handle_all_urls`.

## iOS universal links

Serve `apple-app-site-association` with `applinks.details[].appIDs: ["<TEAMID>.<bundle id>"]` and `components` for the paths. The app also needs the Associated Domains capability (`applinks:<domain>`), which a **free personal team cannot use**; until a paid team, the link opens the page in Safari. **(not verified on iOS.)**

## A template or an app with no domain yet

Checked 2026-11-30 with Flutter 3.50.1 and `app_links` 7.2.2: the merged Android manifest and an iOS simulator build's `.xcent` and `Info.plist`, with the value unset. A link opening on a device, and a build with a real domain set, were **not verified**.

- Keep the domain in one config value (for example `APP_LINK_HOST` in a bundled `.env`) and fall back to a host under `.invalid`, such as `app-links.invalid`. That top-level name is reserved (RFC 2606) and never resolves, so nobody can serve the files there and the filter matches no real link.
- Android: in `build.gradle.kts`, read the value, lowercase it, check it is a bare host (`^[a-z0-9-]+(\.[a-z0-9-]+)+$`) or use the fallback, then `manifestPlaceholders["appLinkHost"] = host`. The intent filter takes `<data android:host="${appLinkHost}"/>`.
- iOS: `ios/Flutter/Debug.xcconfig` and `Release.xcconfig` can `#include? "../../.env"` (the file then holds only `KEY=value` lines, no comments) and set `APP_LINK_DOMAIN = $(APP_LINK_HOST:default=app-links.invalid)`. `Runner.entitlements` takes `applinks:$(APP_LINK_DOMAIN)`: build settings expand in entitlements (seen in the `.xcent`).
- iOS `Info.plist`: `FlutterDeepLinkingEnabled` false, the counterpart of Android's `flutter_deeplinking_enabled`.
- The Associated Domains entitlement stays even with the fallback, so a free personal team cannot sign the app (see above).
- Check every link in Dart: scheme `https`, the exact host, no port (`uri.hasPort`), the exact path, and the screen against an allowlist of routes.
- On GitHub Pages, add an empty `.nojekyll` at the site root: Jekyll skips dot folders, so `.well-known/` would not be served (GitHub's docs, not checked live). Cloudflare Pages reads the same `_headers` file as Workers.

## In the app: one link stream

- Subscribe to `AppLinks().uriLinkStream` **once** and fan out to typed streams (app actions, sign-in links). It delivers the launch link on a cold start too (verified on Android).
- A link that comes before its screen listens (cold start, splash, PIN) waits for the first listener, for a limited time. Keep the time short for actions that do something at once; a sign-in link that only fills or opens a screen can wait longer (for example 2 minutes, a QR's lifetime).
- A screen a link pushes must be single: the same link can come twice (one kept while nothing listened, delivered once a listener comes, then the user taps it again). Two alike screens stacked make the close button seem to do nothing. Keep a reference to the route shown: when it is on top, `navigator.replace` it; when something sits above it, `removeRoute` it and push the new one; clear the reference on `route.popped`. Seen on Android (2026-11-09), fix covered by widget tests, not yet rechecked on a device.
- Parse the fragment yourself: `Uri.splitQueryString` reads `+` as a space, and emails can have a plus. Split on `&`, then the first `=`, and `Uri.decodeComponent` each value inside `on FormatException` (bytes that are not UTF-8).
- A Dart `Uri` already escapes a stray `%` to `%25` (`Uri.parse`, the constructor and `replace`, verified), so decoding its `fragment` cannot hit a broken escape. Do not add a guard for it.
- Keep secrets in the fragment (`#`), not the query: the fragment never reaches the host's logs.

## A custom URL scheme only, for example a store event deep link

Two ways, pick one per app:

| | Links through `app_links` (A) | Flutter's deep linking for warm links (B) |
|---|---|---|
| Flutter's own deep linking | off on both platforms | on (the default) |
| Cold and warm | one `AppLinks().uriLinkStream`, the link that started the app included | warm: the router; cold: `getInitialLink()` |
| Route check | your parser and an allowlist for every link | a parser for the cold link only |
| Use for | a new app, or one that also has https links (the default choice) | a small change late in a release |

**A**, checked 2026-12-16 on an iOS simulator (debug, Flutter 3.50.1, `app_links` 7.2.2, UIScene): the link opens its screen on a cold start, on the first start after the welcome pages, and while the app runs; an unknown page opens nothing.

- iOS: a `CFBundleURLTypes` entry with the scheme, `FlutterDeepLinkingEnabled` false. Android: `flutter_deeplinking_enabled` false and an intent filter of its own, apart from the `autoVerify` https one (`VIEW`, `DEFAULT`, `BROWSABLE`, `<data android:scheme="<scheme>" android:host="open"/>`). On Android only the merged manifest was checked, opening a link was **not verified**.
- A scheme cannot hold `_`: use letters and digits, and not a system one (`maps`, `mailto`, `tel`).
- In Dart accept only scheme, `uri.authority == 'open'` (also refuses a port or user info) and exactly one path segment in the allowlist.
- Any app or web page can open the link, and another app can claim the same scheme: never carry a code or a token in it. With supabase_flutter set `detectSessionInUri: false`, or a link with `#access_token=` can sign the app in to another account.
- In-App Events are App Store only, so a scheme on Android is for your own campaigns and parity, not a store need.

### B, Flutter's deep linking, plus getInitialLink on iOS

Checked 2026-12-16 on Flutter 3.50.1, go_router 18, `app_links` 7.2.2, an iOS simulator debug build, an app with `FlutterSceneDelegate` (UIScene). A release build on a device was **not verified** yet.

- An App Store In-App Event needs a deep link to be submitted. A custom scheme is enough (`CFBundleURLTypes` with `<scheme>` in `Info.plist`, links like `<scheme>://open/<page>`); no domain or Associated Domains needed.
- **While the app runs**, Flutter's own deep linking (`FlutterDeepLinkingEnabled` on, the default) pushes the link to the router. go_router matches on `uri.path` only, so scheme and host are ignored.
- **On a cold start Flutter drops the link**: no `pushRouteInformation` reaches Dart and `defaultRouteName` stays `/`. `FlutterSceneDelegate` does not pass `connectionOptions.urlContexts` on. Read it with `AppLinks().getInitialLink()` (its scene delegate keeps it) during start-up and use it as the router's initial location. Keep the warm path on Flutter: app_links' default `UrlHandled.never` returns false, so Flutter still gets the link.
- **Android needs only the intent filter.** With Flutter's deep linking on, the embedding passes the whole link as `defaultRouteName` on a cold start and as `pushRouteInformation` on a warm one, and go_router prefers a `defaultRouteName` other than `/` over its `initialLocation` (read in the source of Flutter 3.50.1 and go_router 18.2.0, 2026-12-16; covered by widget tests, **not verified** on a device). In a widget test: set `tester.platformDispatcher.defaultRouteNameTestValue` to the link for the cold start, send `pushRouteInformation` with `{'location': <link>, 'state': null}` on `SystemChannels.navigation` for the warm one.
- Add the scheme to both platforms in the same change, even when only one store asks for it: a link shared outside the store opens on neither or both.
- Test a cold start with `xcrun simctl terminate`, then `xcrun simctl openurl <udid> "<scheme>://open/<page>"`, and tap "Open" in the system prompt. A debug build started this way still registered app_links on the simulator, although its source skips registration in debug when no tool is attached.
- Accept only `<scheme>://<host>/` in the start-up parser, and send unknown pages home with go_router's `onException: (context, state, router) => router.go('/')`: a typo in the event's link would otherwise open the error page with nothing under it.

## Email code link: never sign in from the link

The email has the code and `https://<domain>/e#c={{ .Token }}&e={{ .Email }}` (Supabase template variables; write `&amp;` in the HTML). The rules:

- The app uses the code only when a screen **on this device** is already waiting for a code for **that email** (it sent the code, or it asks to confirm a sign-up). That screen is the pending request; it stops waiting when it closes.
- Otherwise it shows the code to type on the device that asked. Signing in from any opened link lets an attacker request a code for someone else's email and get in when the victim taps it.
- A screen busy checking a code does not take the link's code: show it instead of dropping it.
- The page never calls the backend, so a mail scanner opening the link uses nothing up.
- Matching on the email alone is enough: a request id through `redirect_to` adds nothing an attacker could not read in the same email, and confirmation or resend emails do not carry it.

## QR read by the system camera

Encode the QR as a page-host link (`https://<domain>/l#...`) instead of a custom scheme: the phone's camera opens the app through App Links, and without the app the page says where to scan it. Route by the QR's kind and the app's state (signed in or not), and show a short message when it is opened on the wrong side. See `qr-device-sign-in` for the flow itself.
