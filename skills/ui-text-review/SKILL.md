---
name: ui-text-review
description: How to review and shorten user-facing text (app strings, l10n files, landing pages, emails) without making it wrong. Lists the ways "shorter" edits broke meaning in a real multi-project review, and the checks against code, screen and owner decisions that each proposal needs before anyone applies it. Use before proposing or applying copy edits, anti-"AI slop" text passes, or bulk wording rules across l10n files.
---

# Reviewing UI text without breaking it

From a text review of several apps and sites (Flutter, macOS SwiftUI, Astro, a TypeScript dashboard) on 2026-11-28, then an audit on 2026-12-01 of what other sessions applied from it. The review looked at wording only. The audit found no rule-breaking errors left in code, but about ten edits that dropped information or became ambiguous, plus several proposals that were simply false and were stopped only because the applying session checked the code.

## Rule: every proposal carries evidence

A proposal is ready only when it names the code behind the text (`path:line`) and says what it checked. Sessions apply proposals literally, so an unchecked proposal becomes a bug.

## Failure patterns seen (all verified in the audit)

1. **Rule stated as absolute, code says otherwise**: "No, every day counts" while the config had required days plus optional days. Read the constants before writing any rule, count or duration.
2. **"Consistency" rename merging two concepts**: a group of people and a time round were renamed to one word.
3. **Dropping a word that carried meaning**: removing "your" where it meant device time vs server time; removing "on this server" turned an operator error into one the user reads as "set up my email".
4. **Dropping the word that disambiguates**: removing an imperative ("Hãy") left "Cài đặt để tiếp tục", where "Cài đặt" is also the Settings tab.
5. **Removing a "repeats the button" footer that was the only disclosure**: "Check for Updates" only opened a web page, and the bug report silently pre-filled device details. The footer said both.
6. **Merging warnings into one constant and keeping only half**: an estimate caveat said both "misses some purchases" and "may count test ones"; the shared constant kept only the second.
7. **Absolute words that are false on some platforms**: "Receive only" for images, while phones could still send them by hand.
8. **Headlines that become puns**: "Ôn đúng chỗ hay sai" reads as "right or wrong".
9. **Stale facts kept while shortening**: a privacy note listed two fields; the payload sent seven. Shortening is the moment to re-check the claim.
10. **Proposals based on an old file version** or on a key that was already fixed.
11. **"Consistency" rename that overrides a planned name and promises the wrong target**: a support action named in the feature plan was renamed to "Sponsor <App>", while its link opened the repository page (which lists several funding options), not a sponsor page. Read the link target and the feature plan before renaming an action.
12. **Telegraphic shortening**: "Pick sections, order and style. At least one stays on." and "every 15 s" mid-sentence read like notes, and translators copy the clipped tone. Shorter is not better when articles, a verb or a unit word go missing.
13. **Shortening drops a qualifier from one half of a pair**: "RAM at most every 15 s and processes every 60 s" now states an exact period for the second part. Keep qualifiers on every item they apply to.
14. **Clunky "fix" of a mixed-language label**: after a section became "Top <items>" in Vietnamese, "Number of top apps" turned into "Số mục trong Top ứng dụng". Name what the setting controls ("Số ứng dụng hiển thị") instead of echoing the section title.
15. **Literal translation of "top"**: zh-Hans "顶级" means "top-level, elite", not "using the most". For ranked lists use 排行 (用户排行, 进程排行), or 显示的…数量 for counts.

## Checks before proposing

- **Facts**: find the constant, rule, default or payload behind the sentence. Check whether the old text was already wrong.
- **Client constant vs server config**: if the number in the text is an app constant while the server reads the same value from remote config, the text (and any logic using it) drifts when the config changes. Read the config in the app with the server's default and bounds as fallback, and reload it where the screen stays mounted (pull to refresh, retry a failed read on resume). Check that the copy still reads well at the bounds (e.g. "0 optional days"). Seen 2026-12-01.
- **Concepts**: one word per concept; do not merge two because they look alike.
- **Screen context**: open the widget or page. Does the new text duplicate a neighbour, or did it carry context nothing else gives (where a button goes, what is sent, which device)?
- **Picked mockups**: removing a heading, a hint or a footer changes the screen layout, not only the text. Check the design files for the string first; if a picked mockup has it, ask the owner instead of dropping it (seen 2026-12-01: a heading and a hint dropped as "repeats" were both in the approved mockup).
- **Platforms**: does the sentence hold on every platform that shows it?
- **Owner decisions**: search docs (feature plans too), TODO files and commit messages for the string before "fixing" it. A text that looks odd may be a deliberate choice (for example matching the store listing and its screenshots).
- **OS labels**: quote the current name of OS settings (see `macos-login-items-path`).
- **Locales**: when the meaning changes, every locale changes; placeholders and plurals intact. A number placeholder next to a noun ("the last {n} days") needs an ICU plural even when today's value gives one form only: the value can come from config and change.
- **Store assets**: if a string also appears in store screenshots or listings, say that the assets need regenerating.

## Bulk rules (dropping "please", "your", imperatives)

List every affected key, then check each one in context. A blanket rule is how items 3 and 4 above happened.

## Output format that worked for the audit

A table per project: verdict (WRONG, LOST, LOCALE, WORSE), commit, `path:line`, before, after, evidence with `path:line`, suggested fix. OK items only counted.

The audit itself needs the same checks. Two of its findings were wrong when re-checked before fixing: a "lost" promise was a deliberate owner change that matched the store listing, and "an older build does not get it" was true (the receiver skips rows with an encryption version it does not know). Re-read the code and docs for each finding before fixing it.
