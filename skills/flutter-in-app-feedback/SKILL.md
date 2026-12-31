---
name: flutter-in-app-feedback
description: Build in-app feedback for a Flutter app on all platforms. It is sent to your own endpoint (for example a Cloudflare Worker with D1), with an optional screenshot, and kept on the device while offline. Covers which HTTP answers keep or drop a saved feedback, a file outbox with atomic writes and limits, the race between sign-out clearing the outbox and a send in flight, counting text length as a JavaScript server does, a screenshot warning for apps that show private content, the double tap and back-while-sending traps, and testing multipart requests with `http`'s MockClient. Also covers a Google Form as a serverless endpoint for small reports, and opening it prefilled in the browser as a support link that needs no account. Use when the user asks to "add Send Feedback", "add a Google Form to Contact Support", "report AI output", "send a report to a Google Form", "report a bug from the app", "feedback with screenshot", "too many wrong question reports", or "keep feedback offline and send later".
---

# Flutter in-app feedback

Checked 2026-11-10 with Flutter 3.47.7, `http` 1.6.0 and `image_picker` 1.2.4. A Worker on `wrangler` 4.151.1 had unit tests and typecheck. **The Worker was not deployed, and nothing ran on a device.** Everything below comes from code, the package sources and unit or widget tests.

## 1. Request shape

- Without an image, send JSON. With one, send `multipart/form-data`: a `payload` part holding the same JSON, plus a `screenshot` file part.
- The client makes the feedback `id` (16 or more random URL-safe bytes). The server stores it once and answers "duplicate" to a repeat, so a resend after a timeout never makes two rows.
- Attach the app version, build, platform, device model, OS version, locale, and a random install id.
  - The install id must not be the account or the sync device id. Then a feedback is not tied to an account unless the user types an email.
- The server checks the image type from the file's first bytes, not from `Content-Type`.
- The server refuses a multipart body without `Content-Length`. `http`'s `MultipartRequest` sets it.
- Server limits for an endpoint with no app auth (decided 2026-11-21; unit tested, not under real traffic):
  - Read a JSON body through the stream with a byte cap. `request.text()` buffers all of a chunked body, which has no `Content-Length` to check first.
  - Install ids are made by the client, so count per IP too, per hour and per day, and add a daily cap over everyone. Keep the per-IP daily limit well under the global one, or one IP can fill it and lock everyone out.
  - Give each IP a share of the daily screenshot budget, or one sender uses the day's budget.
  - Answer every cap with `429`, so the app keeps the feedback and tries later. A retry of a stored id still answers "duplicate" at the cap: check the id first.

## 2. Keep or drop a saved feedback

| Answer | What the client does |
| --- | --- |
| 2xx, including "duplicate" | Remove it from the outbox |
| Network error, timeout, 5xx | Keep it and try again later |
| 429 | Keep it, and stop this flush (the rest would get 429 too) |
| 400, 411, 413, 422 | The data itself is bad: drop it. One with an image is first resent without the image |
| Any other 4xx (a wrong URL answers 404) | Keep it: a config fix or a server deploy can still deliver it |

- Flush when the main screen shows, never at launch.
- Run one flush at a time and share the running `Future`.
- Use a short timeout for JSON (about 10 s) and a longer one for an upload (about 30 s).
- After the status is read, ignore errors while draining the response body.

## 3. File outbox

- Put each feedback in `pending/<id>.json`, with `<id>.img` beside it.
  - Write to a temp file, then rename it (an atomic write).
  - Run all writes one at a time, through one chained `Future`.
- Check the id against `^[A-Za-z0-9_-]{8,64}$` before using it as a file name.
- Set limits: keep the newest 20. Only the newest 3 keep their image; older ones lose the image but keep the text. A payload file cut short is skipped, and dropped at the next trim.
- Order by file mtime, then `created_at`, then id. Clocks and names alone do not give a stable order.
- Use the app support directory, not documents (the user should not see it). On sign-out, delete the folder.

### The sign-out race

A send or flush that started before sign-out can write its feedback back after `clear()` deleted the folder. Then the next account's session sends the old user's text.

Fix it with a clear generation:

```dart
int get clears;                    // bumped by clear(), synchronously, before any await
Future<bool> add(FeedbackPayload p, {Uint8List? screenshot, int? ifClears});
```

- `send()` reads `outbox.clears` first and passes it as `ifClears`. `add` keeps nothing if `clears` has changed by then.
- A flush stops when `clears` changes between items.
- On sign-out, wrap the outbox clear in its own try/catch, so a file error never fails the sign-out.

## 4. Text and email checks

