---
name: reward-points-abuse-guards
description: Design in-app reward points (sign-up bonus, onboarding tasks, referrals, rewarded ads, streaks) so they stay inside Google Play policy and cannot be farmed with extra accounts, reinstalls, account deletion or factory resets. Covers what Play forbids (rewards for ratings, rewards for installing apps), recognising a device again without Play Integrity (ANDROID_ID), a claims table that survives account deletion, referral guards, and checking that new rewards do not inflate the economy. Use when a user asks "give points for signing up / inviting a friend / watching an ad", "stop people farming the sign-up bonus", "can I reward users for rating or installing my other apps", or "how do I know this phone already claimed the bonus".
---

# Reward points: policy and abuse guards

A points economy (credits, coins, tokens) where users earn points for one-time tasks and recurring actions. Server: any database with append-only ledger rows (examples use Postgres / Supabase).

Checked 2026-11-10: the Play policy page, Android docs and the `device_info_plus` changelog cited below. Abuse paths come from a design review, not from attacks seen in production.

## Activation triggers

- "Give points for sign-up, onboarding steps, inviting a friend, watching an ad, a daily streak".
- "Users farm the sign-up bonus with new accounts / reinstalling / deleting the account".
- "Reward users for rating the app or for installing our other apps".
- "Recognise a device again after reinstall without Play Integrity".

## Google Play policy (verified 2026-11-10)

From the [User Ratings, Reviews, and Installs](https://support.google.com/googleplay/android-developer/answer/9898684) policy:
- "Don't offer rewards or incentives for ratings or reviews." No "rate us, get points". Virtual items count as rewards.
- No inflating install counts "by illegitimate means", and no "incentivizing users to install other apps as the app's main functionality". Google also filters incentivized installs and may pull the app from top charts. So rewarding a Play install of any app, your own included, is a risk to that app.
- The page does not mention referral rewards. Pay a referral on real activity by the invited user (a verified action), never on the install itself (not verified with Google, a safer reading).

## Recognising a device

| Option | Survives reinstall | Survives factory reset | Notes |
|---|---|---|---|
| Install ID (random UUID in app storage) | No | No | Only tells installs apart |
| `ANDROID_ID` (`Settings.Secure.ANDROID_ID`) | Yes, from Android 8, if package name and signing key stay the same | No | Scoped per signing key **and per Android user**: a work profile or secondary user has its own value. No permission needed |
| Play Integrity device recall (beta) | Yes | Yes | 3 bits per device, needs an interest form, see `android-play-integrity` |

- Flutter: `device_info_plus` removed `androidId` (changelog: "to avoid Google Play policies violations"). The separate package `android_id` returns it. Store only a salted hash, use it for fraud prevention only, and declare "Device or other IDs" in Data safety. Not verified: a Play policy page that names ANDROID_ID for this use.
- Because ANDROID_ID resets on factory reset and differs per profile, also cap paid device rewards per `model + sdk + IP` (or a similar coarse key) and flag outliers.

## Guards, in order of value

1. **Claims table that survives account deletion.** If the ledger and device rows cascade on account delete, "delete account, sign up again" re-earns every one-time reward. Keep a separate table with no foreign key to the user: unique `(device_hash, task)` and unique `(account_hash, task)`, where `account_hash` is a hash of the identity provider's stable subject (for example the Google account id). Insert the claim and the ledger row in one transaction.
2. **Pay from server-observed facts, not client-written flags.** "Enable permission X" pays when the server first sees data that needs X, not when the client sets `x_enabled = true`.
3. **One device, one credit per action per day.** Put the device hash on the action rows and add a unique index on `(device_hash, target, day)`, so several accounts on one phone cannot earn for the same action.
4. **Referrals:**
   - pay when the invited user first does a verified action;
   - require that action from a device that never acted for another account;
   - do not count actions on the inviter's own content;
   - claw back the reward if the invited user is removed for cheating;
   - cap per inviter per month and per device.
5. **Repeatable rewards (ads, streaks):** one ledger row per event with a sequence number. A unique index on `(user, reason, day)` blocks the 2nd ad of the day. Verify rewarded ads on the server (AdMob server-side verification) and cap per device.

## Economy check

Each new faucet adds up. In one review, rewarded ads (3 per day, 30% of users) plus a 7-day streak bonus almost doubled a regular user's net gain per cycle, back to the level that had been rejected earlier for inflation. Before shipping new rewards:
- Run the economy simulation with the new faucets and an upper bound (everyone uses every faucet).
- Prefer non-point rewards for ads (a cosmetic, one use of a paid feature) when the points must stay scarce. In a group product where a missed duty costs other members (shared testing, team streaks), do not let an ad or a subscription excuse a missed day: the others pay for it.
- Do not put a user's own stats or data behind a rewarded ad: users complain about it in competitor reviews (seen in one market review, 2026-11).
- Keep every amount in remote config.

## Not verified

- Whether Play Integrity passes in a work profile or secondary user.
- Whether device recall bits are shared across Android users on one device.
