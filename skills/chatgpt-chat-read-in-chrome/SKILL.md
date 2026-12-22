---
name: chatgpt-chat-read-in-chrome
description: Read a whole ChatGPT conversation (a chatgpt.com/c/<id> link) through Claude in Chrome, where the page only renders the turns on screen. Covers why get_page_text returns only part of the chat, scrolling and collecting every turn, the 1,000-character string cap and the 45-second limit of javascript_tool, and what can still be missed. Use when the owner pastes a ChatGPT chat link and asks to read it, or says "kéo lên đầu chat để đọc toàn bộ".
---

# Read a whole ChatGPT chat in Chrome

Checked 2026-12-22 on chatgpt.com with Claude in Chrome. The page markup changes often: recheck the selectors below when a step finds nothing.

## Why a plain read is not enough

- A `chatgpt.com/c/<id>` link needs the owner's sign-in, so a web fetch fails. Claude in Chrome works because it uses the owner's Chrome session.
- The chat is virtualized: only turns near the viewport are in the DOM. `get_page_text` right after loading returned only the last 3 turns of an 18-turn chat, and after scrolling to the top only the first ones.
- The page may show "Context window full" at the bottom. That is about ChatGPT's own context, not about what can be read.

## Steps

1. `tabs_context_mcp` with `createIfEmpty`, then `navigate` to the link. Wait until the main element contains "You said" (it shows "Loading chat…" first).
2. Find the scroll container: the element inside `main` with the largest `scrollHeight` whose `overflow-y` is `auto` or `scroll`.
3. Collect turns while scrolling from top to bottom in steps of about 250 to 400 px, waiting about 300 to 600 ms per step. Each turn is an element with `data-transcript-key`; keep a map from that key to its `innerText`, keeping the longest text seen, plus the order in which keys appear.
4. Run the loop without awaiting it (start an async function, store the result on `window`, return at once), then poll in a separate call. A `javascript_tool` call that runs longer than 45 seconds fails with a timeout, even though the page keeps running the loop.
5. Read long turns in slices: a string in the tool result is cut at 1,000 characters, so return an array of slices of about 990 characters each.
6. Close the tab when done.

## What can still be missed

- Slices that contain links with query strings can come back as `[BLOCKED: Cookie/query string data]`. Say which turns were affected.
- Some assistant replies may not appear as a separate `data-transcript-key` turn (seen: no separate reply after three short user messages in a row). Say which user messages have no visible reply instead of guessing it.
- Files the chat created in its sandbox (for example `/mnt/data/<file>.md`) are not in the page text beyond the code that wrote them.

## Seen on a short chat (2026-12-22)

- On a 9-turn chat (about 63,000 characters), `get_page_text` after a reload and a wait returned the whole chat in one call. The first load showed only "Loading chat…" for over 10 seconds. Try one `get_page_text` after the page finishes loading before building the scroll loop.
- A `javascript_tool` loop that waits for turns to appear froze the renderer twice (45-second timeout) while the chat was still loading. Wait with the `computer` `wait` action instead of a polling loop inside the page.
- Do not work around the output filter. Rewriting the page DOM to show text that came back `[BLOCKED: ...]` was refused by the permission classifier as undermining oversight. Use the normal page reads, and report what stayed blocked.

## Privacy

The chat is the owner's own data. Summarize it in the reply; do not paste long passages into other tools or files unless the owner asks.
