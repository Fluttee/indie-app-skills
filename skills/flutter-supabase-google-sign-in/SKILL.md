---
name: flutter-supabase-google-sign-in
description: Add "Continue with Google" to a Flutter app on Supabase Auth, on phones with the system account sheet (google_sign_in 7, ID token plus nonce) and on desktops with the browser and a loopback redirect (PKCE). Covers the Google Cloud clients per platform, the Supabase provider settings, the nonce that google_sign_in 7 takes only once, the redirect allow list for `http://127.0.0.1:<port>`, a small loopback server and its edge cases, the macOS sandbox entitlement, and App Store guideline 4.8. Use when adding Google sign-in to a Flutter app with Supabase, or when the sign-in fails with a nonce, audience or redirect error.
---

# Google sign-in for Flutter on Supabase

Checked 2026-11-08 on Flutter 3.47.7, `google_sign_in` 7.2.0 (android 7.2.18, ios 6.4.0), `supabase_flutter` 2.18.3 (gotrue 2.27.3). Items marked **(not verified)** were not tested on a device yet.

Placeholders: `<project-ref>` (Supabase), `<package>` (Android application id), `<bundle id>` (iOS).

## Which way on which platform

| Platform | Way | Why |
|---|---|---|
| Android | `google_sign_in` account sheet, then `signInWithIdToken` | Native sheet, no browser |
| iOS | Same, with the iOS client | Native sheet |
| macOS, Windows, Linux | Browser through `getOAuthSignInUrl`, back to `http://127.0.0.1:<port>/auth`, then `exchangeCodeForSession` | `google_sign_in` has no desktop support; a custom URL scheme is not reliable on Windows and Linux |
| Web | `signInWithOAuth` | Not covered here |

App Store guideline 4.8: an iOS or macOS app that offers Google sign-in must also offer Sign in with Apple (or an equivalent). Until Apple sign-in ships, either hide Google on iOS and macOS store builds (for example with `kDebugMode`), or show it everywhere and hold the App Store release until Apple sign-in ships.

## The G logo on the button

- Google's branding asks for its own multi-color G, not a redrawn or single-color one. Get it from the sign-in branding assets zip (developers.google.com/identity/branding-guidelines, `signin-assets.zip`, 855 KB on 2026-11-08).
- The zip has full buttons only (SVG and PNG @1x to @4x, Light, Dark, Neutral, with or without text). For your own button, cut the G out of the icon-only Square SVG: drop the two background square paths and set `viewBox="10 10 20 20"`, `width="20" height="20"`.
- Checked 2026-11-08: that G (the 2025 gradient one) paints with a CSS `conic-gradient` inside `foreignObject`, under a mask and `feGaussianBlur` filters. `flutter_svg` does not draw `foreignObject` or filters **(from its docs, not tried)**, so ship PNGs instead: render the cut SVG with headless Chrome at 20, 40 and 60 px into `assets/<name>.png`, `assets/2.0x/`, `assets/3.0x/`, and declare only the 1x path in `pubspec.yaml`.
- In the button: a `Row(mainAxisSize: min)` with the 20 px image (`excludeFromSemantics: true`), 12 px gap, then the label.

## Google Cloud clients (Google Auth Platform, Clients)

| Client | Settings | Used by |
|---|---|---|
| Web application | Redirect URI `https://<project-ref>.supabase.co/auth/v1/callback` | Supabase (ID and secret), Android `serverClientId`, the desktop browser flow |
| iOS | Bundle ID | iOS `clientId`, and the reversed client ID as a URL scheme in `Info.plist` (`CFBundleURLTypes`) |
| Android, one per signing key | Package and the key's SHA-1 | Nothing reads its ID: Google matches the package and signing key |

