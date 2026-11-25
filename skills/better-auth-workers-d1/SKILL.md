---
name: better-auth-workers-d1
description: Add email and password sign-in (password set or reset with an emailed 6-digit code) to a Cloudflare Worker on D1 with Better Auth, called only through auth.api from the app's own forms while the app keeps its own users and sessions. Covers D1 wiring and table renames, PBKDF2 instead of scrypt for the Workers CPU limit, hashed codes, not telling which emails can sign in, try limits, and SMTP mail after the response, and Google sign-in by ID token (signInSocial) next to your own OAuth code. Use when the user asks to "add password login to a Worker", "Better Auth on Cloudflare Workers / D1", "email OTP sign-in", "login without Google", "send sign-in codes by SMTP from a Worker", "stop account enumeration on a login form", or "move Google login to Better Auth".
---

# Better Auth on Workers + D1 (email, password, codes)

Checked 2026-11-24 with better-auth 1.7.27, zod 4.6.6 (its dependency), worker-mailer 1.3.1, Hono 4.13, wrangler 4.166.0, `@cloudflare/vitest-plugin` 1.9.0. Tests ran on Miniflare. Deployed to Workers Free on 2026-11-24/25: one code sent over Gmail SMTP and the leak check answered in production; the full set-password flow on production was done by a person, not measured. CPU numbers below came from Free.

## Shape

- Better Auth only proves the email (password right, or code right). The app then finds its own user row by a link column (`users.<auth_user_id>`, linked on first sign-in by verified email) and starts its own session. Better Auth's session is deleted right after: `(await auth.$context).internalAdapter.deleteSession(token)`.
- Call `auth.api.signInEmail`, `requestPasswordResetEmailOTP`, `resetPasswordEmailOTP` from your own POST routes. Do not mount `auth.handler`: then its CSRF middleware, cookies and rate limiter never run, so the app must bring its own CSRF check (e.g. `hono/csrf`) and try limits.
- Called without `request`/`headers`, the form-CSRF middleware is skipped, which is what you want when your router already checked Origin.
- Needs `compatibility_flags: ["nodejs_compat"]` (AsyncLocalStorage, node:crypto).
- Build the instance only in the routes that need it, memoized per isolate (key: env + origin + secret). A cold build cost about 10 to 20 ms CPU; a page render that only asks "is password sign-in on?" should check env, not build it.

## D1 wiring

- `database: env.DB` works directly (Kysely D1 dialect inside). Rename models and fields to your schema: `user: { modelName: 'auth_users', fields: { emailVerified: 'email_verified', createdAt: 'created_at', ... } }`, same for `session`, `account`, `verification`.
- Stored types: dates as ISO text, booleans as 0/1. Give the email column `UNIQUE COLLATE NOCASE` and `(provider_id, account_id)` a unique key.
- Link from the app's users table: `auth_user_id TEXT REFERENCES auth_users(id) ON DELETE SET NULL` plus a partial unique index. Add a trigger so removing an app user also deletes the auth user, matched by id **or email**: a user who asked for a code but never finished has an auth row with no link yet, and would keep a usable password otherwise.

## Passwords

- Default scrypt is too heavy for the Free 10 ms CPU budget. Pass `emailAndPassword.password: { hash, verify }` with PBKDF2-SHA256 via WebCrypto. Workers caps PBKDF2 at 100 000 iterations. Store `pbkdf2-sha256$<iter>$<salt>$<hash>` so the count can change later; refuse other formats and counts above the cap; compare with `crypto.subtle.timingSafeEqual`.
- Measured on Free: 18 to 47 ms CPU per sign-in, `outcome: ok` (a few events, not a load test).
- `disableSignUp: true`, `requireEmailVerification: true`: a password exists only after a code proved the email.
- Length 8 to 128, plus a known-leak check (below) instead of a longer minimum: reuse of a leaked password is the usual weakness, not length.

