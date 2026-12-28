---
name: translate-user-text
description: Add a Translate button under text users write (chat, feedback, comments) in an app with a backend. Covers why Google Translate's keyless endpoint fails from cloud servers although it works on a laptop, calling it from the user's device instead (free, no key), the official API, saving one translation per text and language, access checks, a daily limit, a remote off switch, and hiding the button with on-device language detection in Flutter. Use when the user says "translate chat", "add a Translate button", "use the free Google Translate API", or a translate call returns 429 with a "Sorry..." page.
---

# Translate text that users write

Checked 2026-12-25 and 2026-12-26 on a Supabase project (Edge Function, Postgres 17) with a Flutter 3.50 app.

## The keyless Google endpoint does not work from a server

`https://translate.googleapis.com/translate_a/single?client=gtx&sl=auto&dt=t&dj=1&tl=<lang>` (text as `q` in a form POST) is unofficial and has no contract.

- From a home connection it translated 4 of 4 texts.
- The same code from a hosted Supabase Edge Function (`ap-northeast-2`) got HTTP 429 and an HTML "Sorry..." page, 18 calls of 18. A call from the database host (`pg_net`) got the same. It was the first traffic of the day, so this is a block on the addresses, not our volume.
- **Test it from the deployed server before building on it.** A test on a laptop proves nothing. A throwaway function with fixed texts, guarded by a random header, answers in a minute. Delete it after.
- Do not rotate addresses to get around the block. Call it from the user's device (next section), or use the official API: Cloud Translation (NMT), first 500,000 characters a month free, then 20 USD per million (price page read 2026-12-25). It needs a key and billing. **Not called yet.**

## Free, without a key: call it from the user's device

Tried from a Mac on a home connection, 2026-12-26: short and long texts (about 2,300 to 3,000 characters), by GET and by POST, all HTTP 200. On an Android phone on Wi-Fi (release build, 2026-12-26) it worked, until the block below. **Not tried yet on mobile data.**

- Both `translate.googleapis.com/translate_a/single` (`client=gtx`, `dt=t`) and `clients5.google.com/translate_a/t` (`client=dict-chrome-ex`) take a form POST with the text as `q`, and answer `access-control-allow-origin: *`. Use POST, so the text is not in a URL.
- The first answers `[[["<translated>","<original>",...],...],null,"<source language>"]`: join the pieces, a long text comes in several. The second answers `[["<translated>","<source>"]]`, or `["<translated>"]` when the request names the source language.
- **A home network gets blocked too** (seen 2026-12-26, after many test calls). The block is a **302 to `google.com/sorry`**, not only a 429, and IPv4 and IPv6 are blocked apart: the same phone fails at times and works at times. Treat every status but 200 as refused.
- The block was per address: 0 of 30 calls passed at `translate.googleapis.com` while 30 of 30 passed at `clients5.google.com`. Ask the second one once when the first refuses (any status but 200), not when there is no network. With that, 12 of 12 translations passed on the phone during the block. The second address can translate worse (Spanish "giro el teléfono", turn the phone, came back as "switch on the phone").
- Dart package `u_translator` 0.1.0 (pub.dev) has both addresses, a timeout and `translateOrThrow`, but does not switch by itself. `init(service:)` changes one shared instance: call it right before `translateOrThrow`, with no await in between, and pass the test `client` each time.
- Set a timeout, and turn every failure (no network, not 200, an HTML page, an empty translation) into an error. Packages that give back the original text on failure look like a translation that did nothing.
- What you lose against the server: no shared saved copy, no daily limit, and a fix needs an app release. Keep the remote switch to hide the button at once when Google blocks or changes the endpoint. An app that is already open hides it at its next config read.
- Do not keep the server version as a fallback for the free one: it is refused.
- Privacy policy: the device sends the text to Google, and Google sees the user's network address.
- Styled text (links, bold, icons): do not translate each piece alone. Send the whole text with a numbered tag for each piece, `<a i=0>Read the </a><a i=1>terms</a>`, and rebuild from the answer. Checked 2026-12-28 on both addresses, English to vi, ja, de, fr and ar:
  - The tags come back in the word order of the new language, and an empty tag (for an icon) stays. Escape `&`, `<` and `>` before sending; the answer has them as plain characters.
  - Google also leaves out the last `</a>`, or writes one twice (Japanese, 2026-12-29). Accept both: with that, 3 sentences in 12 languages could all be read, 36 of 36 (the last one checked with a unit test, not live).
  - Google can break a tag (`<a của ông i=21>`, seen with 26 one-word pieces) or empty one (German). Show the original when a tag is broken, or when a link or an icon is lost.
- Dart package `translator` 1.0.4 (GET, no timeout) does the same with less control.

## Shape with a server (official API)

1. The app sends `{kind, id, lang}`, never the text. The server reads the text itself, so nobody can use the function as a free translator.
2. A `start` SQL function (service role only) checks the switch, that this user may read the text (same rule as the read policy, blocked users included), the saved copy, then the daily count. It returns `off`, `not_found`, `exists`, `limit` or `started` with the text.
3. The function calls the translator and saves with `finish`: one row per text and language, first one wins, shared by all readers. A failed save still returns the translation.
4. Reply codes: 404 not found, 429 limit, 502 translator failed, 503 off.

- Count a call when it starts, not when it works. Failed calls then use up the limit too, which also limits calls while the translator is blocking you.
- Put the on/off switch in remote config and hide the button when it is off. A blocked translator then needs no app release. Text already translated on screen keeps its "See original".
- Say in the privacy policy that the text a user chooses to translate goes to the translation provider. Recheck Data safety on Play.

## Hide the button when the text is already in the reader's language (Flutter)

- `fast_language_detector` ^1.0.0: plain Dart, no network, no native code.
- Short texts are guessed badly among all languages. Ask twice: first with `whitelist` set to the app's own languages, then with no whitelist only when the first finds nothing.
- Remove links and email addresses first, and set a minimum length (4).
- Looked at and not used: `google_mlkit_language_id` (native ML Kit, more to disclose), `flutter_langdetect` (old), `language_detector` (sends the text to Google), `betto_lang_detector` (0.1.0).
