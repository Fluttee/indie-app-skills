---
name: flutter-share-app-sheet
description: Build a "Share app" sheet in a Flutter app - a QR of the app's download page, the link shown under it, Copy link and Share buttons, with utm sources that tell the QR from a shared link. Use when adding or reviewing an in-app "Share app" / "Invite friends" entry.
---

# Share app sheet (Flutter)

Checked 2026-11-29 with Flutter 3.50+, `share_plus` 13.x, `pretty_qr_code` 3.6.x, in three shipped apps.

## Layout

A bottom sheet (a dialog on wide windows if the app has a wide layout), top to bottom:

1. Title ("Share app"), then one muted line: "Scan with another phone to get the app." ("device" if the app also runs on desktop).
2. QR of the download page, dark modules on a white box in both themes (scanners read dark on light best). Wrap it in `Semantics(image: true, label: ...)` + `ExcludeSemantics`.
3. **The link as plain text under the QR**, `uri.host + uri.path` (no query), muted color. Without it, people do not know what "Copy link" will copy. It does not need to be tappable.
4. Copy link (outlined): copies the full link, then the label turns into "Link copied" with a check icon for about 2 s (a `Timer`, cancelled in `dispose`).
5. Share (filled): opens the system share sheet with a short sentence plus the link.
6. Errors (copy failed, share sheet did not open) shown as text inside the sheet: a SnackBar sits behind the modal barrier.

## Links

- One page, e.g. `https://<site>/app`, that sends each platform to its store (or opens the app via App Links / Universal Links when installed).
- Two `utm_source` values on it: one for the copied/shared link (e.g. `app_share`), one for the QR (e.g. `app_qr`). Forward `utm_source` from the page to Google Play as `referrer=utm_source%3D<value>` so Play Console and Firebase first-open source tell them apart.
- Keep the values `[a-z0-9_]` so a redirect script can validate them with a strict regex.
- The text under the QR shows the link without the query: same destination, shorter, and it does not expose the tracking value.

## Platform details

- **iPad / macOS**: `ShareParams.sharePositionOrigin` is required for the popover. Anchor it to the top edge of the sheet so the popover opens in the dimmed space above and leaves the QR visible:
  ```dart
  final box = context.findRenderObject();
  final origin = box is RenderBox && box.hasSize
      ? box.localToGlobal(Offset.zero) & Size(box.size.width, 1)
      : null;
  ```
- **Edge-to-edge Android**: `useSafeArea: true` on `showModalBottomSheet` does not pad the bottom; wrap the content in `SafeArea(top: false)` or add `MediaQuery.viewPaddingOf(context).bottom` so the buttons stay above the navigation bar.
- **Tab shells with nested navigators**: `useRootNavigator: true` so the sheet covers the tab bar.
- **QR with a logo in the middle**: use error correction `H` (about 30% recoverable) and keep the logo `scale` around 0.22. Without a logo, `M` is enough.
- **Clipboard sync apps**: if the app watches the clipboard, tell the watcher to skip the link it just copied.

## Tests

- Find the link text (`host/path`) and the QR's semantics label.
- Mock `SystemChannels.platform` `Clipboard.setData` to read what was copied (the full link with `utm_source`), then pump 2 s and expect the label back.
- Inject the share call through a provider/function so the test records the text and can make it fail.
- To prove a QR with a logo still scans: render it in a throwaway widget test (`precacheImage` the logo inside `tester.runAsync`, then `matchesGoldenFile` with `--update-goldens`), decode the PNG with OpenCV `cv2.QRCodeDetector().detectAndDecode(img)[0]` and compare with the link. Delete the throwaway test and PNG afterwards.
- Bundle the logo as a small PNG (about 160 px, a few KB) made by the project's icon script, not the 1024 px source.
