---
name: social-week-pack
description: Prepare a whole week of social posts for an app in one run and hand them to the owner on one phone page ("what to post today"), so the owner only posts. Builds a week queue (posts, media, captions, first comments, UTM links, per-platform posting steps), uploads the media to a private claude.ai Artifact and publishes a page with copy and save buttons and "posted" ticks that the next run reads back. Use when the user asks for a weekly marketing run, a posting plan for the week, a posting queue or "what do I post today", or when a project skill builds on it.
---

# Weekly social posting pack

The agent prepares, the owner posts. One run per week makes everything the owner needs for 7 days, so they do not have to ask what is next. Posting stays with the owner: never post, comment or message on their behalf.

A project skill holds the app's own part (channels, UTM sources, copy library, asset generators, voice and rules). This skill holds the process, the queue format, the page and the posting notes.

**Own schedule app instead of the page:** when the project skill names a schedule app of the owner's (an API and a script that takes `week.json`, or MCP tools that read the calendar and add drafts), use its read-back in step 2 and its push in step 6, and skip every page step here. The planning rules stay the same. With MCP tools, plan each post straight in the app and write no `week.json`: a second copy of the week only drifts. Put what the owner does by hand (which group, the sound, the disclosure switch) in the post's note, and read the week back at the end to check every post is there once. Do not run both: two places with ticks drift apart, and moving the ticks over later is manual work (seen 2026-12-15, after two weeks of running a page and an app side by side).

## Run

