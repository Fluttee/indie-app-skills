---
name: flutter-macos-developer-id-release
description: Build a Flutter macOS app for testers outside the Mac App Store: Developer ID signed, hardened runtime, notarized, stapled and zipped, with automatic signing so Xcode makes the provisioning profile that keychain-access-groups needs. Covers why `flutter build macos` alone is not enough on a new team, the export options, the checks before notarizing, and which capabilities a Developer ID profile cannot have. Use when handing out a macOS zip or DMG, or when a Developer ID export or the keychain fails.
---

# Flutter macOS: a Developer ID build for testers

Checked 2026-11-18 on Flutter 3.50.0, Xcode with the macOS 27 SDK, a company team where the Account Holder made the "Developer ID Application" certificate. Notarization itself was **not run yet** in that check.

## Steps

1. `flutter build macos --release --config-only`: writes `Flutter/ephemeral` for Xcode. A full `flutter build macos` cannot pass `-allowProvisioningUpdates`, so on a team that has no profile yet it fails to sign.
2. `xcodebuild archive -workspace macos/Runner.xcworkspace -scheme Runner -configuration Release -archivePath <out>/Runner.xcarchive -allowProvisioningUpdates`. The Flutter build runs inside it.
3. `xcodebuild -exportArchive -archivePath ... -exportOptionsPlist macos/ExportOptions.plist -exportPath <out>/export -allowProvisioningUpdates`, with `method developer-id`, `teamID`, `signingStyle automatic`, `destination export`. Xcode makes the Developer ID provisioning profile.
4. Check before notarizing: `codesign --verify --deep --strict`; `codesign -dvv` shows `Authority=Developer ID Application` and `flags=...runtime` (hardened runtime, notarization refuses without it); `codesign -d --entitlements -` still has the entitlements you need.
5. `ditto -c -k --keepParent --norsrc --noextattr --noqtn --noacl <app> <zip>` (see Gotchas: the plain form breaks the app when unzipped in Finder), `xcrun notarytool submit <zip> --keychain-profile <profile> --wait --output-format json`; on anything but `Accepted`, `xcrun notarytool log <id>`. Then `xcrun stapler staple <app>`, `spctl --assess --type execute`, and zip again for testers.
6. Once per Mac: the Developer ID certificate with its private key (export a `.p12` from the Mac that made it; usually only the Account Holder can make one), Xcode signed in to an Apple ID on the team, and `xcrun notarytool store-credentials <profile> --apple-id <id> --team-id <team id> --password <app-specific password>`.

## Notarize with Xcode's account, no notarytool profile

**Verified 2026-12-11** (Xcode with the macOS 27 SDK, company team): on a Mac where Xcode is signed in but `notarytool` has no keychain profile (`No Keychain password item found for profile`), notarize from the archive instead of step 5. No app-specific password is needed.

1. Copy the export options and set `destination` to `upload` (`plutil -replace destination -string upload <copy>`), keeping `method developer-id`.
2. `xcodebuild -exportArchive -archivePath <out>/Runner.xcarchive -exportOptionsPlist <copy> -exportPath <dir> -allowProvisioningUpdates`: it signs and sends the app to the notary service ("Uploaded Runner", "EXPORT SUCCEEDED").
3. `xcodebuild -exportNotarizedApp -archivePath <out>/Runner.xcarchive -exportPath <dir>`: fails until the notary service accepts, then exports the app already stapled. Retry every 30 s in a background loop; it took about 2 minutes.
4. `xcrun stapler validate <app>` and `spctl --assess --type execute --verbose=2 <app>` (`source=Notarized Developer ID`), then zip with `ditto` as above.

A script can try the `notarytool` profile first and fall back to this when the profile is missing.

## A plain Xcode app (no Flutter)

**Verified 2026-12-15** (a non-sandboxed SwiftUI menu bar app, Xcode with the macOS 27 SDK, company team): signed, notarized through Xcode in about a minute, stapled, and the downloaded zip `accepted` with `source=Notarized Developer ID`. The same flow without step 1:

