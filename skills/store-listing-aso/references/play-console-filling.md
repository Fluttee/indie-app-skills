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
- The library is shared by every language and slot. Give localized copies a locale suffix (`feature-graphic-vi.png`) so two files with the same name cannot be mixed up. Copy them under the new name in a temp folder, not in the repo.
- To change a graphic that is set: remove it from the slot (the X only unassigns it, the file stays in the library), then upload the new one while the slot is active.
- Tablet and Chromebook screenshots were not required to save the listing.

## Data safety

- After each data type dialog's Save, also press the page's "Save draft". Leaving the step without it lost the dialog answers.
- Purpose checkboxes come in two groups of the same labels (collected, then shared). Match a checkbox to its label from the DOM, not by position.
- The steps cannot be clicked in the stepper: press Next to get to Preview. Preview lists what users will see: check it against the answer table before "Save".
- The page has "Export to CSV" and "Import from CSV", useful for backing up or moving answers (not tried).
- What AdMob adds to the answers: see data-safety.md.

## App-level trader status

When the developer account is declared as a trader, each app gets an App content item "App-level trader status and Terms of Service". "Yes, my trader status applies to this app" is preselected. The optional Terms of Service URL is shown publicly on Google Play and must be a public, non-PDF page that applies to this app. Save.

## Production countries

Production, Countries / regions, "Add countries / regions": the checkbox in the table header ticks every country (175 on 2026-12-03), then Save. Countries can be set before any AAB is uploaded.
