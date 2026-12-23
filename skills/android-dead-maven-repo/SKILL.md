---
name: android-dead-maven-repo
description: Fix an Android build that fails because a vendor's own Maven server (not Maven Central or Google) returns 403, 503 or times out for an SDK. Covers telling a dead server from a region block or a local cache, finding the vendor's new coordinates, what to check when swapping the SDK (permissions, R8 rules, iOS URL handling), and why unrelated dependencies fail too. Use when Gradle says "Could not resolve", "Received status code 403" or "503" from a vendor host, or when a build works on one machine and fails on a clean one.
---

# A vendor's Maven server is down

Checked 2026-12-24 on Flutter 3.50.4, AGP 9.3.1 and Gradle 9.5, with the Paytm plugin `paytm_allinonesdk` (server `artifactory.paytm.in`).

## Activation triggers

- `Could not resolve <vendor>:<sdk>` or `Received status code 403/503 from server` for a vendor host.
- The build works on a machine with a warm Gradle cache and fails on CI or a new machine.

## What is going on

- A plugin in `pubspec.yaml` is built into the Android app even if no code calls it, so its dead server breaks apps that never use the feature.
- A plugin that adds its repository to every project (`rootProject.allprojects`) makes Gradle ask that server for unrelated libraries too. A 5xx there can fail those as well.

## Diagnose

1. Request the exact `.pom` URL from the error a few times. One failure proves nothing.
2. Test the same URL from several countries (for example check-host.net), including the vendor's home country. Failing everywhere means the server, not your region.
3. Look for the same artifact on Maven Central. Then read the vendor's current docs: they may have moved to a new package name and group id.

## Fix, in order of preference

1. Move to the vendor's current package, if its SDK is on Maven Central.
2. Limit the vendor's repository to its own group with `content { includeGroup(...) }`. This protects the other libraries, not the vendor's SDK.
3. Do not rely on a warm cache or a copied AAR without checking the licence.

## Check after swapping the SDK

- **Old fork patches.** If the old plugin was a patched fork, carry each patch over to the new one.
- **Permissions.** Compare `aapt2 dump permissions` on the release APK. Remove a permission the SDK declares but never uses with `tools:node="remove"` in the app manifest, after checking its bytecode.
- **R8.** Add the keep rules from the vendor's docs if the AAR ships none, then check `mapping.txt` of the release build.
- **iOS links.** Plugins get an opened URL in turn until one returns `true`. A payment plugin that always returns `true` hides links from the plugins after it. Test with `xcrun simctl openurl <udid> "<scheme>://..."` and confirm a later plugin sees the link.
- **Server side.** New SDK hosts can need a newer server plugin. Say so in the release note.

## Not verified

- A real payment with the new Paytm SDK (`paytmpayments_allinonesdk` 1.0.5) on Android or iOS.
