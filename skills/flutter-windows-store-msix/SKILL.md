---
name: flutter-windows-store-msix
description: Package a Flutter Windows app as MSIX for the Microsoft Store with the msix package on GitHub Actions, and test the unsigned package there by installing it. Use when putting a Flutter app on the Microsoft Store, when a store MSIX must be tried before Partner Center signs it, or when the data of a packaged app is not where it was expected. Excludes the zip without an installer (flutter-windows-release-folder).
---

# Flutter MSIX for the Microsoft Store

Verified 2026-12-16 with `msix` 3.18.0, Flutter 3.50.1, runner `windows-2022`. Not verified yet: an upload to Partner Center.

## Packaging

- `msix` is a dev dependency, configured under `msix_config:` in `pubspec.yaml`. With `build_windows: false` it packs the build already in `runner\Release`
- `dart run msix:create --store --identity-name ... --publisher "CN=..." --publisher-display-name ...`. All three are required with `--store` and come from Partner Center > Product > Product identity. They are not secrets: keep them as repository variables, with test values as fallback so CI packages before the store account exists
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
