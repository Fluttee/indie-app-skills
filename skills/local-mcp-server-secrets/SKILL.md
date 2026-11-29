---
name: local-mcp-server-secrets
description: Build a local (stdio) MCP server that uses a secret (API key, service token) from its own environment without letting the calling agent send that secret elsewhere. Covers binding the target host to the environment too, refusing other hosts and schemes, URL normalizing pitfalls, never following redirects (custom auth headers survive cross-origin redirects), and bounding tool arguments. Use when writing or reviewing an MCP tool that takes a URL, host or endpoint and calls it with a configured key, or when asked "is my MCP server safe with a service key".
---

# Local MCP server with a secret

An MCP tool's arguments come from the model, so treat them as untrusted: a prompt injected into the agent's context (a web page, an issue, a file) can choose them. Keeping the key out of the tool arguments is not enough if the tool also lets the model choose where the request goes.

Verified 2026-11-29 on a TypeScript stdio server (`@modelcontextprotocol/sdk` 1.x, Node 22, built-in `fetch`), with unit tests and a live stdio call. Items marked "not tested" come from the Fetch spec and a code review.

## Checklist

1. **The target comes from the environment, like the key.** Read `<NAME>_URL` next to `<NAME>_KEY`. A URL argument, if kept for convenience, is only compared with it, and the request always goes to the configured origin, never to the argument's text. A mismatch is a tool error that names the allowed origin. No configured URL is an error, not a default.
2. **Compare origins, not strings.** Parse both with `new URL(...)` and compare `.origin`: it drops userinfo (`https://evil@real.host`), paths and queries, lowercases the host, and keeps the port and scheme. A trailing-dot host, another port, `http` against `https`, and a suffix host (`real.host.evil.com`) all differ and are refused.
3. **Check the scheme before any "add https://" helper.** A helper that prefixes `https://` to anything without `http(s)://` turns `ftp://real.host` into `https://ftp://real.host`, which parses with host `ftp`. Refuse any other `scheme://` first. Match `^[a-z][a-z0-9+.-]*://`, not just `scheme:`, or `localhost:54321` (host and port, no scheme) is refused too.
4. **Never follow redirects with the key attached.** Pass `redirect: "error"` to `fetch`. The Fetch spec drops `Authorization` on a cross-origin redirect, but a custom header such as `apikey` or `x-api-key` is sent on (from the spec and undici behavior, not tested against a live redirect). A refused redirect surfaces as a plain network error, so name it in the message:
   - Node 22 (undici) throws `TypeError: fetch failed` whose `err.cause.message` is `"unexpected redirect"` (verified 2026-11-29, Node 22.23, against a local 301 server). Check `err.cause` for `/redirect/i` and say "the URL redirects; use the final https:// URL".
   - Browsers throw `TypeError: Failed to fetch` with no cause, the same as CORS or DNS failures. Give a general hint instead: an `http://` URL (not localhost) usually redirects to `https://`, and a custom domain may redirect too.
5. **Bound list and string arguments in the schema** (`z.array(z.string().max(63)).max(200)`), so one call cannot fan out into thousands of requests with the key.
6. **Return findings, not raw data**, when the key can read more than the agent needs (row values, tokens). The agent's context may be logged or sent on.

## Tests to keep

- The configured origin is used when the call passes no URL, or the same origin written differently (case, trailing slash, path, userinfo).
- Refused: another host, another port, a trailing dot, another scheme, a suffix host, `ftp://`, no configured URL.
- Allowed: `localhost:<port>` and `http://localhost:<port>` for local stacks, when configured that way.
- Every request carries `redirect: "error"` (a fake `fetch` that records its `init`).
