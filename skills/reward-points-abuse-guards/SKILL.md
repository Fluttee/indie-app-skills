---
name: reward-points-abuse-guards
description: Design in-app reward points (sign-up bonus, onboarding tasks, referrals, rewarded ads, streaks) so they stay inside Google Play policy and cannot be farmed with extra accounts, reinstalls, account deletion or factory resets. Covers what Play forbids (rewards for ratings, rewards for installing apps), recognising a device again without Play Integrity (ANDROID_ID), a claims table that survives account deletion, capping device removals so slot swaps do not re-earn, referral guards, task boards where users pay other users points (escrow, rejects, caps that survive deletion), and checking that new rewards do not inflate the economy. Use when a user asks "give points for signing up / inviting a friend / watching an ad", "stop people farming the sign-up bonus", "can I reward users for rating or installing my other apps", or "how do I know this phone already claimed the bonus".
---

# Reward points: policy and abuse guards

A points economy (credits, coins, tokens) where users earn points for one-time tasks and recurring actions. Server: any database with append-only ledger rows (examples use Postgres / Supabase).

Checked 2026-11-10: the Play policy page, Android docs and the `device_info_plus` changelog cited below. Abuse paths come from a design review, not from attacks seen in production.

## Activation triggers

- "Give points for sign-up, onboarding steps, inviting a friend, watching an ad, a daily streak".
- "Users farm the sign-up bonus with new accounts / reinstalling / deleting the account".
- "Reward users for rating the app or for installing our other apps".
- "Recognise a device again after reinstall without Play Integrity".
- "Let users post tasks and pay other users points for answers".

## Google Play policy (verified 2026-11-10)

