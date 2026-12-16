---
name: flutter-mac-app-store-release
description: Build, sign and upload a Flutter macOS app to the Mac App Store from the command line with the Apple ID signed in to Xcode, then fill in App Store Connect. Covers why CODE_SIGN_IDENTITY on the xcodebuild command line breaks Swift Package resource bundles (ITMS-90284), the checks before upload, passing build settings that flutter build hides, and the App Store Connect steps for a paid Mac app. Use when publishing a Flutter desktop app on the Mac App Store or when Apple mails ITMS-90284.
---

# Flutter macOS: release on the Mac App Store

Checked 2026-12-17 on Flutter 3.50.1, Xcode 27.1, Swift Package Manager plugins, a company team, sandboxed app with no network entitlement. Build 1 was refused (ITMS-90284), build 2 with the fix was accepted (Complete, ready to submit) within about 15 minutes. App Review itself was not run yet.

For testers outside the store see `flutter-macos-developer-id-release`. For the upload itself see `flutter-ios-testflight-upload`, the same export options work for macOS.

## Steps

1. `flutter build macos --release --config-only -t <entry point>`: `flutter build macos` makes no archive.
2. `xcodebuild archive -workspace macos/Runner.xcworkspace -scheme Runner -configuration Release -destination 'generic/platform=macOS' -archivePath <path> -allowProvisioningUpdates`. The `FLUTTER_XCODE_<NAME>` variables work only through `flutter build`: pass those settings as `<NAME>=value` here.
3. `xcodebuild -exportArchive` with `method app-store-connect`, `signingStyle automatic`, `teamID`, `destination export` gives a signed `.pkg`. With `-allowProvisioningUpdates` Xcode registered the bundle ID and used a cloud managed Apple Distribution certificate, no certificate was on the Mac before.
4. Check the `.pkg` (below), then export again with `destination upload`.

## ITMS-90284: do not set the identity on the command line

"The executable '<App>.app/Contents/Resources/<package>_<package>.bundle' must be signed with the certificate that is contained in the provisioning profile."

`CODE_SIGN_IDENTITY="Apple Development"` and `DEVELOPMENT_TEAM` on the `xcodebuild` command line apply to every target, so the resource bundles of the Swift packages get a development signature, and the export does not sign them again. `codesign --verify --deep --strict` still passes, and the upload says it succeeded: the refusal comes by mail minutes later.

Flutter's template has `CODE_SIGN_IDENTITY = "-"` at project level. Override it for the app target alone, in the xcconfig the Runner target is based on (`macos/Runner/Configs/AppInfo.xcconfig`), with a default that keeps local builds as they are:

```
CODE_SIGN_IDENTITY = $(STORE_SIGN_IDENTITY:default=-)
DEVELOPMENT_TEAM = $(STORE_TEAM)
```

Then pass `STORE_SIGN_IDENTITY="Apple Development" STORE_TEAM=<team id>` to the archive. The bundles come out unsigned (they hold only `Info.plist` and `PrivacyInfo.xcprivacy`) and sealed by the app's signature.

## Check before uploading

- `pkgutil --expand-full <pkg> <dir>`, then on the app inside: `codesign -dvv` shows `Authority=Apple Distribution`, `codesign -d --entitlements -` has `com.apple.security.app-sandbox`
- For each `Contents/Resources/*.bundle`: `codesign -dvv` must not show `Authority=Apple Development`
- `lipo -archs`, `CFBundleVersion`, `LSApplicationCategoryType`, `ITSAppUsesNonExemptEncryption`
- A refused upload: raise the number after `+` and upload again

## App Store Connect, a paid Mac app

- Business page first: Paid Apps Agreement, bank and tax must be Active. Note the membership expiry date
- App names are unique across the App Store, all platforms: have a second name ready. The limit is 30 characters
- The version on the page must match `x.y.z` of the build, the page starts at `1.0`
- Screenshots: 1280x800, 1440x900, 2560x1600 or 2880x1800. Upload one at a time to keep the order
- If the developer also has a free iPhone app on the same subject, look at Pricing and Availability > "iPhone and iPad Apps on Apple Silicon Macs": it is on by default, so Mac users can get the free app next to the paid one. The owner decides
- The age rating counts references too: a few questions on alcohol law and first aid gave 13+
- Publishing the App Privacy answers and the review contact details are left to the account owner
