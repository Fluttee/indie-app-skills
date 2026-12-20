---
name: flutter-windows-store-msix
description: Package a Flutter Windows app as MSIX for the Microsoft Store with the msix package on GitHub Actions, and test the unsigned package there by installing it. Use when putting a Flutter app on the Microsoft Store, when a store MSIX must be tried before Partner Center signs it, or when the data of a packaged app is not where it was expected. Excludes the zip without an installer (flutter-windows-release-folder).
---

# Flutter MSIX for the Microsoft Store

Verified 2026-12-17 with `msix` 3.18.0, Flutter 3.50.1, runner `windows-2022`. The package passes the upload check of Partner Center, and a paid app built this way passed certification on 2026-12-18, a day after it was submitted; its Store page went live the same day.

## Packaging

- `msix` is a dev dependency, configured under `msix_config:` in `pubspec.yaml`. With `build_windows: false` it packs the build already in `runner\Release`
- `dart run msix:create --store --identity-name ... --publisher "CN=..." --publisher-display-name ...`. All three are required with `--store` and come from Partner Center > Product > Product identity. They are not secrets. Before the store account exists, package with test values. After that, put them in `msix_config` (`store`, `identity_name`, `publisher`, `publisher_display_name`)
- With `--store` the file is not signed. The store signs it
- The version comes from `version:` in `pubspec.yaml` without the build number: `1.0.0+7` becomes `1.0.0.0`. The store wants the fourth number at 0 and a higher version for every upload, so raise `x.y.z`, not the build number
- `capabilities: ''` gives only `runFullTrust`, which every Flutter app needs. Partner Center asks for the reason
- It makes all tiles from `logo_path` (`trim_logo: false` keeps the margin) and adds the Visual C++ runtime DLLs itself

## Trying the unsigned package in CI

1. Set `AllowDevelopmentWithoutDevLicense` = 1 (DWORD) under `HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\AppModelUnlock`
2. Unpack the `.msix` (it is a zip) and run `Add-AppxPackage -Register <folder>\AppxManifest.xml`. In PowerShell 7 first `Import-Module Appx -UseWindowsPowerShell`
3. Open it with `explorer.exe "shell:AppsFolder\<PackageFamilyName>!<Application Id>"`, then find the process by name. The same key and screenshot steps as for the plain `.exe` work

This tests the manifest and the app with its package identity, not the signature or the read-only install folder.

## Where the data goes

- Files the app writes to `%APPDATA%` land in `%LOCALAPPDATA%\Packages\<PackageFamilyName>\LocalCache\Roaming\...`
- Seen once: with the app's company folder already in `%APPDATA%` from an earlier run of the plain `.exe`, the file was not there. Delete that folder before the test, and look in both places

## Partner Center submission (seen 2026-12-17)

- Reserve the name first (New product > MSIX or PWA app). Submit within three months or the name is lost. Non-ASCII letters are dropped from `Package/Identity/Name`, so copy it, never guess it
- Upload the package before the listing: the listing languages come from the package
- `runFullTrust` makes a privacy policy required and sets the personal information answer to "Yes", even when the app collects nothing. Properties turns "Incomplete" only after the package is uploaded. A URL or the policy text itself is accepted
- The reason for `runFullTrust` goes in Submission options. Notes for the testers are on their own page, Additional Testing Information
- The price list has fixed tiers. For another price, create a market group with one market, pick "Free-form price" and type it in the format of that currency (`49.000` for VND, `49000` is refused)
- Age rating: answer for text too. Questions that only mention alcohol, drugs or blood count as "Reference", and still gave IARC 3+
- A paid app shows "update your tax and payout information" until both profiles are filled in (Account settings > Payout and tax profile assignment, up to 48 hours to check). The account owner does this. Creating the profiles is not enough: assign them to Microsoft Store there, for both the Sell and the AdsRevenue row, or Submit stays disabled. "Submit for certification" was still disabled right after the assignment and opened on a later check the same day, with the verification status still pending (2026-12-17)
- Screenshots: add one file, wait until it is uploaded, then the next. Several at once keep only one