- A JavaScript server counts `string.length` in UTF-16 code units. Dart's `String.length` is UTF-16 too, so count with `.trim().length` and **not** `.characters.length`. One emoji is 2 units, which can push 2001 emoji over a 4000 limit.
- Use the same email regex and the same 254 limit as the server, so the server never refuses what the form accepted.
- Show the email field left to right (`textDirection: TextDirection.ltr`), so an address reads correctly in RTL languages.

## 5. Screenshot

- Pick from the gallery with `requestFullMetadata: false`. The default `true` can ask for the Photo Library permission on iOS (`image_picker` docs) just to read metadata the feedback must not carry.
- Pass `maxWidth` and `maxHeight` too. Desktop pickers ignore them, so check the file size before reading it.
- Re-encode before sending: this drops EXIF and location, and bakes the rotation into the pixels (see `flutter-image-compress`, section 5).
  - Long side at most 1600.
  - JPEG for an opaque image, PNG if it has real transparency.
  - Halve the size until it fits the server limit (for example 1.5 MB). Give up after 3 halvings.
- If the app shows private content (a clipboard, messages, notes), the user must choose to attach the screenshot. While one is attached, show a one-line warning that it can show that content.
- Keep the server's chat notification free of the image by default (only a note that one is stored). Delete stored images on a schedule, for example after 90 days.
- Decode the preview at its own size (`Image.memory(..., cacheHeight: 2 * height)`), not at full size.

## 6. Screen traps

- **Double tap.** The button is disabled only on the next frame, so two quick taps both pass `validate()` and each send makes its own id. Start the handler with `if (_sending) return;`.
- **Back while sending.** A send can take 30 s or more. Do not block back with `PopScope`, because the screen then feels frozen.
  - Capture `ScaffoldMessenger.of(context)` and `Navigator.of(context)` before the `await`.
  - If the screen is gone when the send ends, show the result on the screen below through the captured messenger.
- **Result messages.**
  - Sent or saved offline: close the screen and say which one.
  - Rate limited or failed: stay on the screen with the text kept and an inline error. Wrap the error in `Semantics(liveRegion: true)` so screen readers announce it.
- **A Send that does nothing.** With several rules (a type, a rating, a minimum length), a Send button greyed out until all are met gives no reason. Users tap it and nothing happens. Keep it enabled, disabled only while sending. When it is tapped too early, set a flag and show the first missing rule above it, in the order the form asks for them ("Pick a type.", "Write 35 more characters.", "Pick a star rating."). Recompute that line on every change, so it moves to the next rule and disappears when the form is ready. Checked 2026-11-28 on an Android phone.
  - When the flag is set, clear any older inline error (an oversized image, a failed send). Otherwise the old text sits in the same spot and hides what is missing.
  - If a field already shows its own length warning, hide it once the line above Send is up, so the same sentence is not shown twice.
- **One length counter.** When the rule is a total across fields (for example 80 characters), the per-field `maxLength` counters ("0/2000") compete with it. Pass `buildCounter` that returns `null` until a field is near its cap; `maxLength` still enforces it. Put the total bar right under the fields, not below unrelated controls.
- **Field labels that repeat the type chips.** If the type chips are "Bug / UX / Idea", do not label the fields "Bugs" and "Ideas" too. A field then looks tied to one type, and "UX" seems to have no field. Use labels that fit every type, such as "Problems" and "Suggestions".
- **Example hints.** A placeholder like "Added a note, then synced it." only fits one kind of app, and translators may turn it into an instruction. Mark it as an example ("E.g. signed in, opened a few screens, changed a setting.") and keep it general.
- **Visibility.** Hide the entry when no endpoint is configured (an empty or non-https URL), and add a remote switch that can only turn it off. The same switch also stops flushing saved feedback.

## 7. Tests

- In `http/testing`, `MockClient` turns every request into a plain `Request` (`lib/src/mock_client.dart` finalizes the body), so `request is MultipartRequest` is never true in the handler. Check `request.headers['content-type']` instead: it starts with `multipart/` or contains `json`.
- To hold a send in flight, await a `Completer` inside the `MockClient` handler. Use that for the double-tap and back-while-sending tests.
- Use an in-memory outbox with a public `clears` for the race tests. Test the file outbox on a temp directory, covering limits, order, bad ids and `clear()` during `add()`.

## 8. Without a server: a Google Form

For a small report (a reason and a note, no image), such as reporting AI output, a Google Form needs no backend. Checked 2026-11-16 with a real form and `http` 1.x.

- Create the form with short questions, then use **Get pre-filled link**. The link holds the form id (`/forms/d/e/<id>/viewform`) and one `entry.<number>` per question.
- POST `application/x-www-form-urlencoded` to `https://docs.google.com/forms/d/e/<id>/formResponse` with the `entry.<number>` fields. `http.post(url, body: {...})` with a `Map` encodes it that way. A real POST answered 200.
- In Settings, do not collect verified emails and do not limit to 1 response: both make the form require sign in, and a POST from the app then cannot land (not tested, from the Forms settings).
- **Make no question required.** Google Forms can answer 200 to a submission it rejects, so a required field left empty fails silently. 200 is the only success signal there is.
- The form id and entry ids are public by design. Anyone can post to the form, so keep it for low-stakes data and expect some spam.
- Treat any exception (timeout, offline, other) as "couldn't send": catch `Object`, so the sheet never stays stuck in sending.
- Say in the Privacy Policy what goes to the form, and that the image is not sent.

