---
name: server-llm-provider-neutral
description: Call a text model from a backend (Supabase Edge Function or any server) without tying the app to one AI provider. Two request formats (OpenAI chat completions and Anthropic Messages) cover most providers; admins pick format, endpoint, model and key at run time, the key sits in Supabase Vault, and a paid call runs once per result with a run id so retries never pay twice. Use when the user says "don't depend on one AI provider", "let the admin change the model or key", "store the AI key securely", "AI feature for paid users only", "generate once and save", or plans a server-side AI draft, summary or translation.
---

# Provider-neutral server LLM call

Checked 2026-12-07 on a Supabase project (Postgres 17 migration with a throwaway-Postgres RLS suite, Deno 2.9 Edge Functions with unit tests on fake fetch). The migrations ran on the hosted project (Vault extension 0.3.1 present by default). Verified 2026-12-08: `vault.create_secret` on the hosted project, and live calls in the OpenAI format to NVIDIA (`https://integrate.api.nvidia.com/v1`, `nvidia/nemotron-3-ultra-550b-a55b`): a connection test and a full draft. **Not verified yet**: a live Anthropic-format call and the other preset endpoints below.

## Shape

- One interface, two adapters: `generate({system, prompt, maxTokens}) -> {text, inputTokens?, outputTokens?}`, plus `listModels(settings) -> string[]`. File `functions/_shared/<text_model>.ts`, imported by each function with a relative path.
- Settings at run time, not in env: `format` (`openai` | `anthropic`), `baseUrl` with the version path (`https://api.openai.com/v1`, `https://api.anthropic.com/v1`), `model`, `key`. A new provider or model is an admin edit, not a deploy.
- Plain `fetch`, no SDK: one vendor's SDK does not reach the other format, and OpenAI-compatible hosts differ in small ways.

## The two requests

| | OpenAI format | Anthropic format |
|---|---|---|
| URL | `{base}/chat/completions` | `{base}/messages` |
| Auth | `Authorization: Bearer <key>` | `x-api-key: <key>`, `anthropic-version` header |
| Body | `model`, `messages` with a `system` message first | `model`, `max_tokens` (required), top-level `system`, `messages` |
| Text | `choices[0].message.content` | join every `content[]` block with `type == "text"` (thinking blocks come first on models that think) |
| Errors to map | `message.refusal`, `finish_reason` `length` or `content_filter` | `stop_reason` `refusal` (category in `stop_details`) or `max_tokens` |
| Tokens | `usage.prompt_tokens`, `usage.completion_tokens` | `usage.input_tokens` + `cache_creation_input_tokens` + `cache_read_input_tokens`, `usage.output_tokens` |
| Model list | `GET {base}/models`, Bearer, ids in `data[].id` | `GET {base}/models?limit=1000`, same headers as messages, ids in `data[].id` |

