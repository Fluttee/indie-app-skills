---
name: flutter-in-app-links
description: Open web links from a Flutter app in an in-app browser (Chrome Custom Tabs on Android, SFSafariViewController on iOS) so people do not leave the app, while store pages, mail and other schemes still go to their own app. Covers url_launcher's inAppBrowserView, the WebView fallback, why not a plain WebView for pages with Google sign-in, and a testable link rule. Also hiding a website donation or outside-payment link when its pages are opened from the app (store anti-steering). Use when adding any "open link" (terms, privacy, help, guides, consoles, opt-in pages), or when a review says links throw users out of the app.
---

# Links open over the app, not outside it

Default for every app: a web link opens **over the app** (Back returns to it). Sending people to the external browser makes them leave the app, and many do not come back.

Checked on 2026-11-24 by reading url_launcher_android 6.3.35 and url_launcher_ios 6.4.2 sources, and on an Android phone. Earlier projects applied the same rule to terms and privacy pages.

## Which mode for which link

| Link | Mode | Why |
|---|---|---|
| Own web pages (terms, privacy, help, guides, blog) | `LaunchMode.inAppBrowserView` | Stays in the app |
| Third-party pages that need a Google or other login (Play Console, Play testing opt-in, dashboards) | `inAppBrowserView` | Custom Tabs and the Safari view share the browser's sign-in. Google blocks its sign-in inside embedded WebViews (`disallowed_useragent`, from Google's OAuth policy, not tested here) |
| Store app pages (`play.google.com/store/...`, `apps.apple.com`, `market://`, `itms-apps://`) | `LaunchMode.externalApplication` | The store app installs, updates and rates. A web page cannot |
| `mailto:`, `tel:`, `sms:`, maps, other apps' deep links | `externalApplication` | They only work in their own app |
| Payment checkouts | See `flutter-hosted-checkout-system-browser` | Need a return to the app |

Use `inAppWebView` (or `webview_flutter`) only for a page the app controls and must script or style, with no third-party login.

## What url_launcher does

- Android, `inAppBrowserView`: opens a Custom Tab (`CustomTabsIntent.launchUrl`). If no browser supports Custom Tabs, it falls back to the plugin's own `WebViewActivity`. Custom headers that are not CORS-safelisted also force the WebView.
- iOS, `inAppBrowserView`: `SFSafariViewController`.
- Desktop and web: the default browser.
- iOS results that look like failures but already showed the page (read in url_launcher_ios 6.4.2 `_mapInAppLoadResult` and `URLLaunchSession.swift`, not run on an iPhone yet):
  - Closed before the first load finished: `launchUrl` returns `false`.
  - Load failed (offline, bad host): throws `PlatformException(code: 'Error')` while the Safari view stays up with its error page.
  - A fallback to `externalApplication` on either one opens Safari on top. Fall back only on the other errors (`argument_error`, no UI).
- Android `inAppBrowserView` never returns `false`: url_launcher_android 6.3.35 throws `ACTIVITY_NOT_FOUND` when nothing opened, so falling back on an exception is safe there.
- Neither mode needs a manifest `<queries>` entry to launch. `canLaunchUrl` and `supportsLaunchMode` do need one on Android 11+, so prefer calling `launchUrl` and handling `false`.

## One helper with a testable rule

```dart
/// Whether [uri] opens over the app instead of in another app.
bool opensInApp(Uri uri) {
  if (uri.scheme != 'https' && uri.scheme != 'http') return false;
  return !(uri.host == 'play.google.com' && uri.path.startsWith('/store/'));
  // Add 'apps.apple.com' etc. for the stores the app links to.
}

/// [launch] is `(uri, mode) => launchUrl(uri, mode: mode)`; tests pass a fake.
Future<bool> openLink(
  Uri uri,
  Future<bool> Function(Uri uri, LaunchMode mode) launch,
) async {
  if (opensInApp(uri)) {
    try {
      // Do not check the result: iOS returns false when the person closed
      // the Safari view before it loaded. It was shown, so do not reopen.
      await launch(uri, LaunchMode.inAppBrowserView);
      return true;
    } on PlatformException catch (e) {
      // iOS: the Safari view is up with its own load error (offline).
      if (e.code == 'Error') return true;
    } catch (_) {}
  }
  try {
    return await launch(uri, LaunchMode.externalApplication);
  } catch (_) {
    return false;
  }
}
```