## Leaked passwords (Have I Been Pwned)

- The `haveIBeenPwned` plugin wraps `password.hash`, so in the code flow it runs **after the code is used up** (a refused password costs the user a new code), and it throws when the service fails (fail closed, nobody can set a password while it is down).
- Instead call the exported `isPasswordCompromised(password)` (`better-auth/plugins/haveibeenpwned`) in your route, after the try limit and **before** `resetPasswordEmailOTP`. Race it with a 3 s timeout and let the password through on error or timeout. The answer depends on the password only, so it does not tell which emails can sign in.
- It sends the first 5 characters of the SHA-1 with `Add-Padding`, one subrequest. Production on Free, 2026-11-25: 25 ms CPU for a verify request with the check.
- Tests: `vi.spyOn(globalThis, 'fetch')` and answer `https://api.pwnedpasswords.com/range/<5 hex>` with `SUFFIX:count` lines; betterFetch reads the global `fetch` at call time.
- `signInEmail` hashes even for unknown emails, so timing does not reveal them.

## Codes (emailOTP plugin, `forget-password` type)

- `storeOTP: { hash: fn }` is honoured and compared in constant time. Use an HMAC keyed by the auth secret, not plain SHA-256: 10^6 codes are trivial to brute-force from a leaked table.
- `allowedAttempts` is enforced through an atomic delete-and-return of the row, so parallel guesses gain nothing.
- `resetPasswordEmailOTP` creates the credential account if missing and sets `emailVerified = true`. It is not one transaction with your own writes; a failure in between leaves a set password, recoverable with a new code.
- Better Auth validates emails with zod 4 `z.email()` (lowercased). Use the same regex in your form check so nothing you accept throws there: `/^(?:[a-z0-9_'+-]+\.)*[a-z0-9_'+-]*[a-z0-9_+-]@(?:[a-z0-9][a-z0-9-]*\.)+[a-z]{2,}$/`.
- Create the auth user yourself before requesting a code (`internalAdapter.createUser(user, { method: 'email-otp' })`, the second argument is required) and only for emails your app lets in. A `databaseHooks.user.create.before` returning `false` is a second guard.

## Not telling who can sign in

- Request step: same page and status for every email. Do the user creation, code storage and mail **after the response** with `waitUntil` (import from `cloudflare:workers`), so response time is the same too.
- Without `advanced.backgroundTasks`, `runInBackgroundOrAwait` awaits your `sendVerificationOTP` but **catches its error and logs it raw** (`[Better Auth]: Failed to run background task: ...`), so a `.catch` around `requestPasswordResetEmailOTP` never sees mail errors. Catch inside `sendVerificationOTP` and log a cleaned message. Nothing depends on it throwing: the code is stored before the send.
- Verify step: Better Auth returns `TOO_MANY_ATTEMPTS` only when a code row exists, and `INVALID_OTP` for a missing one. Mapping them to different messages lets anyone find eligible emails with 4 wrong codes. Answer every code error the same.

## Try limits

- Check before any hash or mail. Keys: password per email + network (tight), per email (looser, so a stranger cannot lock the owner out), per network; code checks per network only (each code limits itself); codes sent per email and per network. Network = IPv4 address or the IPv6 /64.
- Count all keys or none (see cloudflare-workers-d1, try limits): if a blocked try still raises the looser per-email key, one network can push it to its cap and lock the owner out everywhere.
- Residual risk: a stranger can still use up the per-email code quota (a few requests) and delay the owner's codes for the window. Not solved here; a WAF rate-limit rule in front is the usual extra layer (**not tested**).

## Mail over SMTP

