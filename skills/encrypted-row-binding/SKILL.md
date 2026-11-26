---
name: encrypted-row-binding
description: Bind client-side encrypted database rows to their metadata with AES-GCM associated data (AAD), including a timestamp, across two languages (Dart and Swift) and a Postgres server. Covers the AAD layout, a version column, refusing unbound legacy rows from the server, timestamp normalization to whole milliseconds, code paths that must re-seal, shared test vectors and the rollout order. Use when the user asks to "bind the ciphertext to its row", "add associated data", "stop the server moving or re-dating rows", "add enc_version", or ports row encryption to a second language.
---

# Bind encrypted rows to their metadata (AES-GCM AAD)

Checked 2026-11-16 with Flutter 3.50 (`cryptography` 2.9, pure-Dart AES-GCM), Swift CryptoKit on an iOS 27.0 simulator, and the SQL on a local Postgres 17.4. Unit tested in both languages and SQL; **not yet run on devices or against Supabase Realtime**.

## Activation triggers

- End-to-end encrypted rows on a server that is not trusted: the server must not move a ciphertext onto another row, account or type, or change a row's time.
- A second implementation (an iOS extension in Swift, a native module) must open or write the same rows.

## 1. The AAD

- A JSON array: `[context, id, user id in lowercase, device id, type, ...]`. The context string names the format and version (`app/row_kind/v3`), so AADs of different versions never match.
- Lowercase uuids: Postgres returns them lowercase, a client may hold them uppercase.
- The second language must write the same bytes as the first's JSON encoder (escapes of control characters, `/` not escaped, non-ASCII kept). Write the escaper by hand if the platform serializer differs, and check it with vectors (section 5).
- Put numbers in as strings: two JSON encoders can format a number differently.

## 2. A version column

- `enc_version` on the row. Readers switch on it: unknown versions are skipped (written by a newer client), not treated as damaged.
- A version without AAD (legacy) is refused when it comes **from the server** (pull, realtime, push, an extension's own fetch), because nothing ties it to its row. It may still open from the device's own local store.
- Relabeling a bound row as legacy fails the tag check, so the binding cannot be stripped by the server.
- Server side: a `check (enc_version >= N)` added `NOT VALID`, so old rows wait for retention; a later run validates it once none are left. Drop the column default, so every insert names its version.

## 3. Binding a timestamp

- Bind whole **milliseconds since the epoch, floored**, not the string. Postgres `timestamptz` keeps microseconds and drops trailing zeros, so the same time reaches readers as `…:00+00:00`, `….12+00:00` or `….123456+00:00` (and `Z` from a client). Every form floors to the same integer.
- The writer truncates the time to milliseconds **before** sealing and stores that truncated time locally and on the server, so the local row, the wire value and the AAD come from one integer.
- Dart: `DateTime.parse` keeps microseconds; `microsecondsSinceEpoch ~/ 1000` floors (positive times). `toIso8601String()` of a UTC time with no microseconds writes exactly 3 fraction digits.
- Swift: `ISO8601DateFormatter` reads a time either with a fraction or without, depending on `.withFractionalSeconds`, not both. Cut the fraction out by hand, parse the rest, add the first 3 digits.
- Swift writer: never pass the milliseconds through a `Double` into a formatter (`.123` may print as `.122`). Format whole seconds with the formatter and append `.%03d` from the integer.
- A missing time on a timed version means the row does not open (fail closed).

## 3b. Binding a list (recipients, tags)

Checked 2026-11-26 (Dart and Swift unit tests with shared vectors; not yet on devices).

- Bind the list as a nested JSON array at the end of the AAD, **sorted and with each value kept once**, so the order or repeats the server returns do not matter. Give the format its own context version.
- Sort and de-duplicate by **UTF-16 code unit** when the first language does (Dart's `String.compareTo`, JS's default sort). In Swift, sort with `$0.utf16.lexicographicallyPrecedes($1.utf16)`. Swift's own `<` compares by Unicode scalar, so an emoji (surrogate `D83D`) and `U+FF21` come out in the other order.
- Do not de-duplicate with Swift's `Set` or `==`: they use canonical equivalence, so `"é"` (U+00E9) and `"e"` + U+0301 count as one string, where Dart keeps both. Compare with `a.utf16.elementsEqual(b.utf16)` after sorting.
- A row of the list version without its list, or with an empty one, does not open (fail closed). A reader that filters rows by the list (a device skipping rows not for it) still opens with the list as received, so a list cut or widened by the server fails the tag.
- A push payload that carries the row must carry the list as well (for example comma-joined, if the values never contain a comma).
- Vectors: include repeated values, an unsorted order, an emoji next to a high BMP character, and both forms of "é".

## 4. Paths that must re-seal

- Any code that changes a bound field after sealing breaks the row: "send again now" that rewrites the time, a server trigger or cron that touches the time, a migration that rewrites ids. Re-seal on the client (open with the old AAD, seal with the new), keep the content hash.
- Payloads that carry a row without the database (push messages) must carry every bound field, or the receiver cannot build the AAD.

## 5. Shared test vectors

- One script in the first language seals fixed rows with fixed ivs and writes a JSON fixture: inputs, the AAD as text, ciphertext, what opening gives. Both test suites read it: the second language must build the same AAD bytes, seal to the same ciphertext and open every row.
- Include the hard inputs: uppercase user id, JSON escapes and emoji in ids, empty text, a BOM, a legacy row, and each wire form of the timestamp with its expected milliseconds.
- Regenerate only on purpose; old rows in the fixture must stay byte-identical.

## 6. Rollout

- Older clients skip the new version. Ship readers and writers together only with a forced update (a minimum build in Remote Config on Android); platforms without an update gate skip new rows until updated.
- Deploy server parts the readers need (push payload fields) before any client writes the new version.
- The server-side check can go in any time no current client writes the refused version.

## Not verified yet

- The Supabase Realtime payload's timestamp form (Dart parses `T` or space, `+00` or `+00:00`, so it should open).
- Behavior on real devices.
