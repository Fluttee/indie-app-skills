---
name: supabase-auth-emails
description: Supabase Auth emails (Confirm signup, Magic Link, Reset Password) in an app that signs in by code. Covers which template a sign-up or a code request sends, why a sign-up for an existing email sends nothing, a button that mail apps keep, and changing the templates through the Management API with a backup. Use when a user "did not get the email", when editing the auth email templates, or when adding a code or a link to them.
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
- The app cannot tell the two cases apart either. On the "check your email" screen, a short hint such as "Have an account? Sign in instead." helps.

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

## Changing the templates

- The templates live only in the project settings, not in the repo. Dashboard: Authentication, Emails.
- Management API: `GET` then `PATCH https://api.supabase.com/v1/projects/<project-ref>/config/auth` with `mailer_templates_magic_link_content`, `mailer_templates_confirmation_content`, `mailer_templates_recovery_content` (subjects: `mailer_subjects_*`). Authorization: a personal access token (the Supabase CLI keeps one in the system keychain after `supabase login`).
- Save the `GET` result before the `PATCH`, and replace an exact line you checked appears once, so a template edited in the dashboard is not overwritten blindly.
- Keep a copy of the template text in the repo docs (README), since the dashboard has no history.
