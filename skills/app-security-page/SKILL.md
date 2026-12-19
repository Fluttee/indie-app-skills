---
name: app-security-page
description: Build a /security page for an app whose users care about privacy (end-to-end encryption, a password manager, a clipboard or notes sync), plus a vulnerability report channel for a closed-source app (GitHub private vulnerability reporting on a public release repo, /.well-known/security.txt). Use when the user says "users care most about security", "make a security page", "trust page", "where do people report a vulnerability", "add security.txt", or "trang bảo mật".
---

# App security page

Checked 2026-12-19 on a static landing site (Cloudflare Workers assets, Astro build) for a closed-source app with end-to-end encryption.

## Where the content goes

- A landing band (a summary, near the top) and a docs page (the how-to) are not enough for people who care most about security: the header link jumps to an anchor and the details sit deep in the docs. Give it a top-level `/security` page, point the header's Security link and every footer to it, and add a "How it is protected" button under the landing's band.
- Keep the docs page as the short guide and link it to `/security#report`. Note in the README which three places share the claims (landing band, `/security`, docs) so they change together.
- Add the page to `sitemap.xml` and `llms.txt`.

## Page outline

1. Hero: one line on what is encrypted and who can read it.
2. How a copy travels: 3 steps (sealed on the device, kept sealed, opened on the user's devices).
3. What the server sees: one real-looking row of server data next to what the user sees. Readers trust a concrete row more than adjectives.
4. What keeps it sealed: the cipher, the key derivation with its numbers, what the ciphertext is bound to (associated data), keyed hashes, how a new device gets the key, retention.
5. What it does not protect: a weak PIN or password (offline guessing), an unlocked device, notification previews, other apps reading the clipboard, metadata the server keeps. Being plain about the limits is the part that builds trust.
6. Other data (analytics, ads, crash reports, per platform) with a link to the privacy policy, and the self-hosting option if there is one.
7. A short FAQ: "Can you read my data?", "What if your server is breached?", "Is a short PIN enough?", "What if I forget it?".
8. `#report`: how to report a vulnerability privately.

Every number and claim must be in the app today: take them from the project's spec, not from memory. Anything printed here gets checked by experts, so fix weak points first. For example, PBKDF2-HMAC-SHA256 below OWASP's 600,000 rounds (OWASP Password Storage Cheat Sheet, 2023) will draw questions. Not verified: whether such a page changes installs or ranking.

## Report channel for a closed-source app

- With the source private, a public release repo (where desktop builds are published) can take private reports. Check that private vulnerability reporting is on: `gh api repos/<owner>/<release-repo>/private-vulnerability-reporting` returns `{"enabled":true}`. Turning it on is a repo setting: ask the owner first.
- The report link is `https://github.com/<owner>/<release-repo>/security/advisories/new`. Say "privately, not in a public issue" next to it.
- `/.well-known/security.txt` (RFC 9116): `Contact` and `Expires` are required. Expires should be less than a year ahead, so write the renewal date in the README. Also add `Canonical`, `Policy` (the `#report` URL) and `Preferred-Languages`.

```text
Contact: https://github.com/<owner>/<release-repo>/security/advisories/new
Expires: <date under a year ahead>T00:00:00.000Z
Preferred-Languages: en
Canonical: https://<domain>/.well-known/security.txt
Policy: https://<domain>/security#report
```

- Astro copied `public/.well-known/` into `dist/` (Astro 7, checked with `wrangler dev`). Some generators skip dot folders (see `landing-page-seo`): check the built output.

## Checking it

- Serve the real build with the host's local server (`wrangler dev`) so the `_headers` CSP applies. Check `curl -s <local>/.well-known/security.txt` and that the console shows no errors.
- A page with `frame-ancestors 'none'` cannot be previewed in an iframe at phone width. Resize the browser window, or reuse layout classes that are already checked on narrow screens.
