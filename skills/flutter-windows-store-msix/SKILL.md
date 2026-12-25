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

## One build for the zip and the Store

- Tell the packaged build apart at run time: `GetCurrentPackageFullName` (in the `win32` package) answers `APPMODEL_ERROR_NO_PACKAGE` outside a package. The family name is the first and last part of the full name (`Name_Version_Arch_ResourceId_PublisherId`)
- Packaged: turn off the app's own update check and link the Store page instead, `ms-windows-store://pdp/?PFN=<family>` (`launchUrl` opens it)
- The install folder carries the version and changes at each update. For a path that stays, set `execution_alias` in `msix_config`: Windows makes `%LOCALAPPDATA%\Microsoft\WindowsApps\<alias>.exe` (seen for a registered unpacked package on the runner). It is a reparse point: from Dart check it with `FileSystemEntity.typeSync(path, followLinks: false)`; whether `File.existsSync` sees it is not verified

## Open at Login from a package

- Seen on `windows-2022` (2026-12-21): a `.lnk` written to `[Environment]::GetFolderPath('Startup')` by a process inside the full-trust package lands in the real Startup folder, not in the package's `LocalCache` copy. So a login item made as a Startup shortcut works without a `windows.startupTask`. Point it at the execution alias. Not verified: the app starting at a real sign-in, and the same on Windows 10 or 11 desktops
- `nativeapi` / `launch_at_startup` 0.6 already take this route for a packaged app (a Startup shortcut instead of the `Run` key)
- To check such a write in CI, run a script inside the package: `Invoke-CommandInDesktopPackage -PackageFamilyName <family> -AppId <id> -Command <full path of powershell.exe> -Args "-NoProfile -ExecutionPolicy Bypass -File <script>"`, and have the script log to a folder outside the user profile (the workspace). An inline `-Command` gave no result and no error (2026-12-21)

## In the release workflow

- Pack in the same job, after the zip, from the same `runner\Release` (`--output-path`, `--output-name`). `continue-on-error: true` on the package and check steps keeps a Store failure from blocking the zip's publish while the Store build is new
- Write the check's report in a `finally`, so a stop halfway still leaves it in the run summary

## Where the data goes

- Files the app writes to `%APPDATA%` land in `%LOCALAPPDATA%\Packages\<PackageFamilyName>\LocalCache\Roaming\...`
- Seen once: with the app's company folder already in `%APPDATA%` from an earlier run of the plain `.exe`, the file was not there. Delete that folder before the test, and look in both places

## Partner Center submission (seen 2026-12-17)

- Reserve the name first (New product > MSIX or PWA app). Submit within three months or the name is lost. Non-ASCII letters are dropped from `Package/Identity/Name`, so copy it, never guess it
- Upload the package before the listing: the listing languages come from the package
- `runFullTrust` makes a privacy policy required and sets the personal information answer to "Yes", even when the app collects nothing. Properties turns "Incomplete" only after the package is uploaded. A URL or the policy text itself is accepted
- The reason for `runFullTrust` goes in Submission options. Notes for the testers are on their own page, Additional Testing Information, in the product's left menu (not in the submission): a Description (no credentials allowed there) and Credentials, one Name and Value per row (+ New credential, for example Email, Password, PIN). It is saved apart from the submission
- A free app that needs sign-in, with `runFullTrust` and a test account under Credentials, passed certification and was live in the Store a few hours after submitting (2026-12-21)
- The price list has fixed tiers. For another price, create a market group with one market, pick "Free-form price" and type it in the format of that currency (`49.000` for VND, `49000` is refused)
- Age rating: answer for text too. Questions that only mention alcohol, drugs or blood count as "Reference", and still gave IARC 3+
- A paid app shows "update your tax and payout information" until both profiles are filled in (Account settings > Payout and tax profile assignment, up to 48 hours to check). The account owner does this. Creating the profiles is not enough: assign them to Microsoft Store there, for both the Sell and the AdsRevenue row, or Submit stays disabled. "Submit for certification" was still disabled right after the assignment and opened on a later check the same day, with the verification status still pending (2026-12-17)
- Screenshots: add one file, wait until it is uploaded, then the next. Several at once keep only one
- The reserved name must be free across the whole Store: a name reserved by someone else with no app published still blocks it (2026-12-21). Partner Center derives `Package/Identity/Name` from the reserved name (punctuation dropped), and the package's `display_name` must be that reserved name, which Windows then shows in Start and the taskbar
- Keywords: 7 at most, 40 characters each, 21 words in all; type one, press Enter, then the next. Short description: optional, about 270 characters
- Store screenshots without a Windows PC: draw the app's own widgets in a widget test at a desktop size (1366x768 at 2x is 2732x1536, inside the 3840x2160 limit) with made-up data and `debugDefaultTargetPlatformOverride = TargetPlatform.windows`, so key hints read Ctrl. Roboto lacks arrows: give a fallback font with them

### Sending an update (seen 2026-12-25)

- Application overview > Start update copies the live submission into a draft. "Submit for certification" then sits where "Start update" was, so never click there twice
- Upload the new package on Packages: the older one is struck out by itself, and Save removes it from the draft. The `runFullTrust` warning shows again; the reason given earlier stays, and Submit was not blocked
- Each screenshot has its own file input: uploading to it replaces that picture in place and keeps the order
- Additional Testing Information is not part of the draft: change it when the steps in the app change, then "Save description"
- From a browser agent with a 10 MB upload limit: split the package, load the parts through a file input of your own, join them in the page, check the SHA-256, then set the joined `File` on `input[name=fileuploader]` with a `DataTransfer` and a `change` event
