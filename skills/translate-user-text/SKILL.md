---
name: translate-user-text
description: Add a Translate button under text users write (chat, feedback, comments) in an app with a backend. Covers why Google Translate's keyless endpoint fails from cloud servers although it works on a laptop, the official fallback, saving one translation per text and language, access checks, a daily limit, a remote off switch, and hiding the button with on-device language detection in Flutter. Use when the user says "translate chat", "add a Translate button", "use the free Google Translate API", or a translate call returns 429 with a "Sorry..." page.
---

# Translate text that users write

Checked 2026-12-25 on a Supabase project (Edge Function, Postgres 17) with a Flutter 3.50 app.

## The keyless Google endpoint does not work from a server

`https://translate.googleapis.com/translate_a/single?client=gtx&sl=auto&dt=t&dj=1&tl=<lang>` (text as `q` in a form POST) is unofficial and has no contract.

- From a home connection it translated 4 of 4 texts.
- The same code from a hosted Supabase Edge Function (`ap-northeast-2`) got HTTP 429 and an HTML "Sorry..." page, 18 calls of 18. A call from the database host (`pg_net`) got the same. It was the first traffic of the day, so this is a block on the addresses, not our volume.
- **Test it from the deployed server before building on it.** A test on a laptop proves nothing. A throwaway function with fixed texts, guarded by a random header, answers in a minute. Delete it after.
- Do not rotate addresses to get around the block. Use the official API: Cloud Translation (NMT), first 500,000 characters a month free, then 20 USD per million (price page read 2026-12-25). It needs a key and billing. **Not called yet.**

## Shape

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
