---
name: workers-mcp-server
description: Add a remote MCP server (tools only, browser sign-in with OAuth or static Bearer tokens) to a Cloudflare Worker, sized for the 10 ms CPU of the Free plan. Covers measured CPU of the official server package, mcp-lite and a hand-written endpoint, what a stateless endpoint must answer for both the 2026-07-28 and the 2025 protocol, mounting it next to Hono csrf(), API tokens an owner creates and revokes, testing with the official client inside Vitest, and tool design that keeps an agent from misreading numbers. Use when asked "add an MCP server to my Worker", "let Claude Code or Codex read my SaaS data", "API tokens for agents", "agents should sign in through the browser", "Codex or Claude Code cannot log in to my MCP server", "MCP on Workers Free", or when /mcp answers 403 or 405 unexpectedly.
---

# MCP server on a Cloudflare Worker

Checked 2026-12-24 with Hono 4.13, wrangler 4.166.0, `@modelcontextprotocol/client` 2.6.0, vitest 5.1.1. CPU was measured on a deployed Worker (Free plan) with made-up data. The endpoint was tested on Miniflare with the official client and on `wrangler dev` with real Claude Code and Codex; Claude Code was also checked against production, Codex there is **not verified** yet.

People should sign in through the browser instead of copying a token: read [references/oauth-sign-in.md](references/oauth-sign-in.md) first. With Supabase as the sign-in, see `supabase-oauth-mcp-server`. For a local server holding a developer's own keys, see `local-mcp-server-secrets`.

## Pick the implementation by CPU

One `tools/call`, CPU per request on the edge, before any database work:

| Way | CPU | Notes |
| --- | --- | --- |
| `@modelcontextprotocol/server` 2.6.0, `McpServer` with zod | 3 to 33 ms, median about 14 | 30 requests |
| Same package, low-level `Server` | 1 to 19 ms, median 5 | 17 requests |
| `mcp-lite` 0.10.0 | 0 to 4 ms | 17 requests; last release 11/2025, stops at protocol 2025-06-18 |
| Hand-written | 0 ms (rounded) | 18 requests |

- On Free (10 ms) the official server leaves little or nothing for the queries. On Paid, prefer it: less protocol code to own.
- The small samples show the size of the gap, not exact figures. Measure again after a major release.

## What a stateless, tools-only endpoint must do

One path, one JSON answer per POST, no session id, no stream.

- `GET` and `DELETE`: 405 with `Allow: POST`.
- Notifications (no `id`): 202, empty body.
- `Origin` present and not your own: 403. Agents send none.
- 2025 clients: answer `initialize` (echo a version you support, else your newest 2025 one), `ping`, `tools/list`, `tools/call`. Keep nothing from `initialize`.
- 2026-07-28 clients: no `initialize`. Each request carries `_meta["io.modelcontextprotocol/protocolVersion"]` and `clientCapabilities`, and the headers `MCP-Protocol-Version`, `Mcp-Method`, and `Mcp-Name` for `tools/call`. Check that headers and body agree (error -32020), refuse an unknown version with -32022 and the supported list, answer `server/discover`, and put `resultType: "complete"` in results. `Mcp-Name` may come as `=?base64?...?=`.
- A tool that fails returns a normal result with `isError: true` and a sentence the agent can act on. Protocol errors are only for broken requests.

## Traps

- Hono's `csrf()` answers 403 to a `DELETE` or an odd content type before the route runs. Mount the MCP route before it. That is safe only when the route never reads a cookie.
- Hide write tools from read-only tokens in `tools/list` **and** refuse them in the call.
- Text other people wrote (names, labels) reaches the agent: say in `instructions` that it is data, and strip control and bidirectional characters when storing it.

## Tokens

- 256 random bits with a readable prefix. Store the SHA-256 and the first few characters, show the token once in the POST response, never in a URL or a redirect.
- Ask for a recent sign-in to create one. Revoking must stay easy.
- Join the token to its creator and account on every request, so removing the person or closing the account stops it at once.
- Write `last_used_at` at most once an hour, or every read costs a database write.
- Limit per token, and limit wrong tokens per network.
- Claude Code, Codex and Cursor accept a static `Authorization: Bearer` header. ChatGPT needs OAuth (from its docs, 2026-12-24). For people, OAuth is the better default: users found copying a token too many steps.

## Tools an agent does not misread

- One table of tools behind both the MCP and a plain JSON API: same checks, same numbers.
- `null` means not loaded, never zero. Give the last day, whether it is complete, and whether it can still change.
- Never offer a sum of daily active users as a number of people: return the distinct count and the daily average under different names.
- Make writes idempotent with a caller-given `ref`, so an agent that retries does not write twice.

## Test

Run the official client in the test process, once per protocol generation, with a `fetch` that calls the Worker:

```ts
const transport = new StreamableHTTPClientTransport(new URL('https://app.example/mcp'), {
  requestInit: { headers: { authorization: `Bearer ${token}` } },
  fetch: (url, init) => worker.fetch(new Request(url as string, init as RequestInit), env),
});
const client = new Client({ name: 'test', version: '1.0.0' }, { versionNegotiation: { mode: 'auto' } }); // and 'legacy'
```

Assert that `legacy` sent `initialize` and `auto` did not, or both runs may test the same path.