- Checked 2026-11-09: the Web client's secret shows only in the "OAuth client created" dialog; after OK it cannot be seen again. A new secret can be added later in the client's page. Save it right away or plan to add one when needed.
- iOS URL scheme from the app's `.env` instead of a hard-coded `Info.plist` value (checked 2026-11-30 on an iOS simulator build, Xcode with the default value): keep `.env` as plain `KEY=value` lines and add `#include? "../../.env"` to `ios/Flutter/Debug.xcconfig` and `Release.xcconfig`, then `GOOGLE_URL_SCHEME = $(GOOGLE_IOS_REVERSED_CLIENT_ID:default=com.googleusercontent.apps.unset)` and `<string>$(GOOGLE_URL_SCHEME)</string>` in `CFBundleURLSchemes`. An empty or missing value gives the stand-in, so the build never fails. The Dart side derives the iOS `clientId` from the same value: `com.googleusercontent.apps.<id>` becomes `<id>.apps.googleusercontent.com`. Comments in `.env` would break the xcconfig include.
- Pick a package / bundle id that works on both stores before creating clients: iOS rejects `_`, Android rejects `-`, so use lowercase letters and dots only (for example `dev.<org>.<appname>`). Clients and Firebase apps are tied to it.
- Changing the package / bundle id later (checked 2026-11-23): the Package name of an Android client and the Bundle ID of an iOS client can be edited in the client's page, and the client ID stays the same. So `clientId`, the reversed URL scheme and the Supabase Client IDs need no change. The Play app signing client still has to move to the new app's signing key. A removed Firebase app sits in "Pending delete apps" for 30 days and can be restored there (Recover app), with its old App ID, instead of adding a duplicate; its SHA list comes back empty. Tested: sign-in and FCM push worked on a phone right after the edits.
- Android needs a client per key: debug, upload key, and the Play app signing key once the app is on Play. Share one debug keystore across machines (copy `~/.android/debug.keystore`) so one debug client covers every machine.
- Firebase is not needed: no Firebase Auth, and `google-services.json` does not need an OAuth client for this.
- Audience in Testing: only listed test users can sign in. Publish before release. Scopes `email`, `profile`, `openid` need no Google review.
- Checked 2026-11-09: "Publish app" (Audience) is greyed out, "you must complete your configuration on the Branding page", until Branding has an Application home page and an Application privacy policy link, and their domain is under Authorized domains (adding `<domain>` there needed no Search Console step). Terms of service was optional. Then the dialog "Push to production?" only asks to confirm, and Audience says "In production" at once: verification is needed only with a logo, more than 10 domains, or sensitive or restricted scopes. So host a privacy page first, and do not upload a logo unless you want the review.
- The consent screen names the Supabase domain (`<project-ref>.supabase.co`) as the app's domain, since the redirect goes there. Only a Supabase custom domain changes that **(not verified)**.

## Supabase settings

- Authentication, Providers, Google: on; the Web client ID and secret; under Client IDs, the Web ID and the iOS ID, comma separated (each is a token audience Supabase accepts).
- Keep "Skip nonce check" off and send a nonce (below).
- Checked 2026-11-09: the provider saves and shows Enabled with Client Secret empty and only Client IDs filled. Phones with `signInWithIdToken` only check the token audience, so the secret is needed only for the browser flow (web, desktops). Sign-in on a device with no secret **(not verified)**.
- Checked 2026-11-09: Chrome's password autofill fills that panel: an email into Client IDs and a saved password into Client Secret, even after clearing them. Check both values right before Save.
- URL Configuration, Redirect URLs: add `http://127.0.0.1:*/auth`. Verified: `*` matches any port. A redirect that is not allowed silently falls back to the Site URL. To check what Supabase accepted, the authorize `state` is a flow_state id (not a JWT); `auth.flow_state.referrer` holds the redirect it will use.
- While the Site URL is `http://localhost:<port>`, loopback redirects pass even without the entry. Add it anyway, it stops working once the Site URL is the real site.

## Phones: ID token with a nonce

