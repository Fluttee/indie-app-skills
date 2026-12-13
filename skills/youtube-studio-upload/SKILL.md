---
name: youtube-studio-upload
description: Upload and schedule a long-form YouTube video or a Short in desktop YouTube Studio without losing the typed metadata, and set up Test & Compare (A/B titles and thumbnails) where it actually saves. Covers the upload dialog that sticks on "Saving...", scheduling instead of private when the owner does not want to publish yet, premieres on a new channel, chapter rules, posting time for a US audience from another time zone, and checking the saved state from a second tab without overwriting the owner's edits. Also covers reading a new channel's Shorts numbers and the Research tab. Use when uploading or scheduling a video, when reading Shorts or topic numbers in Studio, when Studio says it could not save the video, when setting up Test & Compare, when cutting a wrong sentence out of a published video, or when the user says "lên lịch video", "không lưu được video", "đặt A/B test", "đăng giờ nào", "có nên công chiếu".
---

# Upload and schedule in YouTube Studio

Checked 2026-11-29 on one long-form video (7.5 min, new channel with 0 subscribers, desktop Studio in Vietnamese, Chrome on macOS), and again 2026-12-03 on a second one (6 min, published at once, filled by an agent through a browser extension). Rules quoted from YouTube Help were read on 2026-11-24. Items marked "inferred" come from one case.

## The upload dialog only saves on Save or Schedule
- Observed: the dialog showed "Saving..." the whole time. A second tab reading the draft from the server still saw the file name as the title and no description. After the owner closed the tab, nothing typed had been kept.
- So fill every step, then end with **Save** (Private, Unlisted or Public) or **Schedule**. Do not close the dialog or reload the tab before that.
- Keep the metadata in a text file in the project, so a lost dialog costs only time.
- Observed 2026-12-06 (a Short, filled by an agent): pressing Escape closed the dialog at once, with no warning. This time the draft kept the title, description and audience answers; reopening it with "Edit draft" in the content list continued the flow. One case against the 2026-11-29 loss above, so do not count on it: never press Escape inside the dialog.

## Test & Compare: set it on the details page
- Observed: with a title and thumbnail test set inside the upload dialog, Schedule failed with "we couldn't save your video" (a browser alert). After removing the test, scheduling worked.
- Observed: setting the same test (3 titles, 3 thumbnails, as pairs) on the video details page of the **scheduled** video saved normally.
- Inferred: the test inside the upload dialog caused the save failure. Not tested again to prove it.
- Help (2026-11-24): up to 3 titles and/or thumbnails, desktop only, needs advanced features. Not for Shorts, made-for-kids, mature-audience or private videos. The winner is judged by watch time share. Without a clear winner the first variant stays, so put the preferred one first.
- A scheduled video counted as allowed in this case, although it stays private until the publish time.
- Observed 2026-12-03: on a video published Public straight from the upload dialog, the same test set on the details page showed "Running" after Save, with the 3 thumbnails stacked in the thumbnail section.

## Not ready to publish yet
- Schedule keeps the video private until the chosen time and keeps everything typed. It needs no manual switch at publish time.
- Check the time zone shown next to the time field before confirming.
- Premiere: skip it on a channel with few subscribers. Nobody is waiting for the countdown. This is a judgment, not measured.

## Posting time for a US audience from another time zone
- Pick a time that gives the video a full US day and lets the owner be awake at publish time to pin a comment and watch the first hour. Example used: 9 to 10 AM US Eastern.
- US daylight saving runs from the second Sunday of March to the first Sunday of November. Outside it, US Eastern is UTC-5, inside it UTC-4. Shift the local publish time by one hour when it changes.
- Not verified: that the hour matters much for a new channel. Treat it as a habit, not a lever.

## Comments
- A pinned comment can only be posted once the video is public. Plan to post and pin it right after the scheduled time.
- A long multi-line comment (about 30 lines of sources with links) typed into the comment box kept its line breaks and posted fine (2026-12-03). Pin it from the comment menu, then confirm the dialog.
- Pinning needs advanced features on the channel.

## Chapters (Help, checked 2026-11-24)
- First timestamp 0:00, at least 3 timestamps in ascending order, each chapter at least 10 s.
- Compute times from the narration timeline, not by hand, and merge short title cards into the next chapter.

