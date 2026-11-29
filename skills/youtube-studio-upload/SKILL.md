---
name: youtube-studio-upload
description: Upload and schedule a long-form YouTube video in desktop YouTube Studio without losing the typed metadata, and set up Test & Compare (A/B titles and thumbnails) where it actually saves. Covers the upload dialog that sticks on "Saving...", scheduling instead of private when the owner does not want to publish yet, premieres on a new channel, chapter rules, posting time for a US audience from another time zone, and checking the saved state from a second tab without overwriting the owner's edits. Use when uploading or scheduling a video, when Studio says it could not save the video, when setting up Test & Compare, or when the user says "lên lịch video", "không lưu được video", "đặt A/B test", "đăng giờ nào", "có nên công chiếu".
---

# Upload and schedule in YouTube Studio

Checked 2026-11-29 on one long-form video (7.5 min, new channel with 0 subscribers, desktop Studio in Vietnamese, Chrome on macOS). Rules quoted from YouTube Help were read on 2026-11-24. Items marked "inferred" come from one case.

## The upload dialog only saves on Save or Schedule
- Observed: the dialog showed "Saving..." the whole time. A second tab reading the draft from the server still saw the file name as the title and no description. After the owner closed the tab, nothing typed had been kept.
- So fill every step, then end with **Save** (Private, Unlisted or Public) or **Schedule**. Do not close the dialog or reload the tab before that.
- Keep the metadata in a text file in the project, so a lost dialog costs only time.

## Test & Compare: set it on the details page
- Observed: with a title and thumbnail test set inside the upload dialog, Schedule failed with "we couldn't save your video" (a browser alert). After removing the test, scheduling worked.
- Observed: setting the same test (3 titles, 3 thumbnails, as pairs) on the video details page of the **scheduled** video saved normally.
- Inferred: the test inside the upload dialog caused the save failure. Not tested again to prove it.
- Help (2026-11-24): up to 3 titles and/or thumbnails, desktop only, needs advanced features. Not for Shorts, made-for-kids, mature-audience or private videos. The winner is judged by watch time share. Without a clear winner the first variant stays, so put the preferred one first.
- A scheduled video counted as allowed in this case, although it stays private until the publish time.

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