- Put it behind a provider or a static hook so widget tests record the URIs instead of launching.
- Unit test `opensInApp` with each kind of link the app uses, and `openLink` with a fake `launch`: in-app true, in-app false, `Error` thrown (one launch each), other error thrown (falls back once).
- When it returns `false`, show a short message (and, for mail, copy the address).
- Audit with a search for `launchUrl` and `LaunchMode.externalApplication`. Every external use should be a store page, mail or another app.

## Links from downloaded content to other people's sites

Data the app downloads (a notice, a source, a news item) can point to an official website or to a Facebook, TikTok, Zalo or YouTube post. Open the social ones with `externalApplication`, so the user's signed-in app shows them (Facebook in an in-app browser often asks to sign in), and every other site with the in-app browser helper like the rest of the app. Decide by host: equal to the domain or ending with `.<domain>` (so `m.facebook.com` counts and `notfacebook.com` or `facebook.com.example.vn` do not), and unit test both sides. Short hosts worth listing: `fb.com`, `fb.me`, `fb.watch`, `vt.tiktok.com` (via `tiktok.com`), `youtu.be`. Not verified on a device: a government site with a broken TLS certificate or a PDF may show an error in the in-app browser, where the user still has an "open in browser" control (decided 2026-12-03).

## Own site with a donation or outside-payment link

App Store guideline 3.1.1 and Google Play's payments policy let an app take money for itself (tips, donations to the developer, unlocks) only through in-app purchase, and forbid links or buttons that lead there to other payment ways (from the guideline text, not re-read for this note; the US storefront has its own exceptions). A page of the app's website opened over the app counts. So a website with a bank QR or donate page must hide that link when the page came from the app.

Pattern (added 2026-12-02, checked in desktop Chrome only; sessionStorage inside SFSafariViewController and Custom Tabs is **not verified on a device**):

- App: the open-link helper adds `from=app` to every URL whose host is the app's own site, keeping the other parameters and the fragment (`uri.replace(queryParameters: {...uri.queryParametersAll, 'from': 'app'})`). Leave other hosts, `mailto:` and social links unchanged. Unit test the tagging and that the helper passes the tagged URI to the launcher.
- Website: a small script in `<head>` (not deferred, so nothing flashes) reads `from=app`, saves a flag in `sessionStorage`, sets `data-from-app` on `<html>` and removes the parameter with `history.replaceState`. CSS hides `[data-from-app] [data-donate-link]`. The donate page itself redirects to `/` when the flag is set, so a typed or pasted link does not show it either.
- If `sessionStorage` throws, keep the parameter in the address, so a reload still hides the link.
- One place in the app: when every link goes through one or two opener providers (an external one and an in-app browser one), wrap both with the tagging (`(uri) => launch(tag(uri, site: currentSite()))`), reading the site host from config at each open. Links added later are then covered without a list (done 2026-12-11, unit tested).
- A docs generator on the same site (Astro Starlight, VitePress, Docusaurus) does not load the hand-written pages' `<head>` scripts. Keep the flag logic in its own file and add it to the generator's head config too (Starlight: `head: [{ tag: 'script', attrs: { src: '/from-app.js' } }]`; an external `'self'` script passes its hash-based meta CSP), with the hiding rule in its custom CSS. Otherwise a docs page the app opens forgets the flag (verified 2026-12-11 in desktop Chrome: the flag set on a policy page carries to a Starlight page in the same tab).
- `sessionStorage` is per origin. When the app opens two of the owner's sites that link to each other (the app site and a personal or maker site), both need the same head script, and each one adds `from=app` to its links to the other site while the flag is set. Match by exact hostname (`new URL(href).hostname === "<other-site>"`), not an `href^=` prefix: a link written without the trailing slash misses a `"https://<site>/"` prefix (done 2026-12-03, checked in desktop Chrome).
- `sessionStorage` is per tab. A `target=_blank` link with `noopener` starts without the flag, so keep internal links in the same tab.
- Do not put the donate link on pages the app opens directly (home, privacy, terms), and not in content the app also renders natively (blog bodies sent as JSON). Older app versions without the tag then need several taps to reach it.
- Never show the donate page or QR inside the app itself.

