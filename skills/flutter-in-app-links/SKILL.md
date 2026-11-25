---
name: flutter-in-app-links
description: Open web links from a Flutter app in an in-app browser (Chrome Custom Tabs on Android, SFSafariViewController on iOS) so people do not leave the app, while store pages, mail and other schemes still go to their own app. Covers url_launcher's inAppBrowserView, the WebView fallback, why not a plain WebView for pages with Google sign-in, and a testable link rule. Use when adding any "open link" (terms, privacy, help, guides, consoles, opt-in pages), or when a review says links throw users out of the app.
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