From the [User Ratings, Reviews, and Installs](https://support.google.com/googleplay/android-developer/answer/9898684) policy:
- "Don't offer rewards or incentives for ratings or reviews." No "rate us, get points". Virtual items count as rewards.
- No inflating install counts "by illegitimate means", and no "incentivizing users to install other apps as the app's main functionality". Google also filters incentivized installs and may pull the app from top charts. So rewarding a Play install of any app, your own included, is a risk to that app.
- The page does not mention referral rewards. Pay a referral on real activity by the invited user (a verified action), never on the install itself (not verified with Google, a safer reading).
- What a violation costs (Play enforcement pages, checked 2026-11-23): a rejection at review does not count against the account; removals lead to suspension only when repeated; a suspension counts as a strike, and termination can reach related developer accounts. So an app whose core loop rewards installing and opening other apps puts the publishing account at risk, not only the app. Rewording the store listing lowers reviewer attention but does not change what the app does.
- Products where users install and use each other's test builds: accept only apps without a public Play page, so the rewards never reach installs of a public app. Checked 2026-11-23: `https://play.google.com/store/apps/details?id=<package>&hl=en&gl=<country>` answers 404 for an app that is only in closed testing (and for unknown packages), 200 for a public one, but also 404 in a country where a public app is not offered. So ask several countries and treat a 200 in any as public; treat other statuses, network errors and redirects away from the store page as "unknown" and refuse, not pass. Do it on the server (a function records the result; the step that accepts the app requires a recent result for the current package). An app offered only outside the asked countries still passes. This lowers the risk; it does not make an install-exchange loop policy-safe.
- Rating prompts: do not show "Rate on Play" only to users who reported a good outcome; offer it after any final answer. Based on Play's in-app review guidance against asking opinion questions before the rating prompt (not re-checked on 2026-11-23, a safer reading).

## Recognising a device

| Option | Survives reinstall | Survives factory reset | Notes |
|---|---|---|---|
| Install ID (random UUID in app storage) | No | No | Only tells installs apart |
| `ANDROID_ID` (`Settings.Secure.ANDROID_ID`) | Yes, from Android 8, if package name and signing key stay the same | No | Scoped per signing key **and per Android user**: a work profile or secondary user has its own value. No permission needed |
| Play Integrity device recall (beta) | Yes | Yes | 3 bits per device, needs an interest form, see `android-play-integrity` |

- Flutter: `device_info_plus` removed `androidId` (changelog: "to avoid Google Play policies violations"). The separate package `android_id` returns it. Store only a salted hash, use it for fraud prevention only, and declare "Device or other IDs" in Data safety. Not verified: a Play policy page that names ANDROID_ID for this use.
- Two package names signed with the same key on one phone (for example an old and a new `applicationId` during a rename) get the same ANDROID_ID, so the server sees them as one device. Seen 2026-11-24 on Android 13: both builds updated the same device row. Uninstall the old build on test phones.
- Because ANDROID_ID resets on factory reset and differs per profile, also cap paid device rewards per `model + sdk + IP` (or a similar coarse key) and flag outliers.
- Read the IP from a header the client cannot set. On Supabase Edge Functions (checked 2026-11-12 with a header-echo function): `cf-connecting-ip` and `sb-forwarded-for` hold the caller's IP; a client-sent `cf-connecting-ip` is refused by Cloudflare (error 1000) and a client-sent `sb-forwarded-for` is overwritten. `x-real-ip` is absent, and the **last** `x-forwarded-for` entry is an internal proxy whose address changes per call, so a "last entry" fallback caps strangers together. `*.supabase.co` had no AAAA record, so phones on IPv6 arrive over IPv4.
- An IP cap also hits strangers behind the same mobile carrier NAT (CGNAT) with the same model and SDK. Not measured: how often this happens. Weigh what a wrongly capped real user loses: if the device reward is what lets a new user reach the entry cost, a false cap blocks them completely, while a farmer still has to make a new account per claim. One product dropped the IP cap for that reason (2026-11-12) and waits for Play Integrity instead.

## Guards, in order of value

1. **Claims table that survives account deletion.** If the ledger and device rows cascade on account delete, "delete account, sign up again" re-earns every one-time reward. Keep a separate table with no foreign key to the user: unique `(device_hash, task)` and unique `(account_hash, task)`, where `account_hash` is a hash of the identity provider's stable subject (for example the Google account id). Insert the claim and the ledger row in one transaction.
2. **Pay from server-observed facts, not client-written flags.** "Enable permission X" pays when the server first sees data that needs X, not when the client sets `x_enabled = true`.
3. **One device, one credit per action per day.** Keep a unique `(device_hash, target, day)` holder, so several accounts on one phone cannot earn for the same action:
   - The client sends the server's id for its registered device; the server checks the device belongs to the caller and is not removed, then reads the hash itself. Never accept a raw hash from the client.
   - If the action rows are readable by other users (a partner, an app owner, a group), keep the holder in a private table instead of a column on those rows: the same hash on two accounts tells them the accounts share a phone.
   - Serialize per device (an advisory lock on the hash) before the check-and-claim, so two accounts reporting at once cannot both win.
   - Claim only when the action is complete (the threshold is reached), not on the first partial report. Otherwise a few seconds opened by mistake take the day from the account that really does the action, and the first account may still fail it.
   - Decide what the second account gets. In a group product where a missed action is punished, mark it excused (no reward, no penalty) rather than missed, so a shared family phone is not punished; the reward is still not paid twice. Decided in one product, 2026-11-12.
4. **Referrals:**
   - pay when the invited user first does a verified action;
   - require that action from a device that never acted for another account;
   - do not count actions on the inviter's own content;
   - claw back the reward if the invited user is removed for cheating;
   - cap per inviter per month and per device.
5. **Device slots ("at most N phones per account"):** if a device reward is paid per new device, "remove a device, add a new one" re-earns it. Cap removals per account in a rolling window (for example 2 in 30 days). Decided and checked with SQL tests in one product, 2026-11-15:
   - Count from an append-only removal log (`user, device, removed_at`), not from `revoked_at` on the device row. A removed phone that is not signed out comes back by registering again, which clears `revoked_at` and silently resets a cap counted from it.
   - Count distinct devices, not removal events: removing the same phone again after it came back pays nothing new, so it should not spend the cap.
   - Take the same per-user lock as device registration, so a removal and a new device cannot race past the slot count or the cap.
   - Keep the removed device's background-report credential if it can come back, but have every report path reject devices that are removed.
6. **Repeatable rewards (ads, streaks):** one ledger row per event with a sequence number. A unique index on `(user, reason, day)` blocks the 2nd ad of the day. Verify rewarded ads on the server (AdMob server-side verification) and cap per device.
7. **Users paying users (a task board where a poster pays points for answers):** design reviewed and checked with SQL tests in one product, 2026-11-30. Not yet seen in production.
   - **Escrow:** hold `(reward + fee) × seats` from the poster's wallet when posting. Pay each accepted answer from the hold, refund what nobody earned when the task closes and no answer waits, and burn the fee. Users move points, they do not print them. Partial unique indexes on the ledger (`hold` per task, `refund` per task, `pay` per task and user) make every move happen at most once.
   - **Account deletion must not reset caps.** If tasks cascade on the poster's delete, the answers go too, and every cap counted from answers resets. A throwaway poster could then funnel points to a main account without limit. Use `on delete set null` on the poster, then a trigger that closes the task and accepts the waiting answers. The answers stay, so the caps hold, and answerers are paid.
   - **A reject must cost the poster.** If a reject refunds the full reward, a poster gets free work by rejecting every answer. Make the rejected answer keep its seat and burn its fee.
   - **A reject must not punish the answerer.** A trust or score penalty on reject lets a poster drain other users' standing. Penalize only after an admin upholds a report.
   - **Pay at once when there is nothing to judge:** a poll choice cannot be wrong, and a system task has no reviewer.
   - **Cap system tasks separately.** They have no poster, so they print points. Give them their own smaller share of the earn cap.
   - **Who may answer:**
     - A registered, not-removed device.
     - Minimum trust.
     - No active restriction.
     - Never the poster's own task.
     - Never a task posted from a phone the answerer also uses (same device hash).
     - Never a task between two users who blocked each other. Hide those tasks in the read policy too.
   - **Rate limits:** answers per 24 hours, points per rolling window (count pending answers, not rejected ones), open tasks per poster.
   - **User content:** add a report path for tasks (Play's user-generated content policy) and a way for an admin to close one with a refund.
   - **Images:** check the files exist before accepting the post. Block deleting an image while an open task shows it.
   - **Policy:** say on the post screen that tasks cannot ask for installs or store ratings.
   - **Hourly settle job:** wrap each item in its own `begin ... exception when deadlock_detected ... end` block. The job locks task, then wallet across many tasks, while a user call locks its task, then its wallet. Without the blocks, one deadlock rolls back the whole batch.
   - **What stays open:** two colluding users on two phones can still move points up to the earn cap per window. Requiring one finished duty cycle before posting is an option (not built).

## Economy check

Each new faucet adds up. In one review, rewarded ads (3 per day, 30% of users) plus a 7-day streak bonus almost doubled a regular user's net gain per cycle, back to the level that had been rejected earlier for inflation. Before shipping new rewards:
- Run the economy simulation with the new faucets and an upper bound (everyone uses every faucet).
- Prefer non-point rewards for ads (a cosmetic, one use of a paid feature) when the points must stay scarce. In a group product where a missed duty costs other members (shared testing, team streaks), do not let an ad or a subscription excuse a missed day: the others pay for it.
- Do not put a user's own stats or data behind a rewarded ad: users complain about it in competitor reviews (seen in one market review, 2026-11).
- Keep every amount in remote config.

## Not verified

- Whether Play Integrity passes in a work profile or secondary user.
- Whether device recall bits are shared across Android users on one device.
