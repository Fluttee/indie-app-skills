# Filling Play Console in the browser

Checked 2026-12-03 while filling a new app on an organization Play account (store listing in two languages, Data safety, app-level trader status, production countries), driving Chrome with page scripts and clicks. Filling and saving needs the user's request (see Approval points in SKILL.md); sending for review stays with the user.

## General

- Read state with `document.body.innerText` and click by visible label text from a page script. Coordinate clicks break when a dialog or side panel shifts the layout, and element refs from an accessibility finder can point at the wrong checkbox: check the result after each click (zoom or read the page text again).
- Page helpers defined in a script are lost on every full navigation; define them again.
- Text fields are Angular inputs: set the value with the native setter (`Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value').set`) and dispatch `input`, `change` and `blur`, then read the character counter to confirm Play took it.
- "Save" on these pages puts changes in Publishing overview. Nothing reaches users until someone sends the changes for review there.

## Store listing and translations

- Add a language: the language menu at the top of the listing, "Manage languages", tick the language, Apply. The menu then lists the languages to switch between.
- In a translation, graphics that are inherited from the default language show greyed out. That is only the console marking them as inherited: the store shows the default images in full color. A user asked why the icon looked grey; this is the answer.
- Upload a localized graphic in the translation's own slot and it replaces the inherited set for that language only. One upload replaced the 3 inherited phone screenshots, so upload every screenshot of the set, in order.
- Asset library (side panel opened by a slot's "Open asset library"): a file uploaded through the panel's file input while a slot is active lands in that slot directly, in upload order. Upload one file at a time and wait for "Processing" to finish to keep the order. Files uploaded in one batch did not all show up in the library.
- A batch upload into an empty active slot (6 files, 2026-12-20) did land every file, but in the order each finished, not file order. To set the order without uploading again: remove them all from the slot (X), click the library entries in the wanted order (each gets a tick), then the panel's attach button at the bottom adds them to the slot in that click order.
- To replace a whole screenshot set and send it: remove the old ones, add the new ones, Save as draft, then Next, answer the AI asset declaration ("Don't label assets" for real app captures with captions), Save. Publishing overview then lists "Change Phone screenshots" per language to send for review.
- Text fields of the default listing (title, short and full description, 2026-12-21): for each field, focus it, `select()`, then `document.execCommand('insertText', false, text)` and blur. Play counted the change ("Save as draft" turned on) and kept all three after a reload. "Save as draft" alone puts nothing in Publishing overview: Next, Save, then "Go to overview" lists one row per field ("Change app name", "Change short description", "Change full description") and "Submit N changes for review".
- Before a small text change (a year in the title), read the live fields and compare them line by line with the copy in the repo. The repo copy can be out of date, and pasting it would undo wording changed in the console. Check the short description too, it often holds the same year (2026-12-26).
- A text-only listing change sent on its own was reviewed and live within about an hour (2026-12-26), and a release could still be sent the same day. To have one review only, wait for the bundle and submit both together: ask the owner which they want.
- Removing every screenshot of a translation makes it inherit the default language's set (shown greyed). Use it when the translation's own set is out of date and only the default set was made again.
- The library is shared by every language and slot. Give localized copies a locale suffix (`feature-graphic-vi.png`) so two files with the same name cannot be mixed up. Copy them under the new name in a temp folder, not in the repo.
- To change a graphic that is set: remove it from the slot (the X only unassigns it, the file stays in the library), then upload the new one while the slot is active.
- Tablet and Chromebook screenshots were not required to save the listing.

## Updating many languages at once

Done 2026-12-27: an update of a live app, 16 languages on Play and 15 on the App Store.

- Build one JSON file per language code from the listing files in the repo. Before filling, compare each live field with the repo's previous version line by line, and change only the lines that differ, so wording edited in the console is kept.
- To get that JSON into the page without typing it into scripts: add a temporary `<input type="file">` to the page, upload the file to it with the browser tool, read it with `FileReader` into a `window` variable. Remove the input after.
- Loop over the languages: fill with `focus()`, `select()`, `execCommand('insertText')`, `blur()`, save, then read every field back and compare it with the JSON. One language on App Store Connect had not taken the text (its tab was in the background) and only the read-back showed it.
- App Store Connect takes the same `execCommand` route for promotional text, description, What's New and review notes. The English subtitle is on App Information, not on the version page.
- App Store screenshots: one set per localization and device tab. Remove All, confirm, then upload the whole set in one call: 6 files kept their order. An information dialog ("App Previews, Screenshots, and Localizations") covers the page after the upload: press OK before the next step.
- App Store Connect turns Save on a moment after the blur: wait until it is enabled, click, and wait for the button to read "Saved" before switching language (2026-12-31).
- Count the rows in Publishing overview against what was changed (1 release + 16 descriptions + 2 screenshot sets = 19) before sending.

## In-app product translations

Checked 2026-12-13 on one-time products. Open the product's edit page, "Manage translations", tick the languages, Apply. A language dropdown (`dropdown-button`, text "<Language> – <code>") then switches the Name and Description fields.

- Set Name and Description for one language, switch, and check both after switching back. In a fast scripted loop only the first language kept its description; the rest came back empty and Save failed with "Your changes couldn't be saved". What worked: focus the field, native value setter, `InputEvent('input', {inputType: 'insertText'})`, `change`, blur, and wait about 1.5 s after each switch.
- Save once for all languages. Products need no review: Save makes them live.

## New production release with a large AAB

Checked 2026-12-13. A browser automation file upload capped at 10 MB cannot send an AAB (about 70 MB). The user drops the AAB into the release page. An upload made in another tab sits in the bundle library: on the release page use "Add from library" and pick the version code. Release notes can be typed first, but "Save as draft" stays off until there is a release name, which Play fills in from the bundle: keep that tab open for the user's upload (seen 2026-12-16).

- **Without the user's hands, on a Mac** (used 2026-12-31, only when the owner allows controlling the Mac): click the page's Upload button so the macOS file picker opens, then with AppleScript System Events press Cmd+Shift+G, set the `value` of the text field in the inner sheet to the file's absolute path, and press Return to go there, then Return to open. Set the value, do not type it: a Vietnamese input method garbles typed paths.
- Release notes take the tag format, one block per language: `<en-US>` text `</en-US>`. The counter "Release notes provided for N of N languages" confirms all were read.
- Next, then Save puts the release in Publishing overview with the listing changes. "Send changes for review" there sends all of them at once.
- After sending, Publishing overview shows "Changes in review" with "Running quick checks for commonly found issues" (up to 14 minutes, seen 2026-12-24). The changes reach the reviewers only when those checks pass, so look at the page again before calling it submitted.

### Test the exact AAB on a phone before production

Checked 2026-12-23 (bundletool 1.18.3, Pixel 7a).

- Without a new build: `bundletool build-apks --connected-device` with the upload key, unzip the `.apks`, then `adb install-multiple splits/*.apk`. No standalone bundletool is needed: the jar in the Gradle cache runs with its dependencies on the classpath (guava, protobuf, dagger, kotlin-stdlib, ddmlib and others), main class `com.android.tools.build.bundletool.BundleToolMain`.
- Play signs its installs with another key, so the Play version must be uninstalled first (local data and sign-in are lost, ask the owner), and the test install must be removed later to get Play updates again.
- Check that the account on the phone is not restricted before planning the test, or the main flow cannot be tried.
- A translated listing with no phone screenshots shows the default language's images greyed out. The first upload replaces all of them.

## Data safety

- After each data type dialog's Save, also press the page's "Save draft". Leaving the step without it lost the dialog answers.
- Purpose checkboxes come in two groups of the same labels (collected, then shared). Match a checkbox to its label from the DOM, not by position.
- The steps cannot be clicked in the stepper: press Next to get to Preview. Preview lists what users will see: check it against the answer table before "Save".
- CSV route (used 2026-12-13 on a new app): "Export to CSV" on the empty form gives every question as a row (`Question ID`, `Response ID`, `Response value`, `Answer requirement`, label; about 780 rows). Fill `Response value` with `true` for each chosen choice, `true`/`false` for yes/no questions, a URL for URL fields, and leave the rest empty; per data type the rows are `PSL_DATA_USAGE_RESPONSES:<TYPE>:<sub>` (collected/shared, ephemeral, user control, collection purpose, sharing purpose). "Import from CSV" checks the file before importing and names each bad row. Two rejections met: `PSL_DATA_DELETION_URL` must be filled when the deletion answer is Yes, and `PSL_HAS_OUTSIDE_APP_ACCOUNTS` must stay empty. Keep the filled CSV in the repo so the next app or update imports it again.
- The export downloads a file: ask the user first. Chrome may leave it as `.crdownload` while the page waits; the content was already complete.
- Data safety "Save" stays disabled until Target audience is done; "Save draft" keeps the imported answers meanwhile.
- What AdMob adds to the answers: see data-safety.md.

## Order of App content items

On a new app (2026-12-13): Target audience and content opens only after Sign in details is saved, and Data safety cannot be saved before Target audience. Sign in details needs the reviewer account's password, which the user types. Do Privacy policy, Ads, Advertising ID, Content rating, Government, Financial, Health, trader status, listing, store settings and countries first, then hand over.

## Creating the app

The package name is fixed when the app is created (Create app has a "Package name" field with "Check availability"), not at the first upload. Changing the package means a new app and filling everything again.

## App-level trader status

When the developer account is declared as a trader, each app gets an App content item "App-level trader status and Terms of Service". "Yes, my trader status applies to this app" is preselected. The optional Terms of Service URL is shown publicly on Google Play and must be a public, non-PDF page that applies to this app. Save.

## Seen on a second new app (2026-12-27)

- "Store listing contact details" has only a "Save and publish" button: it is public at once, with no draft. Ask the owner before pressing it.
- Content rating asks to agree to IARC's terms first. Leave that to the owner, or ask.
- "Save and publish" on the contact details opens a second dialog to confirm: nothing is public until that one is pressed (2026-12-27).
- Naming alcohol in content (color names, 2026-12-27) kept ESRB at Everyone but gave Brazil 14+, South Korea 15+, Taiwan PG15 and Saudi Arabia 12. Drop such names first if those markets matter.
- "Send app for review" on the Dashboard stays locked until a production release exists, even with every declaration done (2026-12-27).
- The questionnaires count references, not only pictures. Scan the app's content for them (item names, words lists): a game whose color names included whisky, gin and gun names had to answer yes to mild references.
- Data safety, deletion question: Yes needs a URL whose page names the app, the steps, and what is deleted or kept. "Remove answers" leaves the question blank.
- Sign in details offers "No" for an app that opens without sign-in: no reviewer account is needed.
- The data type groups are accordions: open each one before looking for its checkboxes. The asset library's file input is made again when the active slot changes: find it again before each upload.
- Listing step 2 asks for an AI asset declaration, on a first listing too.

## Production countries

Production, Countries / regions, "Add countries / regions": the checkbox in the table header ticks every country (175 on 2026-12-03), then Save. Countries can be set before any AAB is uploaded. To leave some out, untick their rows with real mouse clicks: a script `click()` did not untick them (2026-12-27).
