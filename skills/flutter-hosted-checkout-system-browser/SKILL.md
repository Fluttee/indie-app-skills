---
name: flutter-hosted-checkout-system-browser
description: Open a hosted payment checkout page (Mercado Pago Checkout Pro and similar redirect checkouts) from a Flutter app in the system browser tab (Chrome Custom Tabs, ASWebAuthenticationSession) with flutter_web_auth_2 instead of an embedded WebView, return to the app through a custom-scheme back URL, and verify the payment with the gateway API. Use when a checkout opened in a WebView hides "pay with account" or login options, when the gateway deprecates WebView integrations, or when moving a WebView payment screen to a browser tab.
---

# Hosted checkout in the system browser (Flutter)

Checked 2026-11-09 against Mercado Pago developer docs, `flutter_web_auth_2` 5.1.0 source and `package_info_plus` 10.2.0. Static analysis only: items marked **(not verified)** were not tested on a device.

Placeholders: `<scheme>` (callback scheme), `<package>` (Android application id / iOS bundle id).

## Why not a WebView

- Mercado Pago deprecated WebView integrations on 2023-11-29 and shut down old ones on 2024-12-10. Its docs: "The WebView integration model, which includes a login attempt from an embedded browser, is disabled for all integrations."
- Symptom: Checkout Pro in a WebView shows only card and cash. "Pay with Mercado Pago account" (login, balance, saved cards) is missing, while the same preference on the web shows it. WebView settings cannot fix it.
- The gateway's answer is Chrome Custom Tabs (Android) and Safari View Controller / ASWebAuthenticationSession (iOS). Other gateways with account login (wallets, banks) often have the same rule: check their mobile docs before building a WebView screen.

## Pick the package

| Option | Fits | Limits |
|---|---|---|
| `flutter_web_auth_2` | Opens the tab, waits for a redirect to the callback scheme, closes the tab and returns the URL. Closing the tab throws `PlatformException(CANCELED)` | iOS shows the system "wants to use ... to Sign In" alert (unless `preferEphemeral: true`, which drops the shared Safari login) |
| `url_launcher` `inAppBrowserView` + `app_links` | No iOS alert | Listen for the deep link yourself. Android cannot close a Custom Tab from code |
| `flutter_custom_tabs` (Mercado Pago docs sample) | Same as their docs | Same limits as `url_launcher` |

## Callback scheme rules (flutter_web_auth_2)

- The plugin asserts `^[a-z][a-z\d+.-]*$`: lowercase, no underscore. An application id with `_` or uppercase cannot be the scheme.
- Chrome lowercases the scheme, and Android intent matching is case-sensitive, so keep it lowercase.
- Android callbacks are keyed by scheme only. Use a fixed scheme and put the package in the host, so two apps on one device do not both match the same filter:

```xml
<!-- inside <activity android:name="com.linusu.flutter_web_auth_2.CallbackActivity" android:exported="true"> -->
<intent-filter>
    <action android:name="android.intent.action.VIEW" />
    <category android:name="android.intent.category.DEFAULT" />
    <category android:name="android.intent.category.BROWSABLE" />
    <data android:scheme="<scheme>" android:host="${applicationId}" />
</intent-filter>
```

- `${applicationId}` includes flavor suffixes and equals `PackageInfo.packageName` at runtime.
- The scheme must not contain the gateway's own app scheme, even as a part. Mercado Pago (checkout JS read 2026-11-10) gets deep-link back URLs as `https://<scheme>://...` and removes `https://` only if the URL has no `mercadopago://`, `mercadolibre://` or `meli://` anywhere: a substring test, not a prefix test. `<brand>.mercadopago://` keeps the prefix, and the browser shows `DNS_PROBE_FINISHED_NXDOMAIN` for host `<brand>.mercadopago` (seen on a real payment). Use plain lowercase letters, e.g. `<brand>payment`. That the fixed scheme returns to the app after a real payment is **(not verified)** yet.
- iOS needs no `Info.plist` entry: ASWebAuthenticationSession catches the scheme itself.
- One `CallbackActivity` can hold several intent-filters (one per feature) as long as the schemes differ.

## Preference (Mercado Pago)

```json
"back_urls": {
  "success": "<scheme>://<package>/success",
  "pending": "<scheme>://<package>/pending",
  "failure": "<scheme>://<package>/failure"
},
"auto_return": "approved",
"external_reference": "<uuid per checkout>"
```

- Do not use `localhost` or `127.0.0.1` in `back_urls`: the checkout ends with "Something went wrong".
- Custom-scheme `back_urls` are in the official mobile docs. **(not verified)** on every country site.
- `auto_return: approved` redirects only approved payments. Cash vouchers (pending) return only when the buyer taps "back to site".

## Verify, do not trust the URL

The callback URL carries `payment_id`, `status`, `external_reference`, but any app can open a custom-scheme URL. After `authenticate` returns or throws:

1. With `payment_id`: `GET /v1/payments/{id}` and check `external_reference` matches.
2. Without it (tab closed, e.g. after a cash voucher): `GET /v1/payments/search?external_reference=...&sort=date_created&criteria=desc`.
3. Search is eventually consistent: retry 2 to 3 times with a short delay before treating "no payment" as cancelled. Otherwise a buyer who pays and closes the tab before the auto-return is charged with no order.
4. If any result is `approved`, it is paid (the buyer can retry inside the checkout, so a rejected payment may sit next to it). `pending`, `in_process`, `authorized`: create the order unpaid. Anything else: cancelled.

## Screen lifecycle

- Keep a small loading route under the tab. Block back (`PopScope(canPop: false)`) once the tab opened, until the status is checked, so leaving cannot drop a paid payment.
- Call the finish callback even if the route is already unmounted, guarded by a `finished` flag so it runs once.
- `Navigator.pop` ignores `PopScope`; only `maybePop` and system back respect it.
- Put timeouts on the API calls, since an http call without one can hang the loading screen.

## Security note

Creating the preference and reading payments with the gateway access token inside the app exposes the token. Prefer a server endpoint (or the store plugin's webhook) for both. Keep the in-app token only where the product already ships it that way.
