---
name: run-user-cli-agent-from-app
description: Let a desktop app run the person's own coding CLI (Claude Code) in the background, so the app writes drafts with AI while the maker pays for none and keeps no key. Covers finding the binary from an app opened from the Dock, the headless flags that shut out the person's own config, a one-run one-project MCP token, spending caps, reading why a run failed, approving what the agent wrote without a race, and the wording rules that keep drafts truthful. Use when building "bring your own AI" into an Electron or other local app, when spawning `claude -p` from code, or when asked "how do other apps use the user's Claude Code".
---

# Run the person's own CLI agent from an app

The app starts the agent; the person sees finished drafts, not a terminal. Asking people to copy an MCP command and think up a prompt is where they stop.

Verified 2026-12-16 on macOS with Claude Code 2.1.348, Electron 45, Node 24: one link to a strategy, a voice and 5 drafts took 25 to 50 seconds and about 0.13 USD of API prices with Sonnet (the cost was measured once). Not verified: Windows, a CLI installed through nvm, a signed-out CLI, other CLIs.

## Find the binary

- An app opened from the Dock does not get the terminal's PATH. Try `~/.local/bin`, `/opt/homebrew/bin`, `/usr/local/bin`, `~/.claude/local`, `~/.npm-global/bin`, then PATH, then ask the login shell once: `$SHELL -ilc 'command -v claude'` with a 5 second limit.
- Remember a miss for about 30 seconds (a login shell costs half a second or more, and every page asks), but look again when the person presses the button.
- Give the child a PATH with the binary's own folder in it. On Windows delete `Path` before setting `PATH`.
- Started from inside Claude Code, drop `CLAUDECODE` and `CLAUDE_CODE_ENTRYPOINT` from the child's environment.

## Start it

`claude -p --model sonnet --output-format json --max-budget-usd 0.5 --no-session-persistence --setting-sources '' --strict-mcp-config --mcp-config <file> --tools WebFetch --allowedTools mcp__<server> 'WebFetch(domain:<project host>)'`

- The prompt goes on stdin: `--allowedTools` takes every word after it.
- `--setting-sources ''` keeps the person's CLAUDE.md, hooks and permissions out. People who sign in through `settings.json` (Bedrock, `apiKeyHelper`) are shut out too.
- `--tools` removes the shell and the file tools instead of hoping they are denied.
- The MCP token goes in a config file with mode 0600, deleted after the run and cleaned at the next start. Arguments are visible in the process list.
- Add a time limit of your own, and stop the child when the app quits.
- Say on the button what it uses and the most it can cost. With a subscription it counts against the plan's limit instead.

## A token per run

The agent reads web pages, so plan for a page that steers it. Give each run a random token that the local MCP server maps to one project and a short tool list, and that dies with the run. On the server, for a run:

- other projects do not exist, also when reached through a child id;
- text the person already wrote cannot be replaced, only empty fields filled;
- fields that are used later without an approval cannot be written;
- no file attachments, and a cap on how much one run may write.
- calls of one run go one at a time: the agent sends tool calls in parallel, and each would pass a "max 5" check before any is counted;
- what it picks from a list it picks by number, so it cannot save a link that was not in the list.

## Approve without a race

- What an agent writes starts as a draft, and only the person's click clears it.
- The approve button carries the version the person saw (`updated_at`). A draft that changed since stays on the list.
- The agent's own update carries the version it read. Without that, a change of date made from an old read can put old words back over the person's edit and keep the approval.
- New words from the agent bring the draft state back. A new date does not.
- Whatever fills a form or a browser later must refuse a draft.

## When it fails

Read `subtype` and `result` of the JSON, not the exit code. `error_max_budget_usd`: the cap. `/login`, "Invalid API key": sign in. "limit": the plan is used up. A run that was cut short after writing something counts as done.

## Brief for posts

Each of these fixed something seen in a real run:

- "Nothing about the maker's own life, machine or reasons unless a page says it." Without it a post said "I share a Mac with other users", which no page said.
- Return the time zone with the project and say times are in it. Without it posts were timed in UTC.
- Cap communities the person does not own (Reddit, groups) at one post a week, in the server too. With Reddit as the only channel the agent planned five.
- "Fewer is right": a target number makes it fill up a channel.
- A saved strategy is followed: "no links on Reddit before a set day" was kept.
