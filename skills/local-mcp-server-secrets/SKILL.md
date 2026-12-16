---
name: local-mcp-server-secrets
description: Build a local MCP server safely, over stdio with a secret (API key, service token) from its own environment, or over HTTP on 127.0.0.1 inside a desktop app, without letting the calling agent send a secret elsewhere or act past the person. Covers binding the target host to the environment too, refusing other hosts and schemes, URL normalizing pitfalls, never following redirects (custom auth headers survive cross-origin redirects), and bounding tool arguments. Use when writing or reviewing an MCP tool that takes a URL, host or endpoint and calls it with a configured key, or when asked "is my MCP server safe with a service key".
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

## MCP over HTTP inside a desktop app

Verified 2026-12-16 on an Electron app (Node 24) with `@modelcontextprotocol/server` 2.5.0, unit tests and a live Claude Code run.

1. **SDK:** `createMcpHandler(factory).fetch(request)` takes a web `Request`, so it mounts on any web-standard router (Hono: `app.all('/mcp', (c) => handler.fetch(c.req.raw))`) with no Node adapter. It is stateless, serves clients of the 2025 protocol by default, and caps the body at 4 MiB. Dependencies are zod, OpenTelemetry API and the core package, far fewer than `@modelcontextprotocol/sdk` 1.x.
2. **Any web page can call 127.0.0.1.** Check `Host` (DNS rebinding), refuse every request with an `Origin` header (agents send none), send no CORS headers, and require a Bearer token. Give the agent a token of its own, apart from any browser extension's, with a button to replace it.
3. **What is missing is the guard.** If the agent must not publish, pay or send, make no such tool, and keep a test on the exact list of tool names. A live run asked to publish anyway answered that it had no tool for it.
4. **Freeze what the person just approved.** When a job reads its content later than the click that started it, an agent edit in between changes what goes out. Refuse edits to anything a live job points at.
5. **File paths from the agent:** absolute only, an allow list of types, `realpath` first and check the type again, because `photo.png` can be a link to a private key.
6. **Same rules as the form.** Validate after the same trimming the app does, report limits in the read tools, and return what a draft still lacks, so the agent does not find out from the person later.
7. **Partial updates:** say that only the given fields change, and refuse empty strings where they would wipe the person's text.

Connect Claude Code: `claude mcp add --transport http --scope user <name> http://127.0.0.1:<port>/mcp --header "Authorization: Bearer <token>"`. In `claude -p`, `--allowedTools` and `--disallowedTools` take every word after them: send the prompt on stdin.

## Tests to keep

- The configured origin is used when the call passes no URL, or the same origin written differently (case, trailing slash, path, userinfo).
- Refused: another host, another port, a trailing dot, another scheme, a suffix host, `ftp://`, no configured URL.
- Allowed: `localhost:<port>` and `http://localhost:<port>` for local stacks, when configured that way.
- Every request carries `redirect: "error"` (a fake `fetch` that records its `init`).
