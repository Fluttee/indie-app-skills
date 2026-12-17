# Backlinks, lists and launch posts

Order: own properties, curated lists, directories, launch communities. Space launches a few days apart. Use the brand name in link text.

## Own properties

```sh
gh repo edit owner/repo --homepage https://app.example.dev --add-topic menu-bar-app --add-topic macos-app
```

- README: a "Website: https://app.example.dev" line near the top, on every branch that shows a README.
- Profile README, X or Bluesky bio, blog.

## Awesome lists

Process:
1. Read `CONTRIBUTING.md` (root, `.github/` or `docs/`), the PR template, the README's own criteria, and 3 recently merged PRs (title style, placement, badges).
2. Check eligibility (license, English README, recent commit, category).
3. Fork, branch `add-<app>`, edit exactly what the guide says, validate (JSON parse, alphabetical order, no trailing spaces, URLs return 200).
4. One app per PR, fill the template completely, follow the user's attribution rule for commits and PR text.
5. Track until merged; fix review comments on the same branch.

Two lists seen, two different formats:

| | serhii-londar/open-source-mac-os-apps | jaywcjlove/awesome-mac |
|---|---|---|
| File | only `applications.json` (README is generated) | `README.md` plus `README-zh.md`, `README-ja.md`, `README-ko.md`, `README-pt.md` (5 files, checked 2026-12-17) |
| Placement | append to the end of `applications` | correct section, alphabetical (localized files may already be out of order: follow local order) |
| Entry | `title`, `short_description`, `categories`, `repo_url`, `icon_url`, `screenshots`, `official_site`, `languages` | `* [Name](site) - One sentence. [![][OSS]](repo) ![][FREE] ![][NAT]` (short icon names, checked 2026-12-17) |
| Speed | days to weeks | often 1 to 2 days |

Use URLs on the site domain for icon and screenshot when the default branch lacks them; they also link back to the site.

Which lists take what (rules read 2026-12-17, read them again before a PR):

| List | Closed source | Other limits |
|---|---|---|
| jaywcjlove/awesome-mac | Yes (no OSS icon; leave out the Freeware icon for a freemium app) | Rules and PR template are in `docs/`. AI-assisted PRs are allowed |
| iCHAIT/awesome-macOS | Not forbidden, a commercial app needs a free trial | No Electron. The 12 latest closed PRs were all refused |
| serhii-londar/open-source-mac-os-apps | No | |
| Lissy93/awesome-privacy | No | First stable release older than 4 months, text written by a human |
| 0PandaDEV/awesome-windows | Some exceptions for paid apps | 100 stars in the README, 50 in `CONTRIBUTING.md`. No AI-made PRs |
| luong-komorebi/Awesome-Linux-Software | | Archived |

## AlternativeTo

Open the pages of 2 or 3 known competitors, "Suggest alternative", add the app: name, website, license (Free, Open Source), platforms, tags (category words people search), a description that says what it does differently.

The form and its rules (filled and sent 2026-12-17):
- No links, emails or phone numbers in the description, no UTM tags on the website link. "Source URL" only shows for Open source or Source available.
- List every platform the app really ships on, browser extensions and Homebrew included: each has its own link or note field. Check the live stores, not old notes. The package manager fields are checked against the official catalogues, so a cask in your own tap goes in the platform note.
- Prices are whole dollars. Features come from tags and checkboxes.
- Video: a YouTube link only. An unlisted one is accepted by the form.
- "Application Icon is required" can stay on screen after the icon is uploaded. It did not block the submit.
- The page after the submit asks for alternatives. Do not skip it: the site says an app with none is almost invisible. Pick the apps that do the same job (about 25 worked), the discontinued ones too, and leave out the loosely related ones.
- The free queue holds several thousand apps with no promised date. Paid priority is usually 1 to 2 business days. Only the submitter sees the page until it is approved.

## Product Hunt

- Name; tagline (short, about 60 characters max, check the form); description (about 260 characters, check the form).
- Launch tags are required and must be picked from suggestions. Pick platform, model (Open Source) and the closest category; look at a similar product's tags if unsure.
- Shoutouts are optional: products actually used to build it (GitHub, Cloudflare, Xcode). Do not shout out competitors.
- First maker comment: why it was built, what is different, honest caveats, ask for feedback.
- Gallery: the 1200x630 share image and the demo video or GIF.

Tagline example: `See who and what is using your Mac's RAM`.

## Show HN

- Title: `Show HN: <Name>, <what it is in plain words>`.
- URL: the repo is usually better received than a marketing page for open-source tools.
- Text: the problem from personal experience, how it works technically, trade-offs and limitations, license, ask for feedback on a specific part. No marketing adjectives.
- Mark any technical claim not verified in code and ask the user to check it before posting.

## Reddit

