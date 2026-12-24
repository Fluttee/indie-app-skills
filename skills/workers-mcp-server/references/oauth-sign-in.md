# Browser sign-in for the MCP server (OAuth)

Checked 2026-12-24 with `@cloudflare/workers-oauth-provider` 1.5.0, Hono 4, a Worker with its own user sessions in D1. Real Claude Code and codex-cli 0.166.0 signed in against `wrangler dev`; Claude Code also signed in and read data in production. **Not verified:** Codex against production, ChatGPT, Cursor.

The user runs one command (`claude mcp add --transport http <name> <url>`, `codex mcp add <name> --url <url>`), the browser opens, they sign in and press Allow. Prefer it to a token the user has to copy; keep tokens for scripts. `claude mcp add` saves to the current folder only by default: add `--scope user` to have the server in every project.

## CPU (Free plan, 10 ms)

A bare Worker with the package, no database, median / max: token check 1 / 7 ms, Allow page 2 / 7, pressing Allow 4 / 8, `/oauth/token` 2.5 / 8. A full app right after a deploy: 1 to 25 ms on `/mcp` with an unknown token, 7 to 13 ms on the OAuth routes (14 requests in all, none cut). Real tool calls from Claude Code, with a few database queries each: 3 to 7 ms, 15 ms for the first one.

## Design that worked

- Use `OAuthAuthorizationServer` next to the existing router, not the wrapper that owns the whole Worker. Mount `/.well-known/*`, `/oauth/*` and `/mcp` before `csrf()`, `/authorize` after it.
- One database row per connection, with a random key used as the package's `userId`. Check that row first on every call and KV second: disconnecting works at once (KV can lag by up to a minute), and KV holds no email or user id.
- `/mcp` without a token: 401 with `WWW-Authenticate: Bearer resource_metadata="<origin>/.well-known/oauth-protected-resource/mcp"`. That header starts the whole flow.
- Not signed in at `/authorize`: save the path in a short-lived cookie and go to the sign-in page **before** parsing the request, so a stranger causes no KV write. Follow the cookie only to `/authorize?`. Clear it at sign-out.
- Ask for a recent sign-in. Give the POST a longer window than the page, or it runs out while being read.
- The agent's name is whatever it claims. Show the destination host, and warn when it is not this computer.

## Traps

- **Client ID metadata documents (CIMD) broke Codex.** With them advertised, Codex sends a web address as `client_id` and the server must fetch it at sign-in and at renewals. chatgpt.com answered that fetch with 403 from workerd on a Mac, while curl got 200 (not tried from Cloudflare's network). Turned off (`clientIdMetadataDocumentEnabled: false`), Codex and Claude Code both register themselves.
- CSP `form-action` is applied to the redirect after the form post (Chrome). Add the agent's redirect origin on the Allow page. A host name can hold characters CSP reads as syntax: allow only `[a-z0-9.-]`, else fall back to the scheme.
- KV Free has 1,000 writes and 1,000 lists a day. A sign-in is 5 writes, each hourly renewal 2. Limit renewals per connection, answering `temporarily_unavailable` with 429: `invalid_grant` makes the package revoke the grant.
- Count a shared daily registration cap only for valid registrations (inside `clientRegistrationCallback`), or junk posts lock everyone out.
- Revocation answers 200 to any token, so do no KV work after it without checking the connection first.

## Test with real agents, without touching the user's setup

- `CODEX_HOME=<tmp> codex mcp login <name> --no-browser`, `CLAUDE_CONFIG_DIR=<tmp> claude mcp login <name> --no-browser`: both print the address and take the callback address pasted back. Claude Code needs a real terminal (a pty). A small script with a session cookie can play the browser.
- Run `mcp logout` in both afterwards: credentials may be in the system keychain.
- Unit tests with a hand-made client passed while Codex failed. Only the real one found it.
