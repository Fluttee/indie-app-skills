---
name: app-store-remote-config-review
description: Audit and fix how a mobile app uses remote config or feature flags (Firebase Remote Config, Statsig, PostHog, LaunchDarkly, GrowthBook, RevenueCat paywalls, custom JSON endpoints) so it passes Apple App Review Guideline 2.3.1(a) "hidden features" and Google Play deceptive behavior policy. Use when an app is rejected with "review-environment detection functionality delivered through remote configuration", "the app contains hidden features", or 2.3.1(a), before submitting a build whose ads, paywall, IAP or features are toggled remotely, or when a user asks "will Apple reject my app because I use remote config?".
---

# App Store review and remote config

Apple does **not** reject an app for shipping a remote config package. It rejects an app when remote config is used to show App Review something different from what real users get. The rejection text looks like:

> Guideline 2.3.1(a) - Performance. The app contains hidden features. Specifically, we found the app contains review-environment detection functionality delivered through remote configuration.

Source case (Oct 2026): an indie Flutter app was rejected while it "only used remote config to switch a paywall design". The likely trigger is that a paywall, price display or feature could differ between the review session and production. Treat any remote switch on monetization as review-sensitive.

This skill audits the app, separates safe flags from risky ones, applies the smallest fix, and prepares the reply to App Review.

## Activation triggers

- Rejection mentions 2.3.1, 2.3.1(a), "hidden features", "dormant features", "review-environment detection", or "remote configuration".
- Before submitting a build where ads, IAP, paywall, onboarding or a whole feature can be turned on or changed from a dashboard.
- Questions like "is Firebase Remote Config allowed?", "can I enable ads after approval?", "can I A/B test the paywall?".

Not for: 2.5.2 rejections about downloading executable code (OTA updates such as Shorebird or JS bundle push can fall here depending on what they change), metadata-only 2.3 issues (screenshots, description), or 3.1.1 IAP rules on their own. Mention them if found, but they need their own fix.

## Required inputs

Ask only what the codebase and dashboard export cannot answer:

1. The exact rejection text, if there is one.
2. The remote values that will be live while the build is in review (a dashboard export or a screenshot of the parameters and their conditions).
3. Which flags the team plans to flip after approval.

## Artifacts read

- Dependency file: `pubspec.yaml`, `package.json`, `Podfile`, `build.gradle`.
All searches below skip generated and vendored code. Run them from the app root:

```bash
EX=(-g '!Pods' -g '!node_modules' -g '!build' -g '!.dart_tool' -g '!*.g.dart' -g '!*.freezed.dart')
```

- Remote config clients. Find where each client is created, then follow every key it reads to the UI it changes:

```bash
rg -n -i "${EX[@]}" "remote_?config|feature_?flag|statsig|posthog|launchdarkly|growthbook|unleash|configcat|optimizely|amplitude.?experiment"
```

- Remotely driven monetization. Only the hits that read a remote value matter; the rest is normal paywall code:

```bash
rg -n -i "${EX[@]}" "(paywall|offering|placement|variant|experiment).{0,40}(remote|config|flag)|(remote|config|flag).{0,40}(paywall|offering|placement|variant|experiment)"
```

- Review-environment detection, which is the actual rejection cause. Strong signals first; any real hit is a blocker:

```bash
rg -n -i "${EX[@]}" "in_?review|review_?mode|review_?version|apple_?review|is_?reviewer|testflight|sandboxReceipt|AppTransaction.*environment|storekit.*environment"
```

- Weak signals. Usually benign (the `in_app_review` rating package, receipt routing, debug-only code); check that the result never reaches a feature or UI decision:

```bash
rg -n -i "${EX[@]}" "sandbox|appStoreReceiptURL|isSimulator|isPhysicalDevice|isEmulator"
```

- Version, build, geo or IP gating on features. A remote `current_review_version`, `hide_for_version`, `max_version_with_ads`, `if (appVersion == remote.reviewVersion)`, or country, timezone or IP lookups that could match Apple reviewers:

```bash
rg -n -i "${EX[@]}" "review_?version|hide_for_version|(app|build)_?version.{0,40}(remote|config)|ipapi|ipinfo|ip-api|geoip|countryCode"
```

Timezone checks are left out of this search because notification scheduling makes them noisy. Check them by hand only when a feature decision reads the timezone.

- The local defaults bundled in the binary (`app_config.json`, `setDefaults`, `remote_config_defaults.plist`), because these are what App Review sees when the fetch fails.

## Workflow

### 1. Classify every remote key

| Class | Examples | Verdict |
|---|---|---|
| Tuning | ad cooldown, placement list, copy text, colors, retry counts, feedback form URL | Safe |
| Kill switch | turn ads, IAP, a broken feature **off** in an emergency | Safe |
| Forced update | `min_supported_version` that blocks old builds | Safe |
| Post-review enable | ads, paywall, IAP, a tab or feature **off** in the reviewed binary and turned **on** after approval | Risky, 2.3.1(a), worst when undocumented |
| Paywall swap | different paywall layout, price emphasis, trial wording, close button timing via remote | Risky, review what each variant shows |
| Review detection | any branch on "is this App Review / sandbox / TestFlight / review version / Apple IP" | Blocker, remove |

