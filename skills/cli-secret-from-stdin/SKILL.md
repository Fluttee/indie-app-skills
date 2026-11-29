---
name: cli-secret-from-stdin
description: Let a Node CLI take a secret (API key, token) from an env var or piped stdin without hanging when stdin is an open pipe that never closes. Covers reading until the first newline, the end or a timeout, cleaning up the stream, testing with PassThrough, and a test-producer trap (`tail -f /dev/null |` keeps a pipeline alive). Use when a CLI "hangs in CI", "waits forever with no input", "reads the key from stdin", or when writing `echo $KEY | mycli`.
---

# CLI secret from stdin without hanging

Reading a key with "collect stdin until `end`" hangs forever when stdin is a pipe that stays open: some CI runners, a parent process that spawns the CLI with a pipe and never closes it, or a slow producer. Checking `process.stdin.isTTY` is not enough, because a never-closing pipe is not a TTY either.

Verified 2026-11-29, Node 22.23, TypeScript CLI with Vitest unit tests and a spawned-process test.

## Checklist

1. **Order of sources**: env var first, then stdin only when `!process.stdin.isTTY`. Never take the secret as a CLI argument (it lands in shell history and `ps`).
2. **Resolve on the first of**: a `"\n"` (the key is the text before it), `end`, `error`, or a timeout (5 s is enough for a human-free pipe). Trim the result; empty means "no key".
   ```ts
   export function readKeyFromStream(stream: Readable, waitMs = 5000): Promise<string | null> {
     return new Promise((resolve) => {
       const chunks: Buffer[] = [];
       const text = () => Buffer.concat(chunks).toString("utf8");
       const finish = () => {
         clearTimeout(timer);
         stream.off("data", onData); stream.off("end", finish); stream.off("error", finish);
         stream.pause();
         const value = text().split(/\r?\n/, 1)[0] ?? "";
         resolve(value === "" ? null : value);
       };
       const onData = (chunk: Buffer | string) => {
         chunks.push(typeof chunk === "string" ? Buffer.from(chunk) : chunk);
         if (text().includes("\n")) finish();
       };
       const timer = setTimeout(finish, waitMs);
       stream.on("data", onData); stream.once("end", finish); stream.once("error", finish);
     });
   }
   ```
   Return only the first line: `printf 'key\nmore' |` arrives as one chunk, and without the split the whole text becomes the key. The caller trims it. Keep raw `Buffer`s until the end: decoding each chunk alone can split a multi-byte UTF-8 character. Removing the listeners and calling `pause()` lets the process exit while the pipe stays open.
3. **Say the wait in the error**: "No key: set `<NAME>_KEY` or pipe it on stdin (read for up to 5s)".
4. **Unit-test with `PassThrough`**: write then `end()`; write a line and keep it open; write nothing and use a short `waitMs` (expect null); write a partial line then time out (kept); emit `error` (null).

## Trap when testing by hand

`tail -f /dev/null | node cli.js` never finishes even after the CLI exits: `tail -f` writes nothing, so it never gets `SIGPIPE`, and the shell waits for every stage. The hang is the test, not the CLI. Spawn the CLI from a small Node script with `stdio: ["pipe", ...]`, never close its stdin, and check the exit code and time instead.
