---
name: flutter-ios-testflight-upload
description: Upload a Flutter iOS build to App Store Connect (TestFlight) from the command line with the Apple ID already signed in to Xcode, no API key and no Transporter. Covers reusing the archive and ExportOptions.plist that `flutter build ipa` leaves, keeping the build number, the signing check before upload, and the dSYM warnings that do not block it. Use when an ipa is built and should go to TestFlight from a terminal or an agent.
---

# Flutter iOS: upload to TestFlight from the command line

Checked 2026-11-20 on Flutter 3.50.0 and Xcode 27.1, automatic signing on a company team, the Apple ID of a team member signed in to Xcode (Settings, Accounts). Two uploads, both succeeded. The second (checked 2026-11-20) showed up in App Store Connect after about 15 minutes, already Valid, and could be selected on the app version right away (the app sets `ITSAppUsesNonExemptEncryption` to false, so no compliance question).

## Steps

1. `flutter build ipa --release`. It leaves:
   - `build/ios/archive/Runner.xcarchive`
   - `build/ios/ipa/<name>.ipa`, `DistributionSummary.plist`, `ExportOptions.plist`
   - The generated `ExportOptions.plist` has `method` `app-store-connect`, `destination` `export`, `signingStyle` `automatic`, `teamID`, `manageAppVersionAndBuildNumber` `true`, `uploadSymbols` `true`
2. Check the signing before anything leaves the Mac: `plutil -p build/ios/ipa/DistributionSummary.plist` lists the team id, the team name and one "iOS Team Store Provisioning Profile" per target (app and each extension). The app inside the archive is still signed "Apple Development"; the export re-signs it for distribution
3. Copy the export options and turn them into an upload:

```sh
cp build/ios/ipa/ExportOptions.plist /tmp/upload.plist
plutil -replace destination -string upload /tmp/upload.plist
plutil -replace manageAppVersionAndBuildNumber -bool false /tmp/upload.plist
xcodebuild -exportArchive \
  -archivePath build/ios/archive/Runner.xcarchive \
  -exportOptionsPlist /tmp/upload.plist \
  -exportPath /tmp/ios-upload \
  -allowProvisioningUpdates
```

4. Success ends with `Uploaded Runner` and `** EXPORT SUCCEEDED **` (about a minute for a 37 MB ipa)

## Notes

- **From an agent's sandboxed shell, signing fails.** Checked 2026-11-29 with Claude Code: run in its sandbox, `flutter build ipa` archives fine but the export prints `No signing certificate "iOS Distribution" found` and `No Accounts`, although Xcode is signed in. The sandbox keeps xcodebuild away from the Keychain, which holds the Xcode account's session, and a Mac with no local Apple Distribution certificate needs that session for cloud signing. Run the export and upload with the sandbox off. The archive is kept, so only step 3 needs to run again. Before saying Xcode is signed out, check `defaults read com.apple.dt.Xcode DVTDeveloperAccountManagerAppleIDLists`, which lists the signed-in Apple IDs. Seen again 2026-12-18 with other words: `Failed to Use Accounts` and `missing Xcode-Token` on the iOS export, `No Accounts` on a macOS notarize export (`destination` `upload`). The account was listed, the owner had not signed out, and a plain rerun with the sandbox off passed both at once. Read these errors as "sandbox" first, never as "signed out". The exception, seen 2026-12-27: two exports with the sandbox off both ended in `missing Xcode-Token`. The owner signed in again in Xcode > Settings > Accounts and the same export then uploaded, so with the sandbox already off, ask for that sign-in instead of retrying
- **App Store Connect prefills What's New** (checked 2026-12-18): a new version's "What's New in This Version" opens with the last version's text, and typing into it appends. Select all and delete before typing, then check the field before Save
- **`Account credentials have expired` at the very end** (checked 2026-12-04, Xcode signed in): the export signed fine and the upload reached `Progress 100%`, then `Upload failed. Account credentials have expired.` with `** EXPORT FAILED **`. Xcode still listed the account, and nothing reached App Store Connect. Running the same `xcodebuild -exportArchive` again about 20 minutes later succeeded, with the same build number. The owner may have opened Xcode in between, so whether a plain retry alone fixes it is not verified. Retry the export once before asking anyone to sign in again; if it fails again, open Xcode, Settings, Accounts, select the account and sign in if it asks
- **`Missing Flutter build settings. Run "flutter build ios --config-only"` while archiving** (checked 2026-12-04, Flutter 3.50.1, Xcode 27.1), although `Generated.xcconfig` is fine and `xcodebuild -showBuildSettings` lists `FLUTTER_BUILD_DIR`: the scheme's pre-action "Run Prepare Flutter Framework Script" (Swift Package Manager projects) got none of the xcconfig settings. Cause: `Release.xcconfig` had `#include? "../../.env"`, and a `#` comment line in `.env` is not valid xcconfig. Keep a `.env` that Xcode includes to `KEY=value` lines only (no `#` comments), then build again
- **`Cannot open constant extraction protocol list input file from .../<Pod>.build/.../<Pod>_const_extract_protocols.json` while archiving** (seen once 2026-12-18, Flutter 3.50.1, Xcode 27.1, on a CocoaPods dependency): `flutter build ipa` ended with `Encountered error while archiving for device`. Running the same command again, without cleaning, archived and exported fine. Cause not confirmed (a missing intermediate file in DerivedData). Retry once before cleaning or changing anything
- No `ExportOptions.plist` when the export failed: `flutter build ipa` writes it only on success. Write one by hand with `method` `app-store-connect`, `teamID`, `signingStyle` `automatic`, `destination` `upload`, `manageAppVersionAndBuildNumber` `false`, `uploadSymbols` `true`. It worked the same on 2026-11-29
- `destination` `upload` sends the build with the Xcode account: no App Store Connect API key, no `altool`, no Transporter
- `manageAppVersionAndBuildNumber` `false` keeps the version and build number from `pubspec.yaml`. With `true`, Apple's export option lets Xcode change the build number; what it would have changed was not tested
- An upload is outward-facing and cannot be taken back: once a build number is uploaded, it cannot be reused. Raise the number after `+` in `pubspec.yaml` first
- Warnings `Upload Symbols Failed. The archive did not include a dSYM for <Framework>.framework` appeared for the closed-source binary frameworks of Firebase Analytics, Google Mobile Ads and the User Messaging Platform. They did not stop the upload. Crash reports from those frameworks stay unsymbolicated
- Export compliance questions per build: see the `ios-export-compliance` skill