- In the Release configuration of the app target: `CODE_SIGN_STYLE = Automatic`, `DEVELOPMENT_TEAM = <team id>`, `ENABLE_HARDENED_RUNTIME = YES`, and no `CODE_SIGN_IDENTITY = "-"` left from ad hoc builds. Debug can stay on another team.
- `xcodebuild archive -project <App>.xcodeproj -scheme <App> -configuration Release -destination 'generic/platform=macOS' -archivePath ... -allowProvisioningUpdates`, then the export of step 3.
- An app with no capability that needs a profile (no Keychain groups, App Groups, iCloud, push) exported with no provisioning profile and registered no App ID, so the bundle ID is not tied to that team.
- Guards worth scripting: stop when the Release `DEVELOPMENT_TEAM` (from `xcodebuild -showBuildSettings`) differs from `teamID` in the export options; check `TeamIdentifier=<team id>` in `codesign -dvv` and no `get-task-allow` in `codesign -d --entitlements -` before uploading; refuse to tag a release built with the notarize step skipped, and write no zip in that mode so it cannot be published by mistake.
- Notarizing through Xcode in a script: export with `destination upload`, then retry `xcodebuild -exportNotarizedApp` every 30 s with a timeout. How a refused build shows there is not verified (likely only as the timeout), so keep the `notarytool` path for its log.
- Users updating from an ad hoc build to the Developer ID build: settings in `UserDefaults` are keyed by bundle ID and stay. A login item (`SMAppService`) may need turning on again (not verified).

## Gotchas

- `keychain-access-groups` needs a provisioning profile. Signed without one (manual signing with only the certificate), every Keychain write fails with `-34018`. Automatic signing with `-allowProvisioningUpdates` gives the profile.
- **Verified 2026-11-18:** a Developer ID profile cannot have Sign in with Apple; the export fails with "The Sign In with Apple capability is not available for Developer ID provisioning profiles". Use the browser flow there (`flutter-supabase-apple-sign-in`).
- A zip signed but not notarized opens only on the Mac that built it. Keep a `SKIP_NOTARIZE`-style switch for signing checks, and never hand that zip out.
- `xcodebuild` warns "Using the first of multiple matching destinations" (Any Mac, arm64, x86_64): harmless for an archive.
- Set `LSApplicationCategoryType` in `Info.plist` and hardened runtime (`ENABLE_HARDENED_RUNTIME = YES`) for Release.
- An app outside the store does not update itself unless you add an updater: each build is a new zip.
- **Verified 2026-12-15 (macOS 26):** zip for users with `ditto -c -k --keepParent --norsrc --noextattr --noqtn --noacl`, never plain `ditto -c -k --keepParent`. The build's files carry extended attributes (`com.apple.provenance`, on the symlinks inside each `.framework` too), and plain `ditto` stores them as inline `._*` entries (hundreds for a Flutter app). Finder's Archive Utility cannot put them back on the symlinks, leaves `._App` and `._Resources` in the framework root, and the app fails with "unsealed contents present in the root directory of an embedded framework": users see "Apple could not verify ... is free of malware" although the app is notarized. `ditto -x -k` restores them, so a check done that way passes. Script a guard: fail when `zipinfo -1 <zip>` lists any `._` or `__MACOSX/` entry (`grep -Eq '(^|/)\._|^__MACOSX/'`) (read it into a variable first: `grep -q` in a pipe under `pipefail` can miss it). Dropping the attributes keeps the signature and the stapled ticket (`stapler validate` and `spctl` still pass).
- To check a zip as users get it: download it, unzip with `open -g -W -a "Archive Utility" <zip>`, then `codesign --verify --deep --strict` and `spctl --assess --type execute -v`. Not with `unzip` (it writes the `._*` files as plain files and always breaks the seal) and not only with `ditto -x -k`.
- A published zip with this fault needs no new build: unzip it with `ditto -x -k`, zip the app again with the flags above, replace the asset and its checksum. Publishing the zips on GitHub: `github-desktop-release-repo`.