Rule of thumb: the safest setup is a live app **equal to or smaller than** what App Review saw. Anything that could make it bigger or different must be visible in the reviewed build and described in the review notes (step 5), never hidden or switched on only after approval.

### 2. Remove review detection

- Delete the detection code and the remote keys that drive it. Do not just set them to false; the code path itself is what Apple flags.
- Search the git history for removed-but-still-deployed keys and delete them from the dashboard too.
- Sandbox checks used **only** for receipt validation routing (sending sandbox receipts to the sandbox endpoint) are normal; keep them, but make sure their result never reaches UI or feature decisions.

### 3. Fix post-review enables

- Ship the reviewed build with ads, IAP and paywall in the state production will use. Set the bundled defaults and the live remote values to that state during review.
- If a feature is not ready, leave it out of the binary or behind a compile-time flag, not a remote one.
- A remote "turn IAP on later" gains little: the first IAP of an app has to be reviewed together with a build, and later products still go through review. It only adds the risk of looking like a hidden feature.

### 4. Make paywall experiments review-safe

- Every variant must be a real, complete paywall: clear price, billing period, trial and renewal terms (3.1.2 for subscriptions), a restore purchases action (3.1.1), and links to terms and privacy policy (commonly requested by App Review for subscriptions; confirm in the current guidelines). A visible close button is best practice, not a written rule.
- During review, serve the default variant to everyone, or keep all variants equally compliant so whichever one the reviewer gets is acceptable.
- Never target a variant by build version, sandbox, region of the reviewer or device type to keep the reviewer away from it.

### 5. Document the flags

- Add a short note to App Review Information > Notes when the build uses remote config for monetization: what it controls (ad frequency, paywall layout A/B test) and that all variants are visible in the build.
- Keep a list in the repo (`docs/remote-config.md` or the config README) of every key, its class from step 1, and who may change it.

### 6. Reply to a rejection

Fix first, then reply in Resolution Center. Template:

> Thank you for the review. We have removed the code that used remote configuration to change the app's behavior and resubmitted build X.Y.Z (N). Remote configuration is now limited to [ad frequency / emergency disable / minimum supported version / paywall layout test where every variant is included in this build and shows full subscription terms]. No feature is hidden from App Review or enabled after approval.

If nothing was hidden and Apple misread the use, say exactly what each key does and ask for a call through App Review. Do not argue without listing the keys.

## Google Play note

Play has no 2.3.1. An app that behaves differently for reviewers most likely falls under the Deceptive Behavior policy (not verified against a real Play rejection). The same rules from step 1 apply. Treat this as "as of the last check" and confirm in the Play policy center.

## Evidence rules

- For every risky or blocker key, cite the file:line where it is read and the UI it changes.
- Quote the exact rejection text; do not paraphrase guideline numbers from memory.
- State what was checked statically and what was not (dashboard conditions, live values, server-side targeting). Remote targeting rules live on the server and can hide review detection the code does not show; ask for the dashboard export when it matters.
- Mark guideline statements as "as of the last check" and link https://developer.apple.com/app-store/review/guidelines/#2.3.1

## Failure handling

- No dashboard access: audit the code and bundled defaults only, list the remote keys whose live values must be confirmed, and say the verdict is partial.
- Detection lives in a third-party SDK (an ads or attribution SDK that hides content on sandbox): name the SDK and version, check its docs for a setting to disable it, otherwise propose replacing it.
- Rejection persists after the fix with the same text: ask App Review in Resolution Center which behavior they observed, and request a phone call. Do not resubmit blindly.
- Team insists on enabling a feature after approval: explain the 2.3.1(a) risk, recommend shipping it in a new reviewed build instead, and record the decision.

## Approval points

Ask before:
- Deleting remote keys from the production dashboard.
- Changing live remote values (they affect current users immediately).
- Changing default monetization state in the binary (ads or IAP on or off).
- Committing, pushing, resubmitting or replying in Resolution Center, unless the user already asked for it.

## Output

1. Verdict: affected or not, with the deciding evidence.
2. Table of remote keys with class, file:line and action.
3. The diff, if any.
4. The values to keep live during review.
5. The App Review note and, if rejected, the Resolution Center reply.

## Acceptance checks

- [ ] No code branches on review, sandbox, TestFlight, review version, Apple IP or reviewer region for UI or feature decisions.
- [ ] Bundled defaults equal the production state for ads, IAP and paywall.
- [ ] Live remote values during review equal the production state.
- [ ] Every paywall variant is in the binary and shows price, period, trial and renewal terms, restore, terms and privacy links.
- [ ] Remote config is only used for tuning, kill switches, forced update, or compliant experiments.
- [ ] App Review notes describe remote-controlled monetization.
- [ ] Analyzer / lint clean and tests pass after any code change.
