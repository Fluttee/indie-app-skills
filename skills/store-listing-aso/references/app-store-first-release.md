# First App Store submission: what blocks it

Collected 2026-12-01 from third-party release notes and general knowledge, not yet walked through on a real first submission. Date each item when it is seen in App Store Connect.

## Before the first upload

- Create the app record in the App Store Connect web UI (Apps > +). The bundle ID and SKU are permanent. An App Store Connect API key reportedly cannot create apps (`POST /v1/apps` returns 403). Not verified.
- Upload a build: see the flutter-ios-testflight-upload skill. The App Store version string (for example `1.2.0`) must equal the build's `CFBundleShortVersionString`, which a Flutter app takes from the part before `+` in `pubspec.yaml`. Otherwise the build cannot be attached.

## Binary rejections seen on first uploads (not verified here)

- **ITMS-90683, missing purpose string**: the binary uses a privacy-sensitive API with no `NS...UsageDescription` in `Info.plist`. A plugin can link the API even when the app never calls it (a photo picker pulls in `NSPhotoLibraryUsageDescription`). Add the string. Localize it with the flutter-gen-l10n skill when the app has several languages.
- **90771, background mode without its setup**: `UIBackgroundModes` lists a mode the app does not set up, for example `processing` without `BGTaskSchedulerPermittedIdentifiers`. Remove modes the app does not use.

## Version page and App Information

Each of these stops Submit for Review on a first version:

