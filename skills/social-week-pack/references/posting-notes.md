# Posting notes per platform

What an owner needs to post each kind of item without asking. Each line says when it was checked and how. "Unverified" means it comes from third-party guides only, or that the guides disagree.

## TikTok

- **Music:** the video is uploaded with a silent audio track. The sound is chosen in the TikTok app at posting time ("Thêm âm thanh" / Add sound). Checked by the owner, 2026-11.
- **Scheduling:** TikTok Studio on a computer schedules from 15 minutes to 10 days ahead, Creator or Business account only, and a scheduled post cannot be edited (delete and upload again). Third-party guides, 2026-11-22. The mobile app is said to have no scheduling, guides disagree (unverified).
- **Comments with links on other people's posts get the account limited.** An account that posted many link comments on strangers' videos had its comments hidden: its replies on its own videos stopped showing to others. Seen 2026-11-22. While limited, keep posting videos, stop commenting, and do not retry the same comment. The account status screen was not found at the path guides give, check the inbox (system notifications) and Settings search instead.
- **Answer in the pinned comment** formats (quiz posts) depend on comments working. Hold them while comments are limited.
- **Comparing demand between topics or regions (checked 2026-12-19, web, logged in):** TikTok gives no search counts. Two proxies work from a tab on tiktok.com:
  - Autocomplete: `fetch('/api/search/general/sug/?keyword=<words>&aid=1988', {credentials: 'include'})` returns `sug_list[].content`, most searched first. Type the shared prefix ("<topic> ") to see which variants rank, then count how many suggestions name each variant. The list changes a little between calls, so compare, never quote it as a number.
  - Views of other people's posts: the search API (`/api/search/item/full/`) needs a signature, so a direct call returns nothing. Wrap `window.fetch` in the page to keep the `/api/search/` responses (`item_list[]` with `stats.playCount`, `createTime`, `author.uniqueId`, `desc`), then load each query with `history.pushState` to `/search/video?q=...` plus a `popstate` event, and scroll to the bottom for the second page. About 20 to 24 videos per query.
  - Count only posts of the same kind as yours. A business posting its own customers' list, or a viral post on another subject, draws its own audience and says nothing about the topic. One generic post can also show up under every region's query: dedupe by id.
- **Photo carousel safe area on an iPad (seen on a device, 2026-12-19, 1080x1920 slides):** the app shows a 3:4 crop, about y 240 to 1680. The caption box (account, title, caption, location) sits over the bottom left, about x 20 to 410 and y 1320 to 1485 for a 2-line title plus 2-line caption plus location; a shorter caption makes it lower. The buttons cover the right edge from about x 980. A phone preview in the creator studio put the caption from about y 1390 (not checked on a phone device). Owner decision: long list slides may run to about y 1510, accepting that the box covers part of the last item's left side on an iPad.
- **Long lists over the carousel limit (about 35 slides):** keep each group (a day) whole on one slide when it fits one, let the next group follow on the same slide when it fits whole, and cut only a group taller than a slide, repeating its header with "(continued)". A 151-item month went from 57 to 34 slides this way plus slightly smaller secondary text, without dropping any field.
- **Photo carousels:** a QR on a slide cannot be scanned on the phone that shows it. Put "or search <App name> on App Store, Google Play" next to it, and check that the name finds the app first in each store. Owner decision 2026-12-19: a mid-carousel app slide sells the app's main use (not the post's topic) so one slide serves every post of the series, with the same download box as the last slide. Its effect on reach is not measured yet.
- **Trend posts (checked 2026-12-30, web, logged in):** the sound page and the sound inside a trend video can differ. One trend's laughs were in the videos but not in the listed "original sound", so picking that sound alone does not recreate it: listen to both first. The most liked posts of that trend used its sentence almost word for word as the caption. Open with that sentence, add one short twist, then a few trend and topic hashtags. Likes also depend on the account and the posting day, so this is a pattern, not a cause.
- **No link in the caption, no plan built on a pinned comment** (owner decision, 2026-12-30): put the app name and the address on the video itself.

