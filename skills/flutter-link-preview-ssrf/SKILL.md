---
name: flutter-link-preview-ssrf
description: Read link previews (Open Graph title, description, image) in a Flutter app without letting a link reach the user's local network. Covers `metalink`'s `RequestPolicy.secure()`, why it checks only the host text and not what the name resolves to, a resolved-address validator, size and pixel caps for the page and its image, and keeping previews local and sealed. Use when adding link previews or any feature that fetches a URL the user copied, pasted or received.
---

# Flutter link preview without SSRF

Checked 2026-11-09 on Flutter 3.47.7, `metalink` 2.2.0.

## 1. Why a link preview is risky

A preview fetches a URL the app did not choose: a copied, pasted or received link. On a phone or laptop, that request comes from inside the user's network. A link to `http://192.168.1.1/` reads the router's page, `169.254.169.254` a cloud metadata service. The page also picks the image URL (`og:image`), so that fetch is just as untrusted. Fetch only when the user asks (a tap), not on display.

## 2. `metalink` and its secure policy

`MetaLink.extract(url, options: MetaLinkClientOptions(fetch: FetchOptions(requestPolicy: RequestPolicy.secure()), extract: ExtractOptions(maxImages: 1, maxIcons: 0)))` reads Open Graph, Twitter cards, JSON-LD and the page's own title. `result.metadataOrNull` is null on failure; `result.primaryError` says why.

`RequestPolicy.secure()` (verified in its source):

- Rejects local names (`localhost`, `.local`, `.internal`, `metadata`), private, loopback, link-local and CGNAT IPv4 literals, numeric tricks (`2130706433`, `0x7f.0.0.1`), unique-local and link-local IPv6, IPv4 mapped in IPv6, and non-ASCII or percent-encoded hosts
- Checks every redirect hop (`requireInspectableRedirects: true`)
- Does **not** resolve DNS: its own doc says hostname-to-address checks belong to the transport. So `192-168-1-1.nip.io`, or any name the attacker points at `127.0.0.1`, passes

`FetchOptions.maxBytes` defaults to 512 KB for the page. `MetaLink.extract` makes and closes its own client, and caches nothing unless a cache store is passed.

## 3. Add a resolved-address check

`RequestPolicy.secure(additionalValidator: ...)` runs after the text check, for the first URL and each redirect. Resolve the host and reject if any address is unsafe. Reuse the package's own address check, `unsafeTargetReason` in `package:metalink/src/network/request_target_safety.dart`. It is not exported, so the import needs `// ignore: implementation_imports`, and a package update can move it:

```dart
Future<RequestPolicyDecision> checkTarget(RequestTarget target) async {
  final List<InternetAddress> addresses;
  try {
    addresses = await lookup(target.uri.host); // InternetAddress.lookup
  } catch (_) {
    return const RequestPolicyDecision.reject('The host could not be found.');
  }
  if (addresses.isEmpty) {
    return const RequestPolicyDecision.reject('The host could not be found.');
  }
  for (final address in addresses) {
    final reason = unsafeTargetReason(Uri(scheme: 'https', host: address.address));
    if (reason != null) return RequestPolicyDecision.reject(reason);
  }
  return const RequestPolicyDecision.allow();
}
```

Inject `lookup` so a test can return `127.0.0.1`, `fd00::1` or `::ffff:192.168.1.1` with no network. The HTTP client resolves the name again, so a DNS rebinding between the two lookups still gets through. Closing that needs a transport that connects to the checked address (not done here).

## 4. The image

- Read it with the same policy and a byte cap: `RequestEngine(fetcher: HttpFetcher()).execute(url, options: fetchOptions, purpose: RequestPurpose.enrichment, maxBytes: 5 * 1024 * 1024)`. Drop it when `!response.isOk`, `response.truncated`, or the content type (lowercased) is not `image/*`. Close the `HttpFetcher` in `finally`
- Check the pixel count from the header before decoding (`ui.ImageDescriptor.encoded`): a PNG decodes in full whatever `targetWidth` asks, 4 bytes a pixel, and a 40 MP PNG can be under 5 MB. A cap near 16 MP is enough for a small preview
- Keep a small copy (about 600 px), not the original. See the `flutter-image-compress` skill for JPEG on every platform

## 5. Keeping it

A preview says what the link was. If the app encrypts its history, seal the preview the same way, with associated data naming the item and the account, keep it on the device only, and delete it with its item (delete, prune, clear, sign-out).

## Not verified

- Behaviour behind a proxy (`proxyTargetValidator`)
- Web builds: `InternetAddress.lookup` needs `dart:io`