1. **Week:** the Monday it starts (`yyyy-mm-dd`). On a Sunday, prepare the week that starts tomorrow.
2. **Read back last week** before planning:
   - Posted ticks: `ArtifactData` `list` on the page URL, collection `done` (or the schedule app's week API, see above). Each document id is a post id, with `at`, `day` and `channel`. Posts without a tick were not posted: carry the useful ones over, drop the stale ones (a dated schedule, an expired event).
   - The project's numbers if any (installs per UTM source, views per post). Do more of the formats that brought installs, less of the ones that did not.
3. **Pick the posts** from the project's plan and copy library. Respect each platform's limits in [references/posting-notes.md](references/posting-notes.md), mostly: one community group per day, links in the first comment in groups, nothing automated-looking on an account that was limited. A short video from the owner's own photos (masking, motion, text box): [references/photo-video.md](references/photo-video.md). Threads reach, topics, Insights and maker post images: [references/threads.md](references/threads.md).
   - **One piece of content, one day:** every channel's copy of the same video (short video apps, Shorts, Reels) goes on the same day. Spreading one video over the week to fill empty days was rejected by an owner (2026-12-03) as messy.
   - **Day and hour by audience:** pick each post's time for the people it is for, in their time zone, and put the reason in the post's note. Students, office workers and families are free at different hours, so two apps of one owner should not share one fixed hour. Starting points: "When to post" in the `seo-indexing-and-launch` skill's `references/distribution.md`. The channel's own numbers win over them.
   - **Dated content first:** a monthly hook or a schedule for the month goes in the first days of the month, evergreen posts after it.
   - **A schedule or list post** (seen once, 2026-12-03, two carousels of the same template on one short video account: 47K views and 217 comments against 130 views and 0 comments): the one that worked was posted before the period started, its caption opened with a question viewers answer with their own case ("which date is your school?"), and its cover told a new viewer what to look for. The one that failed was posted after the period started, opened on dates already past, and its cover line spoke about the update. Post before the period, drop past entries when posting later, keep "updated" as a small badge, and reply to every comment with the answer for that viewer.
   - **What lifted or sank posts on one small short video account** (14 posts read on 2026-12-25, one niche, not tested elsewhere): per view, likes and comments were about the same on hits and flops, so the gap was how many people stopped at the cover. Hits: a list for the biggest cities posted before the period (small regions on the same template got about a twentieth of the views), a plain text card asking a two-option question anyone answers in one word about something they really went through (most comments on the account, almost no saves or shares), and a real photo with emotion (about 8x the like rate). Flops: open questions that need thought or a long answer, narrow topics, and posts after the date. A two-option question must offer a choice people really have: an owner rejected examples the user cannot choose (2026-12-25).
   - **A news post** (seen once, 2026-12-24, two posts on the same rule): the one with about 2.5x the views in a quarter of the time had a cover that told the viewer what the rule means for them, in the platform's own plain note template, two slides with all test items on one and no answers. The other opened with an invitation ("test yourself"), a branded poster, eight slides and the answers inside. Per view they scored the same, and the bigger account (8x followers) also played a part. Keep the news true: the stronger post overstated the rule.
   - **Posted on another day:** move the post's `day` to the day it went up, keep its `id` (ticks are keyed by it) and update the tick's `day`.
4. **Make the media** with the project's generators. Keep every input next to the output (captures, sources, the command), not in a scratchpad. Every video and image must show how to find the app on the media itself: wherever the app name shows, put a short web address next to it (for example under the name on the opening and end cards, in the brand color). A caption, bio or pinned comment is not enough: comments can be hidden and captions are often not read. Check this before the post goes into the queue.
   - **Data that was updated after a post was made** (a schedule, a price list, a list of places): render the media again from the new data and say it is an update, with the date, on the cover and in the caption. Then mark each changed item on the media with a label that says what changed, for example "New", "Added: <name>" with the added part highlighted, or "Moved" with the new place. A plain "Changed" tag was rejected by an owner (2026-12-03): readers cannot tell what changed. Find the changes by comparing the data with its version before the update (for example the file at an earlier commit), not by hand, and list removed items in the report, since a removed item cannot be shown on the media.
   - Owners post from a computer as well as a phone: give the local folder of an image set too, because the page only saves one image at a time.
5. **Write the queue** `<queue dir>/<week>/week.json` (format below). Every post is complete: media, post text, first comment, UTM link, steps. The owner should never have to ask how to post it.
6. **Publish the page** (below), or push the week to the schedule app. Use the page URL the project skill records. Create a new page only for a new project, then record its URL there.
7. **Report** in a few lines: the page link, how many posts per channel, what only the owner can do this week, what was carried over.

## Queue format (`week.json`)

```json
{
  "app": "<App name>",
  "week": "2026-11-23",
  "title": "<Week label shown on the page>",
  "ui": { "weekdays": ["CN", "T2", "..."], "copyText": "..." },
  "channels": { "facebook-group": { "label": "Nhóm Facebook" } },
  "asks": [ { "text": "<Task only the owner can do>", "why": "<What it unlocks>" } ],
  "posts": [
    {
      "id": "2026-11-23-group-<slug>",
      "day": "2026-11-23",
      "channel": "facebook-group",
      "where": "<Which group, page or chat>",
      "title": "<Short name of the post>",
      "note": "<Optional: one line on timing or a rule>",
      "media": [ { "path": "<repo-relative file>", "label": "<button label>" } ],
      "text": "<Post text, ready to paste>",
      "textLabel": "<Optional: what the text is on this platform, e.g. Title>",
      "fields": [ { "label": "<e.g. Description, Tags>", "text": "<ready to paste>" } ],
      "comment": "<First comment, ready to paste>",
      "steps": [ "<Step on the platform>", "..." ]
    }
  ]
}
```

- `id` is stable and unique across weeks (start it with the day). The ticks are keyed by it.
- `ui` overrides the page labels (English by default). The keys are the `UI` object at the top of the page script. A translated page also sets `copyField` (for example "Chép {label}"), or the buttons of `textLabel` and `fields` stay in English.
- A platform with several fields gets each one as its own copy block, named as the platform names it: a YouTube Short has `textLabel` "Title" plus `fields` for the description and the tags, and a step for the thumbnail (which frame to pick). One "post" box for a title leaves the owner looking for it, and a missing description or tags field is a missing piece.
- Media `path` is relative to the project root. `kind` (image or video) comes from the extension.

## Publish the page

The page template is [assets/queue_page.html](assets/queue_page.html), filled by [scripts/build_queue_page.py](scripts/build_queue_page.py). The asset URL map (`assets.json`) sits next to the queue weeks and is committed.

```sh
S=<this skill dir>/scripts/build_queue_page.py
python3 $S pending <queue dir>/<week>/week.json <queue dir>/assets.json   # files to upload
# upload them: Artifact publish with url=<page url>, asset=true, file_paths=[...]
python3 $S record <queue dir>/assets.json <path> <url>                    # once per uploaded file
python3 $S build <queue dir>/<week>/week.json <queue dir>/assets.json <scratchpad>/queue.html \
  --title "<Page name>" --accent "<brand hex>" --accent-dark "<lighter hex>"
# publish: Artifact publish with url=<page url>, file_path=<scratchpad>/queue.html
```

- **First page of a project:** publish once with no media to get the URL. Declare `capabilities: {"assets": {}, "db": {}, "downloads": true, "user": {}}` and pass an `icon`. Then upload, build and republish to that URL. Later republishes omit `capabilities` to keep them.
- Before each republish, `read` the page once in the session (the Artifact tool refuses a publish to a page this session has not read).
- The page shows the week as a day strip (today first), the owner's asks, then one card per post with copy buttons, media with a save button (the `downloads` capability, or long-press when it is not there), steps, and a "posted" tick stored in the `db` collection `done` (local storage when the store is not reachable).
- Saving a set of images: the page runs in an iframe without the web-share permission, so the phone share sheet ("save all images") is not reachable, and each `downloads.save` asks the viewer to confirm (checked 2026-12-03). Owners find saving image by image tiring: give the local folder for a computer, and for a phone either one button that saves each image in turn (one confirm each) or one zip (one confirm, then unzip on the phone). Not built yet.
- Asset uploads are capped (20 MiB each through the page, check the Artifact tool's limits). Re-encode a longer video smaller before uploading rather than dropping it.

## Do not

- Post, comment, like, follow or message on the owner's accounts, or ask for their passwords.
- Put the same text in many groups on the same day, or links in comments on other people's posts.
- Promise reach or installs. Say what was measured and when.
- Put app names, IDs or project rules in this skill. They go in the project skill.
