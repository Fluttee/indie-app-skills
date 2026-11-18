---
name: ios-export-compliance
description: Set the iOS export compliance keys so an App Store Connect upload passes. Covers ITMS-90592 "Invalid Export Compliance Code" (ITSAppUsesNonExemptEncryption true without ITSEncryptionExportComplianceCode), when Apple gives a compliance code and when it does not, the App Encryption Documentation form, the per-build "Missing Compliance" answers in TestFlight, and France. Use when an app encrypts data itself (AES in Dart, JS or a bundled library) and an upload fails or TestFlight shows Missing Compliance.
---

# iOS export compliance

Checked 2026-11-18 on a new App Store Connect app record, uploading from Xcode Organizer. The app encrypts user data with AES-256-GCM in its own code (not Apple's CryptoKit or CommonCrypto).

## The three settings of `ITSAppUsesNonExemptEncryption`

| `Info.plist` | What happens at upload |
|---|---|
| `true`, no `ITSEncryptionExportComplianceCode` | Upload refused: ITMS-90592 "Invalid Export Compliance Code. The export compliance key value [] in the app's Info.plist doesn't match..." (seen 2026-11-18) |
| `true` with the code Apple gave | Passes, no questions per build |
| Key absent | Passes. Each build shows "Missing Compliance" in TestFlight until the questions are answered |
| `false` | Passes, no questions. Only true when the app has no encryption beyond Apple's OS, HTTPS or the exemptions: a false answer for an app with its own AES is a wrong declaration |

## Where the code comes from

App Store Connect, the app, General, App Information, App Encryption Documentation, "+". Three steps:

1. App Purpose (300 characters): what the app does and what it encrypts, with which algorithm
2. "Select which encryption algorithms does your app implement": proprietary, or "Standard encryption algorithms instead of, or in addition to, using or accessing the encryption within Apple's operating system"
3. "Is your app going to be available for distribution in France?"

With standard algorithms and France **No**, nothing is uploaded and **no code is given** (checked 2026-11-18: the section still showed only Upload). So such an app cannot use `true`: remove the key and answer per build.

With France Yes, Apple asks for the French declaration (ANSSI). Once approved, the code goes in `ITSEncryptionExportComplianceCode` with the key `true` (from Apple's help; **not verified**).

## Per build

TestFlight, the build, Missing Compliance: the same two answers (standard algorithms, France No). Internal testers can install once it is answered.

Before the App Store release with France No: take France out of Pricing and Availability, or file the ANSSI declaration.

## Other platforms

A macOS build signed with Developer ID and handed out as a zip does not go through App Store Connect: the key there changes nothing.

## Sources

- Apple, "Export compliance documentation for encryption": https://developer.apple.com/help/app-store-connect/reference/export-compliance-documentation-for-encryption
- Apple, "Complying with encryption export regulations": https://developer.apple.com/documentation/security/complying-with-encryption-export-regulations
- Apple forum, ITMS-90592: https://developer.apple.com/forums/thread/724842