- `GoogleSignIn.instance.initialize(clientId:, serverClientId:, nonce:)` must run exactly once per process. The nonce is fixed there, so it is one per app run, not one per sign-in.
- Give Google the SHA-256 hex of a random raw nonce; give Supabase the raw nonce: `signInWithIdToken(provider: OAuthProvider.google, idToken:, nonce: raw)`.
- Keep the initialize future and its raw nonce together, shared by every object that signs in (the plugin is a singleton). A second `initialize` replaces the nonce in the plugin, and an older object then sends a raw nonce that does not match the token. Reset it on failure so the next tap retries.
- `serverClientId` is the Web client ID on both platforms; `clientId` is the iOS client ID on iOS and null on Android.
- `authenticate()` errors (`GoogleSignInException.code`): `canceled` and `interrupted` mean the user closed the sheet, show nothing. `clientConfigurationError` and `providerConfigurationError` mean a client or SHA-1 is missing. A missing `idToken` is a failure.
- Checked 2026-11-09 in the `google_sign_in_android` 7.2.18 README: a wrong SHA-1, package or Web client ID can come back as `canceled` after the user picks an account. The app cannot tell it from a real cancel, so log the code and description in debug builds; "the sheet closes and nothing happens" usually means a client setup problem.
- Checked 2026-11-09 in `gotrue` 2.27.3: `onAuthStateChange` can emit errors (for example a refresh that failed offline) and its docs require an `onError` on every `listen`; without one they become unhandled zone errors. Handle them where the repository wraps the stream instead of passing them to router listeners.
- Checked 2026-11-09 in `gotrue` 2.27.3: `signOut()` clears the local session and emits `signedOut` first, then calls the server and rethrows errors other than 401, 403 and 404 (for example no network). Treat a throw with `currentSession == null` as signed out here, and sign out of `google_sign_in` in a `finally` so it is not skipped.
- In unit tests, `GoogleSignInAccount` has a private constructor: mock it and add `// ignore: avoid_implementing_value_types`.

## Desktops: browser and loopback

1. `HttpServer.bind(InternetAddress.loopbackIPv4, 0)`: the system picks the port.
2. `redirectTo = http://127.0.0.1:<port>/auth`; `getOAuthSignInUrl(provider: google, redirectTo:)` adds the PKCE challenge and stores the verifier.
3. Open the URL with `url_launcher` (`LaunchMode.externalApplication`).
4. Answer the first `GET /auth` that has `code` or `error`; 404 anything else (favicon, repeats).
5. `exchangeCodeForSession(code)`, then the result page, then close the server.

Edge cases that matter:

- Write and close the HTTP response before closing the server (`close(force: true)` cuts an unsent page).
- The page's CSP: `default-src 'none'` blocks an inline `style` attribute; add `style-src 'unsafe-inline'` or drop the style.
- An `error` query (for example `access_denied` with `error_description`) is a refusal, not a cancel.
- A timeout for the whole wait (for example 5 minutes), and a shorter one for the exchange: once the browser came back, Cancel should not stop the sign-in, so the exchange needs its own limit.
- Cancel can come before the browser opens: check after building the URL and skip opening the browser. In the UI, also remember a Cancel pressed before the sign-in call started.
- `launchUrl` can throw (for example Linux without `xdg-open`), not only return false: treat both as "could not open the browser".
- A completer finished before anyone awaits it, while the function throws another error, becomes an unhandled error: call `completer.future.ignore()` when you create it.
- No own `state` needed: the code works only with this app's stored PKCE verifier. A local program that finds the port can still make that attempt fail (not sign in as someone else).
- Bring the app window back to the front after the browser returns (desktop window manager plugin of the project).
- macOS sandbox: `com.apple.security.network.server` in both the debug and release entitlements, or the bind fails in release builds only.

## Tests that pay off

- Loopback: a real `HttpClient` against the bound port (code, 404s, refusal, failed exchange, hung exchange, timeout, cancel before the browser, cancel after the browser came back, browser that throws, server closed after "no browser").
- ID token source: the hash goes to Google and the raw nonce to Supabase; one `initialize` shared between objects; retry after a failed `initialize`; the error code mapping.
- Live check per project: sign in on real devices with a test user while Audience is Testing. Passed on real devices on 2026-11-09. After "In production", a Gmail that was never a test user signed in on the first try with no change in the app (Android 13 debug build, 2026-11-09).