### Open the form prefilled in the browser (a support link)

For a Contact Support row, opening the form is simpler than posting to it: the user writes in the browser and Google checks the required questions. Checked 2026-11-27 with a real form in Chrome.

- Why: a GitHub issue form needs a GitHub account; many testers have none. A form open to anyone with the link needs no sign in. Offer the form first, then email and GitHub.
- The link: `https://docs.google.com/forms/d/e/<public id>/viewform?usp=pp_url&entry.<n>=<value>`. The public id (after `/d/e/`) is not the edit id (after `/d/` in the editor URL). **Get pre-filled link** in the editor gives both the public id and the `entry.<n>` ids.
- Encode each value with `Uri.encodeComponent`: a space becomes `%20` and a `+` becomes `%2B`. Checked live: a paragraph question kept `%0A` as new lines and `+` as a plus.
- Prefill only text questions (version, device, app state). Leave the kind of report and the description to the user, and they can be required here, as the browser shows Google's own error.
- Renaming a question keeps its `entry.<n>`. Deleting it and adding it again gives a new one, and builds already out keep sending the old one. Keep the ids in one config file with that note.
- Settings to check: anyone with the link, no sign in, emails not collected or "responder input", no one-response limit.
- An email way beside it: `mailto:<address>?subject=...&body=...` built with `Uri.encodeComponent` as well. `Uri(queryParameters: ...)` writes a space as `+` (form encoding), which a mail app can show as is (from the Dart `Uri` docs, not checked in a mail app). Put the details under a line in the body and leave room above it for the message.
- Not verified: how long a prefilled `viewform` URL can be before Google refuses it. Keep the prefill to a few lines.

### Device lines in the link

Checked 2026-11-30 with `device_info_plus` 13.3.0, unit tests only (no mail app or form opened).

- Lines like `App: 1.2.0 (12)`, `OS: iOS 26.1`, `Device: iPhone 17 Pro`. Skip a line whose value is unknown, and skip the whole block when all are empty.
- iOS: `systemName` and `systemVersion`, and `modelName` for the marketing name (`utsname.machine` is only the code, like `iPhone18,1`). Android: `version.release` and `manufacturer` with `model`.
- Leave out ids (`identifierForVendor`) and the device's own name (`IosDeviceInfo.name`), which can hold the owner's name.
- To change where feedback goes without a release, put the whole link in Remote Config (`feedback_url`), not only the address: one idea in both places, and it can also change the subject or move from a mail to a form. A form's details field needs its own key (`feedback_details_field`), read only together with the remote link, since the bundled field belongs to the bundled form.
  - Accept only a `mailto:` whose path is one plain address (strict pattern, no `%` or comma) or an `https:` link with a host. Otherwise use the bundled link and its field.
  - `Uri.tryParse` accepts escapes that are not UTF-8 (`?subject=G%F3p`), and `queryParametersAll` then throws `FormatException`, so tapping the row does nothing. Read the query once in a `try` while checking the link.
  - It never shows a row hidden for lack of a bundled link. Unit tested 2026-12-31, no mail app or form opened.
- Add the block only when the configured link does not set it already: keep a `body=` that the mailto has, or an `entry.<n>` the form link has. Check a form field id against `^entry\.\d+$` before adding it.

## 9. "Wrong answer" reports in a quiz app

Decided 2026-12-27 after two mistaken reports sent a minute apart by one install, during a mock exam. Unit and widget tests only; the effect on the number of reports is not measured yet.

- Show the report button on a question only once the correct answer shows: after answering, and on the result page. Before that, people report an answer they have not seen, or may take a flag icon for "review later".
- For the reason "wrong answer", show the app's answer in the form and ask which one is right. Keep Send disabled until one is picked: that question is the visible missing step.
- Send the picked answer's text, not its number. With shuffled answers the number on screen differs from the question bank.
- A report opened from a screenshot can start while the answer is still hidden. Pass the answers to the form only when they are revealed, or the form gives the answer away. Test the hidden state on every screen that opens it.
- Do not force a note on every report or tighten the rate limit for this: both also stop the useful reports.

## Not verified yet

- Real devices: the picker on macOS, Windows and Linux, and camera photos keeping their orientation through `image_picker`'s own resize on Android.
- A deployed Worker: the rate limits under real traffic, and the D1 size limits for stored images.