- Screenshots for each required device size (see [screenshots.md](screenshots.md)), name, subtitle, description, keywords, support URL.
- Promotional Text (170 characters) does not block Submit, so it is easy to leave empty. Fill it with the rest, or ask the owner. It can be saved while the version is Waiting for Review, with no new submission (seen 2026-12-06).
- The Description, What's New and Keywords are locked while the version is Waiting for Review (seen 2026-12-11). Check them against the repo before Submit: a new version copies the last one's text, not the draft in the repo. To fix one after Submit, use "remove this version from review" on the version page (it turns Developer Rejected), save, then submit again. That also drops any in-app purchase from the submission: add it back and check the draft lists every item before Submit for Review (see revenuecat-iap-launch, `references/app-store-connect.md`).
- Screenshots are locked the same way. To replace them after Submit (done 2026-12-20, version plus an In-App Event in one submission): App Review > the submission > Cancel Submission > Confirm. Every item leaves review and the version turns Developer Rejected. Replace the screenshots (Remove All per device, then the files in one upload: they kept the file order), Add for Review on the version, then on the event page Add for Review > the draft submission, check the draft lists both, Submit for Review. The queue starts again from the new submit time.
- A localization with no screenshots of its own uses the primary language's set ("Using Existing Assets"). Remove All in that localization to make it follow a primary set that was made again.
- Editing these fields through browser automation (checked 2026-12-18): setting the textarea value from script or a form-fill tool does not reach App Store Connect's own state, the text looks unchanged and Save stays off. Click the field, select all, then type the text. Before Save, compare the "characters remaining" counter with the length of the text file.
- Privacy Policy URL (App Information).
- Copyright (version page), for example `2026 <Company or developer name>`.
- Content Rights: whether the app shows third-party content. Ask the owner, do not guess.
- Age Rating questionnaire. Ratings are 4+, 9+, 13+, 16+ and 18+ since 2025, and an app with ads must answer Yes to advertising (see admob-ads-launch). The questionnaire's rating can be overridden to a higher one: match the app's other stores and site (for example 18+ when the Play target audience is 18 and over) and ask the owner.
- Availability: China mainland asks new apps for a security assessment and an AI content (AIGC) declaration, shown as banners on the version page (seen 2026-12-05). On a new game with in-app purchases (2026-12-13) they blocked Add for Review outright ("Unable to Add for Review: You must provide proof of a completed Security Assessment..."). Turning China mainland off in Pricing and Availability > App Availability > Manage Availability cleared the block; the banners stay. A game with paid content also needs a Chinese game approval number to sell there, so China off is the usual choice. Other countries license games too (Vietnam): see [game-country-licensing.md](game-country-licensing.md) and settle the list with the owner before the first submission.
- App Privacy > Privacy Policy URL is per localization: with a second language added, Add for Review failed with "You must enter a Privacy Policy URL in App Privacy" until the URL was set for that language too (switch the language menu next to Privacy Policy, then Edit; seen 2026-12-13).
- App Privacy: the data types answers must be **published**, not only saved (see [data-safety.md](data-safety.md) for the Play side, and the SDKs' own privacy pages).
- Pricing and Availability: set a price, Free included. Nothing is submittable until a price is set.
- App Review Information: contact name, email, phone, and a demo account with steps when features sit behind sign-in. For **every** first submission, sign-in or not: a demo video in Notes (or as the Attachment) and the 2.1 answers. Ask the owner to record it while the build is processing, not after the review: see "Demo video before the first submission" below.
- Export compliance for the build: see ios-export-compliance.
- In-app purchases go in the same submission as the version: see revenuecat-iap-launch.

The Add for Review step and the Draft Submission panel list everything still missing. Use that list as the final checklist instead of guessing.

Blockers on an update of an app last submitted long ago (seen 2026-12-29, an app last submitted 2025-10):

- Age Ratings: "Unable to Add for Review: You must respond to the required age ratings questions". The 2025 questionnaire (in-app controls, user-generated content, messaging and chat, shared location, advertising, then dating, health or wellness, weapons, loot boxes) had never been answered, though the banner only named the newer Location Sharing and Dating questions with a later deadline. Edit is under App Information > Age Ratings, 7 steps; older answers stay filled. Take each Yes/No from the app's config (reviews with photos are user-generated content, an in-app chat is messaging), not from guesses, and ask the owner for anything unclear. Yes to user-generated content and messaging still calculated 4+.
- After that, Add for Review showed an "Agreement Update" dialog (a changed Apple Developer Program License Agreement that only the Account Holder can accept) with only an OK button. It did **not** block: behind it the version had turned Ready for Review, and the Draft Submissions panel (bottom right) still needed Submit for Review, which went through. Read the version status after any dialog instead of assuming it failed, and tell the owner the agreement still needs the Account Holder.

Filling the page through browser automation (seen 2026-12-05):

- Before Add for Review, read back every text field by its `name` (`description`, `promotionalText`, `keywords`, `notes`, `demoAccountName`, ...). A review note had landed in `description`, the public description, and nothing on the page flagged it. Set a field through the textarea's native value setter plus `input` and `change` events, Save, reload and read it again.
- The screenshot tabs (iPhone, iPad, iPhone Duo) did not switch on a coordinate click: the upload went to the visible iPhone tab and failed with "File dimensions are invalid". A JS `click()` on the tab's `[role=tab]` element switched it. Read the "n of 10 App Screenshots" count on each tab after uploading.
- The iPhone Duo screenshot tab is optional (see the iphone-duo-support skill).
- A deep link to a page can load blank. Open the Apps list and click the app's version link; the same deep link worked after that (seen 2026-12-27).
- The localization menu: a click by accessibility ref after a scroll added the wrong language. Click the menu item from a script by its text, and check the language shown before typing. A wrong one that is not saved goes away with a reload.
- A new localization on an existing version starts with the text of the primary language copied in, but that text may not be stored: once only the header video was saved and the text fields were empty after a reload (seen 2026-12-30). Fill the fields again, Save, reload and read them back before Add for Review.
- The review contact (first name, last name, phone, email) can be missing on early saves, then a later Save of Notes fails with "You have one or more errors on this page". Get the contact from the owner before writing Notes, and read the page's error box after each Save (seen 2026-12-27).
- Age rating asks about references too: scan content names for alcohol, drugs and weapons. Infrequent for both gave 13+ (seen 2026-12-27).
- App Privacy: each data type goes through purposes, linked to the user, info pages and tracking, behind its own "Set Up". Answers stay a draft until Publish. The privacy URL dialog takes every language before one Save.
- A demo account on a plan with a device limit must have no device left from the screenshot sessions, or the reviewer's device can be over the limit.

## Demo video before the first submission (every app)

The owner's rule (2026-12-11, widened 2026-12-13): every app's first submission gets a demo video recorded and attached (or linked in Notes) **before** Submit for Review, with the 2.1 answers below in Notes. Ask the owner for the recording at the start of the submission work, because only they can record it on a real device. Do not submit first and wait to see whether Apple asks.

- 2026-12-13: an offline game with **no sign-in** (ads, 3 in-app purchases, an older Notes field with only purchase steps) got the same 2.1 "Information Needed" as the sign-in app below. So the scope is every new app, not only apps with accounts.
- A reviewer who signs in and meets a step they do not expect (an email code, a PIN, a passcode, a permission) stops there. They do not try further: they reject under 2.1 and ask for a recording. That costs a full review round (seen 2026-12-06, below).
- Also re-check this when a version was pulled from review and submitted again: the questions come on the version, whatever its history.

How:

1. Record on a real device with the build being submitted, from app launch: sign-up, sign-in, any code or PIN step, the main features, paid features (In-App Purchase in the sandbox), sign-out, account deletion. The script and recording tips are in the next section.
2. Compress it (the `ffmpeg` line below), upload it where a link opens without sign-in (an unlisted video, or a file shared as "anyone with the link"), and open the link in a private window to check.
3. On the first line of Notes: the unlock step if any (for example "PIN: 123456"). Then the video link with one line saying what it shows, then the answers to the 2.1 questions below.
4. Read Notes back after saving (see "Filling the page through browser automation").

Forgot it and the version is already Waiting for Review? Notes and Attachment can still be changed without leaving the queue (seen 2026-12-17 on a Mac app: both saved, status stayed Waiting for Review). Choosing the file saves it at once and puts the old Notes text back: attach first, then write Notes, Save, reload and read back.

A Mac app can be recorded by the agent on the Mac itself: see flutter-mac-app-store-release.

An iPhone or iPad: let the owner record it by hand, about 3 minutes in one take (2026-12-27). Driving the device by script instead took hours and gave only cut-up clips: `devicectl` could not record the screen of an older iPad (iPad7,3), and a UI test runner's own recording depends on the app under test. Before the owner starts: Do Not Disturb on, and nothing private on the clipboard, since a clipboard banner from a nearby device showed a password in the recording. To cover such a moment, mask it with ffmpeg (`drawbox=x=0:y=0:w=iw:h=<px>:color=black:t=fill:enable='between(t,<from>,<to>)'`), check the frames around both ends, upload only the masked file, and say in Notes why the bar is covered. The password still has to be changed.

Not checked yet: whether a review with the link up front passes without a 2.1 question. Write it down here after the next first submission.

## Guideline 2.1 "Information Needed" on a first submission

Seen 2026-12-06 on a new app (sign-in, a PIN lock, subscriptions), and again 2026-12-13 word for word on a new offline game with no sign-in (ads, one-time and consumable purchases): not a bug report. Apple asked, in a reply and in the Notes field:

1. A screen recording on a physical device with the latest OS, starting at app launch: registration, login, account deletion, paid features (and reporting and blocking when there is user content)
2. The app's purpose and audience
3. How to reach the main features, with credentials
4. The external services it uses (auth, data, payments, ads, AI)
5. Regional differences, or that there are none
6. Papers for regulated or third-party content, if any
7. What In-App Purchase sells

To avoid the round trip, put 2 to 7 in Notes before the first submission, with the recording's link (section above). Put any extra unlock step (a PIN, a code) on the first line of Notes: the server log showed the reviewer signed in and left after 17 s, before the PIN screen.

The recording: the device's own Screen Recording (Control Center); a Mac cannot start it, and QuickTime's device source did not show up through AppleScript. A TestFlight build buys in the sandbox at no cost. Do sign-out and sign-in after the sync part if a build has a known bug there, cancel a sandbox subscription before recording again on the same Apple ID, and compress the file before attaching (`ffmpeg ... -vf "scale=720:-2,fps=30" -c:v libx264 -crf 26`: 376 MB HEVC became 9 MB). Not verified yet: whether a recording on an older OS or in another language is accepted. On 2026-12-13 one was sent from an iPad Pro 10.5-inch on iPadOS 17 (its last OS, not the latest iPadOS) with the app in Vietnamese, both said in the reply: Apple approved the app the next day with no further question. So an older OS and a non-English UI were accepted that time (one case). Before recording, tell the owner not to tap their own real ads (rewarded or banner): AdMob can flag it as invalid traffic. Showing the ad offer is enough.

Answering and resubmitting (seen 2026-12-13):

- Notes: setting the textarea with the native value setter plus `input` showed the new text, but React put the old text back as soon as a file was chosen in Attachment. `document.execCommand('insertText', false, text)` after `focus()` and `select()` stuck: Save, reload, read back. The reply dialog's textarea takes the same call (4000 characters max). Attach the video in both places: App Review Information > Attachment and the reply's Attach File.
- After the reply, **Resubmit to App Review** on the submission page stays disabled. Open the version page and click **Update Review** at the top: it adds the edited version back to the submission (status Ready for Review) and returns to the submission page with Resubmit enabled. Then every item shows Waiting for Review.

## After submitting

- Removing a version from review is reported to put it at the back of the queue. Get the submission complete first. Not verified.
- Reply to App Review in App Store Connect after the fixed build or metadata is submitted, so "fixed in this version" is true when they read it.

## Adding languages or a new build to a version in review

Done 2026-12-13 on a version that was Waiting for Review (version, 3 IAPs, all in one submission):

- "remove this version from review" (link in the banner of the version page) puts the version and its IAPs in Developer Rejected. Metadata, localizations and the build can then be changed.
- Add a language from the localization menu at the right of "Product Page Information" ("Add <Language>"). It also creates the App Information localization, where name and subtitle are set per language.
- A new localization without its own screenshots did not block "Add for Review": the store uses the primary language's screenshots.
- Change the build: in the Build section, Delete (shown on hover) the old build, then "Add Build" and pick the new one, Save.
- Re-adding: "Add for Review" on the version creates a draft submission. Each IAP page has its own "Add for Review" menu, choose the existing draft. Then "Submit for Review" in the draft panel. The version page has no IAP section in this flow.
- IAP localizations: "Display Name and Description" section, the + button opens a dialog with a Localization select, Display Name (max 35) and Description (max 55). Saving the dialog saves it; the page Save stays off.
- The fields are React inputs: set them with the native value setter and dispatch `input`, `change` and `blur` (same as Play).