- Send no output-cap field in the OpenAI format: hosts disagree (`max_tokens` vs `max_completion_tokens`, reasoning models reject one). Bound the output from the prompt instead.
- Send no sampling parameters (`temperature`, `top_p`) in the Anthropic format: newer API versions reject them.
- `anthropic-version`: `2026-10-21` per Anthropic's docs in late 2026; a code reviewer suggested the older `2023-06-01`. Unverified which one third-party Anthropic-format hosts accept: test with one real call before release.
- `redirect: "error"` on fetch, so a redirect never carries the key to another host. Add a timeout (`AbortSignal.timeout`) under the function's wall clock: a Supabase Edge Function may run 150 s on the Free plan, 400 s on paid plans (Supabase docs, 2026-12), and only self-hosting changes it. 140 s left room to record the failure.
- Report a timeout as its own error, not as a network failure: on timeout Deno's `fetch` (and `res.text()`, the signal covers the body) rejects with a `DOMException` named `TimeoutError` (checked with Deno 2.9). Wrap both. Otherwise a slow model reads as "can't reach the endpoint".
- **Extra request fields** set by the admin (a JSON object column) and spread into every body **before** the request's own fields (`{...extra, model, messages}`), so `model`, `messages`, `system` and `max_tokens` (Anthropic) always win; drop `stream`, the reply is read as one JSON body. Reject those keys and non-objects in the setter too, so the admin sees why. This is how a provider-specific option reaches one host without code for it. Size check: Postgres measures `jsonb::text`, which adds a space after `:` and `,`, so give the page a lower limit than the column check. Warn on the page that the field is not for secrets: it shows on the page and in the admin log.
- **Reasoning models can run past the timeout.** NVIDIA Nemotron 3 Ultra on `integrate.api.nvidia.com` thinks by default: a 7-answer draft (about 770 tokens in) ran past 90 s. With the extra field `{"chat_template_kwargs": {"enable_thinking": false}}` the same draft took about 8 s and 350 output tokens (verified 2026-12-08). The connection test (one word out) took under 1 s either way, so a passing test does not prove the real call fits.
- Ask for one JSON object and parse leniently: take the text between the first `{` and the last `}`, drop unknown keys, enforce length limits on the server (cut at a sentence end, then a space).

## Key in Supabase Vault, edited from an admin web

- Settings table in a `private` schema (not exposed by the API): one row, `format`, `base_url` (check `^https://`), `model`, `key_hint` (last 4 chars).
- `admin_set_ai_settings(format, base_url, model, key default null)`, `SECURITY DEFINER`, admin + MFA check first. With a key: `vault.create_secret(key, '<name>', '<desc>')` the first time, `vault.update_secret(id, key)` after. Call them through `execute` so the migration still loads where Vault is missing (local test Postgres), and raise a clear error there.
- Without a key, refuse a change of host: the saved key would otherwise be sent to the new host.
- Never return the key: admin reads show `key_hint`; the admin log records `key_changed` and the hint only.
- The function reads `{format, base_url, model, key}` from one `SECURITY DEFINER` function granted to `service_role` only (`vault.decrypted_secrets` by name).
- Test stub: a `vault` schema with a `secrets` table, a `decrypted_secrets` view and `create_secret` / `update_secret` SQL functions is enough for RLS tests.

## Paid calls: once per result, never twice

- A result row with `status` `generating / ready / failed`, unique on what it is for (e.g. app + cycle). A start function (service role only) checks ownership, eligibility and the paid plan, then inserts with `on conflict do nothing` (a race returns "busy").
- Each start sets a new `run_id`; finish and fail must name it. A run that timed out and was replaced cannot save over the new one.
- `ready` returns the saved row with no call. `generating` under N minutes returns "busy". `failed` may retry, but after 3 failures allow one try per hour, so a provider outage or unreadable output does not become a stream of paid calls.
- Free users never reach the model: lock the feature instead of generating a preview and hiding it.

## Calls started by the database, and summaries that must not invent

Unit tests with a fake model and a hosted deploy, 2026-12-25. **Not run yet with a real model.**

- `pg_net` does not wait as long as a model takes. Check the shared secret, claim one row, answer 202, and do the work in `EdgeRuntime.waitUntil`. Answer 200 when nothing is due.
- Give each source text an id in the prompt and ask for the ids behind every point. Drop a point whose ids are not in the input, so the model cannot add one of its own.
- Ship the feature switched off. Turn it on once the app version that shows the result is live, or results (and notifications) go to apps that cannot show them.
- `supabase secrets set` run at the same moment as `functions deploy` printed "Finished" but the secret was not stored (seen once, CLI 2.122). Set secrets on their own first, then check `supabase secrets list` and call the function with a wrong secret: 401 means it is loaded, 500 means it is missing.

## Data sent to the model

- Build the facts in SQL (`SECURITY DEFINER`, revoked from clients) and store the snapshot on the row, so the owner can see what the text was based on.
- Filter by the exact relation (tester rows of this cycle), not by a time window on the parent, or unrelated rows leak in.
- Say in the privacy policy that this data goes to an AI provider when the user asks for it.