## YouTube Shorts

- **Upload as a Short, not as a video.** In the YouTube app: + > Create a Short > the gallery button at the bottom left > pick the video. Only this path offers Sound (music from the library) in the editor. The "Upload a video" path has no music option. Checked by the owner, 2026-11-22.
- **Length and shape:** up to 3 minutes, vertical or square (YouTube Help answer 15424877, checked 2026-11-24).
- **Sound cannot be added after posting in the mobile app** (YouTube Help, 2026-11-22). Re-upload, or try YouTube Studio on a computer (unverified for Shorts).
- **Thumbnail:** the app offers a frame picker. Drag it to the first second when the video opens on a title card. A custom image upload exists too, the owner had it on a new channel (2026-11-22). Guides disagree on who gets it (unverified).
- **Scheduling:** the app's visibility step has a schedule option, guides disagree on Shorts support and the window (unverified).

## Facebook

- **Groups:** links in the post text are thought to lower reach (unverified, common advice). Put them in the first comment. Read the group rules first, some ban app links. One group per day, never the same text in many groups the same day.
- **Groups the owner does not run cannot be scheduled.** Groups the owner admins can (unverified).
- **Page:** Meta Business Suite schedules posts. Guides give 29 days or 75 days ahead (unverified, check in the account).
- **Personal profile and groups use the owner's own voice;** the page uses the brand voice.

## Zalo

- Personal messages only, to people who already used the app. One message each, no broadcast to strangers.

## Zalo Video

Checked 2026-12-01 on one account, posting from the Zalo app.

- **Posts come from a personal Zalo account.** Name it after the app so the copy can use the brand voice.
- **The bio link cannot be tapped.** Show the web address and a QR with its own `utm_source` on the video itself.
- **No scheduling.** The owner posts by hand on the day.
- **No music library.** Mix music into the file before upload. Pick a library whose license covers use outside its own platform (Pixabay Content License does, it only bars sharing the track as a standalone file). YouTube Audio Library terms for use outside YouTube are unclear, so skip it.
- Not verified yet: the longest video allowed, and whether links in the caption can be tapped.

## Posting by API (for a tool that posts for the owner)

Read 2026-12-01. These are why the queue keeps "owner posts, ticks done" as the default.

- **Facebook groups:** no API. Meta removed the Groups API from 2024-04-22 (TechCrunch 2024-02-05; Meta's own changelog not read). Groups stay manual.
- **TikTok Content Posting API:** an unaudited client can only post private videos, for at most 5 users per 24 hours. Public posts need TikTok's audit (developers.tiktok.com, Direct Post reference). No audit timeline is published.
- **YouTube Data API `videos.insert`:** uploads from an unverified API project created after 2020-07-28 are locked to private until the project passes an audit (developers.google.com, videos.insert). The upload quota cost differs between Google pages: check the Quotas page.
- **Threads:** up to 250 API posts per 24 hours (Threads API docs). Whether app review is needed: unverified.
- **Reddit:** new API access needs Reddit's approval (blogs only, unverified on Reddit's pages).
- **X:** pay per use, posts with a link cost more (the post price is only on third-party pages, unverified).
- **Compose links (no API, no key):** each opens the site's own new-post box with the text filled in, and the owner presses Post. X `https://x.com/intent/tweet?text=` (docs.x.com, checked 2026-12-16), Threads `https://www.threads.com/intent/post?text=` (Threads web intents docs, 2026-12-16), Bluesky `https://bsky.app/intent/compose?text=` (docs.bsky.app intent links and the app's code, 2026-12-18). URL-encode the text and check the length first (X 280, Threads 500, Bluesky 300). None takes a photo or video.
- **Installs per `utm_source` on Play:** shown in Play Console store listing reports. No API or bulk report found that splits by UTM (unverified that none exists): ask the owner for a screenshot or type the numbers in.