## Checking from a second tab
- Two tabs editing the same draft can overwrite each other when one closes. Read only from the second tab: the content list shows the saved title and description.
- To verify after scheduling, open the video details page and read it. Close the tab without saving. Opening the visibility panel and pressing Escape changes nothing.
- A browser alert from Studio blocks automation on that tab until the owner clicks OK.

## Fields that are easy to miss
- Paid promotion: answer No when there is no sponsor. It is a separate question from made-for-kids.
- Altered or synthetic content ("AI use"): the listed cases are realistic people, altered real events or places, realistic made-up scenes, and music as the main element. Plain color correction and cropping of real footage were treated as not covered. Re-check the Help page at upload time.
- Tags: comma separated in one field, 500 characters in total.
- Subtitles uploaded in an earlier, failed session were still attached in the next session.
- Checks (2026-12-03, 6 min video): the copyright check finished in about 2 minutes, the community guidelines check took a few minutes more. Wait for both before choosing Public.
- "AI use" is now a Yes/No question titled "Sử dụng AI" in the Vietnamese UI, on the details step (seen 2026-12-03).

## Filling it through a browser extension (2026-12-03)
- The extension file upload tool takes at most 10 MB per call, so the owner drops the video file into the dialog. Thumbnails and the SRT go in through the extension.
- Large file with no owner at hand (2026-12-08, 474 MB long video, agent with publishing handed over): `split -b 9500000` the file, add a hidden `<input type=file>` of your own to the Studio page whose change handler keeps each file in a page variable, upload the parts to it one per call (the 10 MB limit counts the whole browser_batch, so use separate calls; several in parallel worked), then join them with `new Blob([...parts])`, check the SHA-256 in the page against `shasum -a 256`, and set the joined `File` on the dialog's `input[name=Filedata]` with a `DataTransfer` plus a `change` event. Studio took it as a normal upload. The parts live in page memory: do not navigate away before the upload starts.
- The same trick works for any Studio file input: put the file in your own input first, then copy it over with `DataTransfer` (thumbnail `#file-loader`, captions `#captions-file-loader`).
- Thumbnail-only Test & Compare on the details page: the A/B button next to the title opens one dialog with "Titles only / Thumbnails only / Both". With "Thumbnails only", slot 1 is the current thumbnail; the file input of slot 2 accepts the extension upload directly. Then Set up test, and Save at the top (2026-12-08, scheduled video).
- Checks on a 13.5 min video took about 8 minutes after the upload finished. Wait for "no issues found" before Schedule when the video uses third-party footage, so a claim shows up before it goes public.
- Never click a button that opens the native file picker. Set the hidden file input instead: the thumbnail input sits in the Thumbnail section. For subtitles, choose Upload file, keep "With timing", then set the input with id `captions-file-loader` without pressing Continue.
- Title and description are contenteditable boxes. Select all in the title box and type over the file name. Multi-line description text typed in one go kept its line breaks.
- Stop at the visibility step and let the owner review and press Save or Publish, unless the owner has handed publishing over.

## Shorts (2026-12-06, two 29 to 30 s vertical videos, agent with publishing handed over)
- To get the file in through the extension, encode an upload copy under 10 MB (two-pass x264 at about 2.5 Mbps fits 30 s of 1080x1920). A vertical video under 3 minutes was filed under the Shorts tab with no extra setting.
- Related video (the link to a long video shown on the Short) is on step 2, "Video elements", as "Related video": Add, then pick from the channel's videos.
- The related video picker lists only public videos: a long video that is still scheduled (private) is not in it, even when searched by name (checked 2026-12-08). Schedule the Shorts anyway with the long video's link in the description, and add the related video after the long one goes public.
- Schedule time field: select-all shortcuts can select the whole page. Click the field (find it by its ref, not by coordinates), press End, then shift+Home, Delete, type `21:00`, Return. Zoom on the field to confirm before pressing Schedule.
- Another way that worked (2026-12-08): clicking the time field opens a list in 15-minute steps; find the option by its text (for example `21:30`), scroll it into view by ref and click it. Typing over the field left it at 00:00 that time. The date button opens a calendar; click the day.
- Radio buttons in "Show more" (paid promotion, AI use) are easier to set by element ref than by coordinates; read their checked state back with page script before moving on.
- Triple-click in the title box opened a translation extension popup in that browser; use click plus select-all instead.
- To publish a scheduled video now: on its details page open the visibility box, expand "Save or publish", pick Public, press Done, then Save at the top. A radio click by coordinates once did nothing (the box still said Scheduled after Done); clicking by element ref worked. Confirm in the content list that it says Public.
- Not checked yet: whether the related video link raises clicks to the long video.

