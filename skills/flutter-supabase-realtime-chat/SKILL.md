---
name: flutter-supabase-realtime-chat
description: Build an in-app chat (group and one-to-one) on Supabase with supabase_flutter. Postgres Changes versus private Broadcast, a unique channel topic per listen, catch-up after a reconnect or app resume, a paused flag for a hide during the first load, one collapsed unread notification per chat instead of one per message, hiding the push for the chat on screen, and the widget test tap trap after enterText. Use when adding chat or live comments to a Flutter + Supabase app, when "messages arrive twice", "messages missing after the phone sleeps", "a listener stops after reopening the screen", or when chat pushes spam every member.
---

# Flutter + Supabase realtime chat

Checked on 2026-11-22 with supabase_flutter 2.18 / realtime_client 2.7.3, Flutter 3.x, Riverpod 3, tested on an Android phone against a hosted dev project.

## 1. Postgres Changes or Broadcast

| | Postgres Changes on the messages table | Broadcast from the database, private channel |
|---|---|---|
| Who receives | Realtime checks the table's SELECT RLS for each listener, so a one-to-one message never reaches a third member | Needs RLS on `realtime.messages` and private channels |
| Project setting | None | Private-only channels need "Allow public access" turned off in the Realtime settings, a project-wide change |
| Scale | One RLS check per listener per row; fine for small groups (tens of members) | Scales better |
| Filter | One filter per subscription (`circle_id=eq.<id>`), INSERT only | Topic per room |

For small groups, Postgres Changes needs no project setting change. Add the table to the `supabase_realtime` publication in the migration. Plan to move to Broadcast if rooms grow large.

## 2. A unique topic for each listen

Verified in the realtime_client 2.7.3 source: `RealtimeClient.channel(topic)` always creates a new `RealtimeChannel` and adds it to the list. It does not return an existing channel with the same topic. Two listens on the same topic (a screen reopened before the old stream was cancelled) give two channels, and `removeChannel` on one can tear down the other's join.

- Name each listen uniquely, for example `'chat:<roomId>:<counter>'`.
- In the stream's `onCancel`, call `client.removeChannel(channel)`.

## 3. Catch up on every (re)subscribe

The `subscribe` callback reports `RealtimeSubscribeStatus.subscribed` on the first join and again after a rejoin. Messages inserted while the socket was down are not replayed.

- Emit a marker (for example `null`) from the repository stream on `subscribed`. The notifier then loads the rows after the last id it has (`id > last`, ascending, with a limit).
- If the catch-up hits the limit, or the list is empty, reload the newest page instead of filling a gap.
- Merge by id. The user's own message comes back from the insert RPC and again from the feed.

## 4. Close the feed while the app is hidden

Use an `AppLifecycleListener` in the screen: `onHide` closes the feed, `onShow` opens it and catches up (point 3).

Trap: the app can be hidden while the first page is still loading. If `build()` opens the feed after its `await`, it opens it while hidden. Keep a `_paused` flag. `pause()` sets it, `build()` only listens when not paused, and `resume()` clears it and listens only if `state.hasValue` (otherwise the first page will). Guard every step after an `await` with `ref.mounted` (Riverpod 3).

## 5. One unread notification per chat, not one per message

Without this, a 20-member group sends 19 rows and 19 pushes per message.

- Give each chat a stable key in the row (for example `payload ->> 'thread'`: the room id, or the room plus both user ids sorted for a one-to-one chat).
- Add a partial unique index: `(user_id, (payload ->> 'thread')) where kind = 'chat' and read_at is null`.
- Insert from the send RPC with `on conflict (user_id, (payload ->> 'thread')) where kind = 'chat' and read_at is null do update set payload = payload || {count + 1}, created_at = now()`.
- The push sender only sends rows with `pushed_at is null`. The update keeps the old `pushed_at`, so only the first message pushes. A statement-level push trigger fires on the update path too, so it should check `exists (... where pushed_at is null)` before calling the sender.
- Opening the chat marks the row read, so the next message pushes again.
- Keep message text out of the push and the notification row (sender name or room only). The lock screen should not show free text.

## 6. No push for the chat on screen

Keep a set of open chats (the screen adds its chat on open and on show, and removes it on hide and dispose). When a foreground push for one of them arrives, do not show it; mark its notification read instead.

## 7. Widget test: pump after enterText

A send button that enables when the text is not empty rebuilds after `enterText`. Tapping right away hits the old, disabled button and the test sees no send. Call `await tester.pump()` between `enterText` and `tap`.

A loading spinner keeps `pumpAndSettle` from finishing; use `pump()` plus a timed `pump(duration)` for tests that stop mid-load.

## Not verified

- Behaviour with hundreds of listeners per room on Postgres Changes (only small groups tested).
- iOS background and resume timing.