Versions already in the stores do not tag (decided and done 2026-12-03, not yet observed on a device). List every place the app opens the site and where each link comes from, then cover what can change without a release:

- Links read from Remote Config (privacy, terms, profile): set the remote values with `?from=app`. Only builds that already read that key get it, so check which release added the key. A link hardcoded in an older build cannot be changed.
- Links inside content the app downloads (post body HTML, schedule JSON with a "view on website" `url`): add `from=app` when building those JSON files, only to links the app opens in the browser. Leave the links the app routes itself (post slugs, in-app pages, same-post anchors): the app compares their path, and an anchor link with an added query may stop scrolling to the anchor. Mirror the app's routing rules exactly. A broad prefix rule leaves browser-opened pages (category lists) untagged. Never tag the `url` the app shares with other people.
- Hardcoded links in older builds (a "website" button) stay untagged until users update. Weigh that leftover against waiting for the release before the donate link goes live.
- Keep the in-code tagging as the main rule for new builds. A list of `?from=app` values in config misses links added later, and a remote value typed without it would leak.
- When Remote Config was empty before, adding one parameter must leave the others on their local defaults: check that the app treats a missing parameter as "use local", not as invalid.

Vietnamese bank QR on the donate page (checked 2026-12-02 with `vietqr` 1.2.0 on npm, MIT, by VietQR/Casso):

- From 1.2.0 the package makes the VietQR (EMVCo, NAPAS 247) payload and a plain QR image offline. No API key, no request, except `getBanks()`. `genQRCodeBase64({ bank, accountNumber, accountName, amount, memo, media })` returns an axios-like object: the result is `response.data` (`code` `"00"`, `data.qrDataURL`, `data.accountName` upper case without accents). `bank` takes a 6-digit BIN or a short name (`findBank`).
- Make the codes at build time (static site data file), one per suggested amount plus one without an amount, and fail the build when `code` is not `"00"`. The decoded payloads were checked with OpenCV. Scanning with a real bank app is **not verified** by the author: have the account owner scan one before deploying.
- Use PNG, not SVG, so a phone can long-press the code and save it as a photo to open in the bank app. Show it with `aspect-ratio: 1` and `image-rendering: pixelated`, on a white background in dark mode too.
- `vietqr` draws at error correction M only. For a logo over the middle, take the payload from `generateQR({ ..., template: "text" })` (same validation, `data.qrCode`) and draw it with `qrcode` (npm, 1.5.4 checked) `toDataURL(payload, { errorCorrectionLevel: "H", margin: 2, scale: 8 })`. A whole-number `scale` keeps modules even under `pixelated`. A logo of 20% of the width (about 5% of the area) laid over with CSS decoded fine from a screenshot (OpenCV). The saved PNG has no logo, which scans even more easily.
- `navigator.clipboard` is undefined on plain http other than localhost (a LAN IP preview), so show copy buttons only when it exists.
- `<a download>` with a data URL may do nothing in Zalo or Facebook in-app browsers (**not verified**), so also tell people to long-press the code.
- Amount buttons that swap the image: on load, sync the image with the checked radio, because reload and Back restore the radio but not the `hidden` state.