- Read the subreddit sidebar and recent mod posts first; rules change often. Example as observed in October 2026 (re-check before use): r/macapps moved most self-promotion into a monthly megathread with a Problem, Comparison, Pricing format unless the app meets trust or transparency criteria, and limited how often a developer may promote.
- Use a verified-email account; new accounts posting links get auto-removed.
- Check the account's karma before drafting, and build it with helpful comments weeks before the launch. Seen 2026-12-16 with a low-karma account: r/macapps removed the post and asked for 200+ karma, r/opensource refused it for low karma, and Reddit's own filter removed it in r/ShowYourApp. After a removal, stop posting links, message the mods once, and do not delete and repost.
- Reddit blocked both the web fetch tool and the Chrome extension (2026-12-15), so ask the user to paste the sub's rules.
- Lead with the maker's own story (what broke, on which machine) instead of a feature list, and state limits that the story makes readers assume away.
- Title prefix like `[Dev]` where expected, disclose "I'm the developer", include site and source links, attach a screenshot or GIF.

Format that fits the megathread style:

```
[Dev] <Name>: <one-line value>

Problem: <who has the problem and why current tools miss it>
Comparison: <named alternatives, what this does better, what it does not do>
Pricing: <free/paid, license, platform requirements, caveats>

Site: <url>
Source: <url>
I'm the developer, happy to answer questions.
```

## Local-language apps

For example, for a Vietnamese app: Tinhte, Voz, Facebook groups for the audience (for example driving-test learners), Zalo communities, local app review blogs. Follow each group's rules, ask admins when promotion rules are unclear. Store listings (App Store, Google Play) linking to the site count once the app is released.

Vietnamese launch site: J2TEAM Launch (<https://launch.j2team.dev/>), a place to launch a product to Vietnamese makers for feedback and votes, like a local Product Hunt. Noted as a channel 2026-11-28. Not verified yet: who may post, the form fields and how a launch day is picked. Read the site before drafting, give it its own `utm_source`, and launch on a day the maker can answer comments.

Vietnamese product directory: Unikorn (<https://unikorn.vn/products/new>), for tech products made by Vietnamese makers (or a team with one). Form checked 2026-12-10:

- Step 1: "Sản phẩm của tôi" or "Đề cử sản phẩm" (cannot change after submit). Enter the site URL and click "Kiểm tra" to fill the name, slug and slogan from the page meta, then rewrite them. Logo square, max 5 MB, 256x256 recommended. Name max 40, slogan max 70 and must not repeat the name. One category from a two-level list (a macOS utility fits "Tiện ích / Tối ưu hệ thống"). Description 500 to 4000 characters, answering: what it is, the problem, 3 to 5 features, who it is for, how to start (platform, install steps), how it differs. Up to 6 images, the first is the cover; 16:9 frames from a promo video work well. Name, slogan, URL and slug changes later need admin review; logo, images, tags and description do not.
- The description is a rich text editor: typing `1. ` starts a numbered list, so type only the first number. Text like `name.app` turns into a link to that domain, so write "app <Name>" instead.
- Step 2: video is YouTube only. Color is a fixed swatch. Pricing: Miễn phí, Freemium, Trả phí, Mã nguồn mở, Doanh nghiệp. Technologies come from a fixed list (Swift and SwiftUI exist, AppKit did not). Tags max 5: typing shows matches and Enter picks the first match, not the typed text; click the match, or click "Tạo tag" for a new one. The GitHub field may hold a `https://github.com/` prefix, clear it before typing. "Liên kết khác" takes name plus URL pairs (download page, stores).
- Step 3: a Cloudflare Turnstile check and "Gửi sản phẩm", which accepts the terms. Leave that click to the maker.
- After launch the dashboard has an AI review score, feedback, roadmap and updates tabs.

App ranking site: StoicRank (<https://stoicrank.com/submit>), checked 2026-12-11. Low value for a local-language consumer app: its audience is makers, and the "Visit site" button goes through its own `/out/` redirect, so it is not a direct backlink. Submit once for presence, do not chase its score.

- Submit form edits are not saved as a draft (only the scan is). Fill and publish in one sitting, do not navigate away.
- Ownership: a DNS TXT record, a meta tag or email. After publishing, the owner cannot edit the listing. Wrong numbers or facts go through the public dispute form.
- DNS TXT is the quickest when the maker has DNS access: no site change or deploy, and "Check now" passed within seconds of saving the record (checked 2026-12-12 on Cloudflare). For an app on a subdomain, the record name inside the parent zone is `_stoicrank.<subdomain>`, not `_stoicrank`. The site does not say whether it checks the record again later, so keep it until the listing is removed.
- Scanning a URL alone makes an unclaimed public profile about an hour later, so scan only a site the maker wants listed.
- Score: Shipping 25%, Users 25%, AI visibility 25%, Reach 20%, Agent readiness 5%. Shipping reads store release notes and gives no credit for vague notes ("some useful features", "bug fixes"). Write concrete "What's new" text. Ratings may be missed (a listing with store ratings showed 0), so check and dispute.
- The agent readiness checks (pricing page, docs, markdown pages, changelog feed, API or MCP) are worth about 1 point in total. They are not worth new pages on an app intro site.

Cloudflare "Markdown for Agents" (serve HTML as markdown on `Accept: text/markdown`) needs a Pro or higher plan, per the Cloudflare docs read 2026-12-11. On a Free zone, generate `.md` copies at build time if they are needed.

## Packaging channels (desktop apps)

Homebrew cask after the app is signed and notarized (Apple Developer, 99 USD per year). Notarization also removes the "Open Anyway" friction that hurts conversion from every other channel.