- `worker-mailer` (`WorkerMailer.send(options, mail)`): port 465 with `secure: true`, otherwise `startTls`; `authType: ['plain', 'login']`; set socket and response timeouts. Set `logLevel: LogLevel.NONE` and log errors yourself: its debug logs contain the message (the code), and its error level logs `Failed to send email: Invalid RCPT TO: <address> ...`.
- Gmail SMTP works from a Worker (checked 2026-11-25): `smtp.gmail.com:465`, user and `MAIL_FROM` the Gmail address, password an App Password (2-Step Verification on). `535-5.7.8 Username and Password not accepted` came from an App Password that did not match the user; a new one made while signed in to that account worked. An App Password opens the whole mailbox: use a separate account. About 3 s wall per send.
- Resend needs a verified domain (DKIM/SPF records, a subdomain recommended) before it sends to other people; Free is 100 mails a day (docs read 2026-11-24).
- Keep email addresses out of error logs (replace `x@y` before logging), and cut the message to a few hundred characters **before** running the replace regex, which backtracks.
- With no SMTP configured, print the code to the console only on localhost, and show "codes not set up" elsewhere.
- Setting the auth secret before SMTP shows a password form nobody can use yet (no one can set a password). Set both together.

## Google (or any OIDC provider) with your own OAuth code

Checked 2026-11-25 with better-auth 1.7.27, tests on Miniflare only (not yet deployed).

- Keep your own redirect, PKCE and code exchange (e.g. `arctic`), then hand the ID token to `auth.api.signInSocial({ body: { provider: 'google', idToken: { token } } })`. It returns `{ token, user }`; delete that session as above. Useful when the callback URL is shared with another OAuth flow.
- Provider options `verifyIdToken` and `getUserInfo` replace Better Auth's JWKS check and profile reading. Reasonable when the token came straight from the provider's token endpoint over TLS and `auth.handler` is not mounted (nobody else can submit a token). `getUserInfo` must not return `user.id` (typed `never`). `redirectURI` must match your own redirect.
- `account.accountLinking.requireLocalEmailVerified` defaults to true: a Google sign-in then cannot join an auth user whose email is not verified, e.g. one made by a code request. Set it false only when such users hold no password.
- After linking, the returned `user.emailVerified` can be stale (false) although the row was updated. Do not gate on it for a provider that only lets verified emails through.
- Tokens are stored by default: `account.updateAccountOnSignIn: false` plus `databaseHooks.account.create.before` returning `{ data: { ...account, accessToken: null, refreshToken: null, idToken: null } }` keeps none. The hook runs for both `createAccount` and `linkAccount`; returning `false` makes the sign-in fail with message `unable to link account`.
- Nothing stops a second provider account with the same email from joining the user (an email that changed owner). Refuse it in the same hook: return `false` when the user already has an account of that provider with another `account_id`.
- Refusals are thrown as `APIError` 401 with `code: 'OAUTH_LINK_ERROR'` and `body.message` one of `unable to link account`, `unable to create user` (also when `databaseHooks.user.create.before` returned `false`), `account not linked`, `signup disabled`.
- Double click on a first sign-in: one request loses the race (`UNIQUE constraint failed`, logged by Better Auth, then `unable to create user`). Retrying `signInSocial` once fixes it. Your own "link app user by email" step needs the same care: reread when a guarded `UPDATE ... WHERE link IS NULL` changes nothing, and treat a link that already equals this ID as found.
- Users linked by a provider subject column before the move: backfill auth users and `provider_id = '<provider>'` account rows with that subject in a migration, so an email change at the provider still signs in. Skip an auth user another app row already links (a unique link index would stop the migration).

## Tests

- In `@cloudflare/vitest-plugin`, `vi.mock` of a module did not replace it inside the Worker's module graph when the test called `worker.fetch` (checked 2026-11-24). Test the mail path through a dev branch instead (localhost logs the code; spy on `console.log` and parse it).
- `waitUntil` from `cloudflare:workers` runs in tests without an execution context; work it starts finishes after `fetch` returns, so poll: `vi.waitFor(() => expect(sent).toHaveLength(n))`.
- Give each test its own client IP header so per-network limits do not spill between tests (storage is shared within a file).
