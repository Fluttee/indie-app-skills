# First App Store submission: what blocks it

Collected 2026-12-01 from third-party release notes and general knowledge, not yet walked through on a real first submission. Date each item when it is seen in App Store Connect.

## Before the first upload

- Create the app record in the App Store Connect web UI (Apps > +). The bundle ID and SKU are permanent. An App Store Connect API key reportedly cannot create apps (`POST /v1/apps` returns 403). Not verified.
- Upload a build: see the flutter-ios-testflight-upload skill. The App Store version string (for example `1.2.0`) must equal the build's `CFBundleShortVersionString`, which a Flutter app takes from the part before `+` in `pubspec.yaml`. Otherwise the build cannot be attached.

## Binary rejections seen on first uploads (not verified here)

- **ITMS-90683, missing purpose string**: the binary uses a privacy-sensitive API with no `NS...UsageDescription` in `Info.plist`. A plugin can link the API even when the app never calls it (a photo picker pulls in `NSPhotoLibraryUsageDescription`). Add the string. Localize it with the flutter-gen-l10n skill when the app has several languages.
- **90771, background mode without its setup**: `UIBackgroundModes` lists a mode the app does not set up, for example `processing` without `BGTaskSchedulerPermittedIdentifiers`. Remove modes the app does not use.

## Version page and App Information

Each of these stops Submit for Review on a first version:

- Screenshots for each required device size (see [screenshots.md](screenshots.md)), name, subtitle, description, keywords, support URL.
- Privacy Policy URL (App Information).
- Copyright (version page), for example `2026 <Company or developer name>`.
- Content Rights: whether the app shows third-party content. Ask the owner, do not guess.
- Age Rating questionnaire. Ratings are 4+, 9+, 13+, 16+ and 18+ since 2025, and an app with ads must answer Yes to advertising (see admob-ads-launch).
- App Privacy: the data types answers must be **published**, not only saved (see [data-safety.md](data-safety.md) for the Play side, and the SDKs' own privacy pages).
- Pricing and Availability: set a price, Free included. Nothing is submittable until a price is set.
- App Review Information: contact name, email, phone, and a demo account with steps when features sit behind sign-in.
- Export compliance for the build: see ios-export-compliance.
- In-app purchases go in the same submission as the version: see revenuecat-iap-launch.

The Add for Review step and the Draft Submission panel list everything still missing. Use that list as the final checklist instead of guessing.

## After submitting

- Removing a version from review is reported to put it at the back of the queue. Get the submission complete first. Not verified.
- Reply to App Review in App Store Connect after the fixed build or metadata is submitted, so "fixed in this version" is true when they read it.
