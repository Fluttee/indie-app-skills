---
name: supabase-auth-emails
description: Supabase Auth emails (Confirm signup, Magic Link, Reset Password) in an app that signs in by code. Covers which template a sign-up or a code request sends, why a sign-up for an existing email sends nothing, a button that mail apps keep, changing the templates (free tier needs a custom SMTP) through the CLI or the Management API, the code length, a password reset by code that signs in too early in a Dart app, and setting a password while signed in with the Reauthentication code instead of a sign-out (reauthentication_needed). Use when a user "did not get the email", when editing the auth email templates, or when adding a code or a link to them.
---

# Supabase Auth emails

Checked 2026-11-08 and 2026-11-09 on the hosted Supabase Auth (GoTrue), with "Confirm email" on and a custom SMTP. Items marked **(not verified)** were not tested live.

Placeholders: `<project-ref>`, `<domain>` (the app's own page host).

## Which email goes out

| Action | Email |
|---|---|
| `signUp` with a new email | Confirm signup |
| `signUp` with an email that has an account | None. The call still succeeds |
| `signInWithOtp` to an email with no account (sign-ups allowed) | Confirm signup, not Magic Link |
| `signInWithOtp` to an existing account | Magic Link |
| `resend(type: signup)` for a confirmed account | None. The call returns 200 |
| `resetPasswordForEmail` | Reset Password |

- A repeated sign-up sends nothing on purpose: the same answer for a taken and a free email stops anyone checking which emails have accounts. The auth log shows it as `user_repeated_signup`. Checked 2026-11-08.
- So "I did not get the email" while testing usually means the address already has an account. Test with a new address; a plus alias (`name+test1@gmail.com`) lands in the same inbox.
- With a custom SMTP (Resend), `signUp` with an `@example.com` address failed with `500 Error sending confirmation email`, while a public Mailinator inbox worked and got the code (checked 2026-11-28). Most likely the provider refuses the reserved domain **(cause not verified)**. Real users are not affected, but the app shows its generic sign-up error. For end-to-end tests use a disposable inbox: Mailinator's public API reads it without an account (`GET https://www.mailinator.com/api/v2/domains/public/inboxes/<name>`, then `.../messages/<id>`).
- The app cannot tell the two cases apart from the email. With "Confirm email" on, the `signUp` response for an existing confirmed account is a stand-in user with an empty `identities` list and no session, so the app can show "email already has an account" (Supabase docs, **(not verified)** live). Otherwise a short hint on the "check your email" screen, such as "Have an account? Sign in instead.", helps.

## Code and link in one email

- `{{ .Token }}` is the 6-digit code, `{{ .Email }}` the address, `{{ .ConfirmationURL }}` the server's own link.
- To open the app with the code, link to a page on `<domain>` with both in the fragment: `https://<domain>/e#c={{ .Token }}&amp;e={{ .Email }}`. The fragment never reaches the server, and the page (or the app through App Links or Universal Links) reads it.
- Keep `{{ .ConfirmationURL }}` in Confirm signup too: it confirms when opened on a device without the app.

## A button mail apps keep

Mail apps drop stylesheets and many CSS rules. A table cell with a background, and an inline-styled link in it, shows as a button in Gmail, Outlook and Apple Mail:

```html
<table role="presentation" cellspacing="0" cellpadding="0" border="0" style="margin:16px 0">
  <tr><td style="border-radius:8px;background:#2b2b2b">
    <a href="https://<domain>/e#c={{ .Token }}&amp;e={{ .Email }}"
       style="display:inline-block;padding:12px 24px;font-size:16px;font-weight:600;color:#ffffff;text-decoration:none;border-radius:8px">Open in App</a>
  </td></tr>
</table>
```

- One main button per email; other links stay plain text.
- Rendering in each mail app: **(not verified)** beyond the template saving and the email arriving.

## Code length

- `{{ .Token }}` has `otp_length` digits (`[auth.email] otp_length` in `config.toml`, `mailer_otp_length` in the API). A hosted project was found at 8 while the app expected 6 (checked 2026-11-11). Read it before writing the app's code check. Default for new projects: **(not verified)**.

## Changing the templates

- Free tier with the default email provider: the API refuses template changes with `400 Email template modification is not available for free tier projects using the default email provider. Please upgrade your plan or configure a custom SMTP provider.` (checked 2026-11-11). The default templates only have the link, no code, so a sign-in by code needs a custom SMTP first. Other auth settings (such as `otp_length`) still save. Once a custom SMTP was on, the same push of the templates went through (checked 2026-11-12).
- The templates live only in the project settings, not in the repo. Dashboard: Authentication, Emails.
- Supabase CLI (checked with v2.122.0, 2026-11-11): `supabase config push --project-ref <project-ref>` sends only what the `config.toml` declares and leaves the rest. The repo's `config.toml` often holds local values (`site_url`, MFA, pooler) that would overwrite the hosted project, so push from a temporary folder whose `supabase/config.toml` declares only the fields to change (`[auth.email]`, `[auth.email.template.<name>]` with `subject` and `content_path`). Run `supabase config diff --project-ref <project-ref>` first: undeclared fields show as `remote_only` and are not pushed. The diff does not compare template bodies; the push shows them as `[content] differs`.
- Management API: `GET` then `PATCH https://api.supabase.com/v1/projects/<project-ref>/config/auth` with `mailer_templates_magic_link_content`, `mailer_templates_confirmation_content`, `mailer_templates_recovery_content` (subjects: `mailer_subjects_*`). Authorization: a personal access token (the Supabase CLI keeps one in the system keychain after `supabase login`).
- Save the `GET` result before the `PATCH`, and replace an exact line you checked appears once, so a template edited in the dashboard is not overwritten blindly.
- Keep a copy of the template text in the repo docs (README), since the dashboard has no history.

## Password reset by code in a Dart app

Checked 2026-11-11 against `gotrue` 2.27.3 (`supabase_flutter` 2.18.3) source and unit tests.

- `verifyOTP(type: OtpType.recovery)` signs the user in. An app whose router redirects on sign-in leaves the reset screen before `updateUser(UserAttributes(password: ...))` runs, and a failed save is never shown.
- Fix: while the reset runs, the auth repository reports no user (`currentUser` null, auth events held), then emits the current user when it ends. If the save fails, sign out on the device (`signOut(scope: SignOutScope.local)`) and show the error: the code is used up, so the user asks for a new one. `same_password` means the user already knows that password, so count it as done.
- `onAuthStateChange` is an async `ReplaySubject`: events arrive a few microtasks later and every new listener gets the whole history. On each event, emit the client's current user instead of the user in the event, and drop repeats, so a late or replayed sign-in never brings back a signed-out user.
- A crash between the code and the new password leaves the recovery session saved: the user is signed in with the old password next launch. Inherent.

## Set or change the password while signed in (Reauthentication email)

Built 2026-12-08 against `gotrue` 2.27.3. The SDK calls were read in its source; the live email and nonce check are **not verified yet**.

- With "Secure password change" on, `updateUser(UserAttributes(password: ...))` from a session over about 24 hours old fails with code `reauthentication_needed` (GoTrue `UserUpdate`). A fresh session (under a day) needs nothing.
- Do not answer it with "sign out and sign in again". In an app where a sign-out clears local data or needs a second secret (an encryption PIN) to come back, users lose data that way.
- Instead: `auth.reauthenticate()` (needs a session) emails a code with the **Reauthentication** template, then `updateUser(UserAttributes(password: ..., nonce: code))`. A wrong, used or expired code fails with `reauthentication_not_valid`. The send shares the email rate limit: an early resend fails with "you can only request this after N seconds", and the code already sent still works, so count that as sent.
- In the dialog: retry the save with no code first, and only on `reauthentication_needed` send the code and show a code field with a 60 s resend wait. Keep the code field `readOnly` while saving, not disabled: a disabled field cannot take focus back after a wrong code.
- The default Reauthentication template already has `{{ .Token }}` ("Enter the code: {{ .Token }}") **(not verified on a hosted project)**. Check it in the dashboard (Authentication, Emails, Reauthentication) and set a subject that names the app.