## Admin page for the model (what the owner asked for after a bare first version)

A form of format + endpoint + model + "Set, ends in 1234 / Replace key" was judged "missing things". What it needs:

- **Provider presets** in a select: picking one fills format and endpoint (shown read-only under it); only **Custom** shows format and endpoint fields. Keep presets on the client and store a `provider` column for display; the server still validates only format and `https://`. Presets used (from each provider's docs, **not called yet**): OpenAI `https://api.openai.com/v1`, Anthropic `https://api.anthropic.com/v1`, Google Gemini `https://generativelanguage.googleapis.com/v1beta/openai` (OpenAI format), OpenRouter `https://openrouter.ai/api/v1`, DeepSeek `https://api.deepseek.com`.
- **A default model** per preset where you know a current id; "empty uses the one shown" as the placeholder. Elsewhere do not hard-code ids (they change fast): fill an `<input list>` from the provider's `/models`, loaded on the server with the saved key. Show the list only while the shown host is the saved one.
- **API key as one field**: a password input whose placeholder is `••••••••••••<last 4>`; paste a new key to replace, empty keeps it. No "Replace key" button, and the key still never comes to the browser.
- **Test connection** button: a tiny generate call on the server with the saved settings, timed, mapped to words: 401/403 key rejected, 404 model not found (endpoint not found for `/models`), 429 rate limited, 5xx provider error, network unreachable, other bad reply. A truncated reply still proves the connection. Keep the last result on the settings row and clear it on every save.
- Stats the admin watches: drafts and failures in 7 days, success rate, tokens per call (30-day average), last call, the latest errors; plus the feature's on/off switch on the same page.

## Admin-only function that holds the key

- A separate Edge Function for admin actions (`test`, `models`). Check the caller by running an admin read RPC (one that calls the admin + MFA guard) with **the caller's token** (anon key + `Authorization` header); only then read the key with the service role. Map the RPC error: `42501` is 403, a PostgREST 401 or `PGRST3xx` is 401 (session expired), anything else 500, so the page can tell "sign in again" from "not an admin".
- Answer provider failures as 200 with `ok` / `error` in the body, auth problems as 401/403; the browser's `functions.invoke` throws on non-2xx, which hides the body.
- CORS: answer `OPTIONS` and send `Access-Control-Allow-Origin` on every reply; `*` is acceptable with a Bearer token (no cookies).
- Redact provider error text before it reaches the browser or logs: some endpoints echo the request (replace the key itself, `Bearer …` and `sk-…`-shaped strings).
- A test that runs while the admin saves new settings must not be recorded as theirs: pass the settings' `updated_at` read at the start and update `where updated_at = <it>`.

## Gotchas

- **Supabase refuses an `UPDATE` or `DELETE` without `WHERE` in any function a client calls** (verified 2026-12-07 on a hosted project: the `authenticator` role has `session_preload_libraries = supautils, safeupdate`). The error is `UPDATE requires a WHERE clause`, even inside a `SECURITY DEFINER` function, so a one-row settings table still needs `where id`. A plain local Postgres has no safeupdate, so tests pass and the hosted call fails. Guard: after loading the migrations in the test database, split each `pg_proc.prosrc` in the app schemas on `;` and fail on `update`/`delete from` statements with no `where`. Top-level backfills in a migration are fine: they run as `postgres` through the CLI, not through the API.
- Postgres `greatest(null, 0)` is `0`, not null (`greatest` ignores nulls). To keep "not reported" apart from zero, write `case when x >= 0 then x end`.
- Adding parameters to a function the deployed code already calls: drop the old signature and create the new one with the extra parameters **defaulted**; the old call with named args (PostgREST) keeps working. Push the migration before deploying code that sends the new arguments.
- Compare hosts on the client exactly as the server does (same regex, no `new URL()` normalization of case or `:443`), or the page allows a save the server rejects.
