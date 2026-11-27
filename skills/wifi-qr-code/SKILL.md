---
name: wifi-qr-code
description: Read, write and show a Wi-Fi network as the `WIFI:` text that phone cameras scan to join (the ZXing / Wi-Fi Alliance format) in a Flutter or any app. Covers the field escaping, quotes, the security values (WPA covers WPA2/WPA3), SSID and password limits, detecting the text safely, drawing a QR code a camera reads (quiet zone, dark on white in a dark theme, module size), and copying the password alone. Use when an app should "show a Wi-Fi QR", "share Wi-Fi like Xiaomi/iPhone", recognize a copied Wi-Fi text, or build a "New Wi-Fi" form.
---

# Wi-Fi QR code

Written 2026-11-27. "Verified" means checked in code that built, passed tests and ran on an Android phone on that date. Another phone's camera read a WPA network's QR drawn as below (checked 2026-11-27). **Not verified yet:** open and hidden networks.

## The text

```
WIFI:T:WPA;S:My Network;P:secret;H:true;;
```

- Fields: `T` security, `S` SSID, `P` password, `H:true` hidden. Any order, each ends with `;`, and the whole text ends with an extra `;`.
- `T` values: `WPA` (cameras join WPA2 and WPA3 transition networks with it too), `WEP`, `nopass` for an open network, `SAE` for WPA3 only (Android reads it; not verified on iOS). An empty or missing `T` with no password is also open.
- Escape `\ ; , : "` in values with a backslash, both when writing and when reading.
- Quotes: some generators wrap a value in `"..."`. Strip them only when the value both starts with an unescaped `"` and ends with one, and is at least 2 characters. Otherwise the quotes belong to the value (a password may start with a quote).
- Write the prefix as `WIFI:` in capitals. Accept any case when reading (`wifi:` texts exist).
- A text with a blank SSID is not a network: refuse it when parsing.

## Limits for a "New Wi-Fi" form

- SSID: at most 32 **bytes** in UTF-8, not 32 characters (an emoji takes 4). Use a formatter that refuses the edit when `utf8.encode(text).length > 32`.
- WPA password: 8 to 63 characters. A form can cap at 63; the minimum 8 needs its own message, so decide on purpose.
- An open network needs no password: hide the field, and let Enter on the name save.
- `WPA/WPA2/WPA3` is a clearer label than `WPA` for the `WPA` value.

## Detecting a copied Wi-Fi text

- Check the whole text, trimmed, starts with `WIFI:` (any case) and parses with a non-blank SSID. Don't search inside a longer text.
- Cap the length you parse (for example 1000 characters) so a huge clipboard text is not scanned on every rebuild.
- In a list, show the network name, never the raw text: the raw text holds the password. The same goes for selection previews, rename hints and anything else that quotes an item's text.

## Drawing the QR (verified on Android, Flutter `pretty_qr_code` 3.6 with `qr` 3.0)

- Build it from the trimmed text with `WIFI:` uppercased. Error correction `M` is enough.
- `QrCode.fromData` throws when the text is too long for any version: catch it and show no code instead of crashing.
- Quiet zone of 4 modules on every side, on white, **also in a dark theme**. Many cameras do not read a light-on-dark code.
- Square modules (`PrettyQrSmoothSymbol(roundFactor: 0)`) in black: the plainest for a camera.
- Size from the module count: `units = moduleCount + 8`, `unit = min(maxWidth / units, max(4, 200 / units))`, side `unit * units`. A short text gets a code about 200 px wide; a long one keeps modules at least 4 px as far as the width allows.
- Give the image a semantics label (for example "Scan with another phone's camera to join") and a short caption under it.

## Reading a Wi-Fi QR in the app (verified on Android, `mobile_scanner` 7.5)

- The faster way to add a network than typing it: scan the QR another phone shows (Android 10+: Wi-Fi, the network, Share; iOS 18 and macOS 15: the Passwords app, Wi-Fi) or a router's sticker. The app cannot read the saved password itself.
- `Barcode.rawValue` is the whole `WIFI:...` text, fields in the order the maker chose (`S` before `T`, `H:false` are common): parse it with the same reader as a pasted text, not `barcode.wifi`, so one parser decides.
- `onDetect` fires many times a second while the code is in view: set a "done" flag before `Navigator.pop`, or the page pops twice.
- Put the text in the input like a paste (at the cursor), so any QR works: a link becomes a link, a note a note.

## The password in a details view

- Mask it with a fixed number of dots, so the mask does not tell its length, with an eye button to show it.
- Copy the password alone with the private mark (`clipboard-private-mark`) so keyboards and clipboard managers skip it. If the app watches the clipboard itself, have it ignore this copy so the password does not come back as a new item (verified on Android).
- On Android 13 and up the system shows its own "copied" notice: skip the app's own message there (`android-copy-confirmation`).