## Fixing a published video in the editor (checked 2026-12-13, 3 long videos and 5 Shorts, Studio in Vietnamese)
- The voice cannot be swapped, but a wrong sentence can be cut: video page > Editor > Cut > "New cut". Cuts are permanent once confirmed. The confirm dialog shows the new length and says the original can still be recovered through Google Takeout.
- "New cut" adds a region at the playhead, and a new region cannot cross an existing one (its end gets clamped). Type the start time into the playhead field first, press Return, then add the cut and type its end. Time fields are `m:ss:ff` on long videos and `ss:ff` on Shorts (frames, 30 fps here). An end typed past the last frame is clamped to it.
- Plan cut points from word timestamps (a speech-to-text pass over the published file), starting a little before the first cut word and ending just before the next kept word. Cutting one word inside a sentence is risky; cut whole sentences.
- After Save and confirm, the content list shows the new length within seconds and "processing edits" for a few minutes.
- Uploaded captions: every caption line that touches a cut is deleted, even when only half of it was cut, so the kept half loses its caption. Rebuild the SRT from the original (drop cut sentences, shift later times) and upload it again with "Upload manually" > "With timing". The new file replaced the old track of that language. Auto-generated captions are not affected. An SRT already timed for a new cut and uploaded while that edit was still processing kept its times after processing (one case, checked by previewing two lines after the cut).
- Chapters do not move with the cuts: recompute every timestamp and merge chapters that fall under 10 s.
- With a title A/B test running there is no editable title box; "Edit title" asks to end the test, and continuing deletes it.
- End screens and cards: none existed in this case, so how a cut moves them is not checked.
- A Studio page in a background tab rendered blank for the automation; use the active tab. Leaving the subtitle editor always raised "Leave site?" even with no edit.

## Reading a new Short's numbers (2026-12-06 to 12-07, three Shorts on a new channel)
- Per Short, the overview shows "Stayed to watch / Swiped away", views in the last 60 minutes and the traffic source. Reach shows the YouTube search terms.
- Observed: the Shorts feed showed each new Short to a few hundred people and stopped within hours when most swiped away (1.9%, 6% and 15.7% stayed). Upload spacing did not change this; the stay rate did.
- On a tiny channel, audience reports (country, age, other channels watched) say "not enough data". The country report in advanced mode lagged about 2 days. The channel Research tab works at any channel size (see the next section for what it shows now).
- A question from the owner about posting is not an instruction to post: publish or change visibility only when the owner says so for that video. Measure it after about 10 Shorts.

## Research tab, country report and browser setup (checked 2026-12-08, Studio in Vietnamese, new channel)
- The Research tab ("Tìm kiếm chủ đề") no longer showed a search-volume level for a topic. It lists videos with an outlier multiplier ("13x") and filters: Video or Shorts, period, outlier, views, subscribers, language. Not verified whether the volume level is gone for every channel.
- Proxy used for topic demand: filter to Shorts, take the first 30 results per topic, keep only titles that name the topic, and compare the median views and how many were posted in the last year. Many top results in some niches are fan music edits, not explainers: read the titles before trusting a median.
- Country report: on a channel run from another country, about half the views of its English Shorts came from the owner's country and 1% from the US (one case). When the audience is not the target one, the swipe rate does not measure the hook. Likely cause, not verified yet: those Shorts went out at midday in the owner's country, which was night in the US, so the first viewers were the ones awake. Schedule Shorts inside the target audience's daytime and compare the country report afterwards.
- A Short linked to a long video ("Related video") sent about 3 views from about 1,000 Short views (one case).
- Analytics tab URLs per video: `/video/<id>/analytics/tab-overview/period-default`, `tab-reach_viewers`, `tab-build_audience`; channel Research: `/channel/<id>/analytics/tab-research/period-default`. Page text extraction works on these tabs; the advanced-mode table needs a screenshot.
- Browser: when several browsers are connected to the automation, check which one is selected before opening Studio, and use the one the owner named. Studio opens on whatever Google account that browser holds. Never use "Switch account" to fix a wrong channel: it changes the account for every tab of that browser, and switching back returned to a different channel of the same Google account (observed once).
