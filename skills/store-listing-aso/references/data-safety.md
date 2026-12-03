# Google Play Data safety and account deletion

Checked 2026-11-09 against Google's help pages [10787469](https://support.google.com/googleplay/android-developer/answer/10787469) (Data safety) and [13327111](https://support.google.com/googleplay/android-developer/answer/13327111) (account deletion). Answering the form is the user's call (see Approval points in SKILL.md): draft the answers, the user enters them.

## Fill the form from the code, not from memory

Build the answer table from what the app really sends off the device: auth provider fields (email, name and avatar from a social sign-in), device rows, push tokens, uploaded content, server logs, and every SDK in the dependency file (analytics, crash reporting, ads, push). Keep it in line with the privacy policy page and, for apps also on iOS, the app's `PrivacyInfo.xcprivacy`.

## Collected vs shared

- **Collected** means sent off the device. Data that stays on the device is not declared.
- **Service providers are not "shared".** A backend, push service, email sender or host that processes data for the developer counts as not sharing ("an entity that processes user data on behalf of the developer and based on the developer's instructions"). It is still **collected**.
- **End-to-end encrypted content is exempt from "collected"**: "User data that is sent off device, but that is unreadable by you or anyone other than the sender and recipient", and "only sender and recipient may have necessary keys". An app that encrypts user content with a key the server never sees (for example derived from a user PIN) does not have to declare that content. Its metadata (ids, times, sizes) and the account data are still declared. Declaring the content anyway is allowed, only stricter than needed.
- Pseudonymous ids (user id, device id, push token, Firebase installation id) must be declared: Personal info > User IDs, and Device or other IDs.
- A name from a social sign-in that the backend stores (for example in the auth user's metadata) is Personal info > Name, optional.
- A crash reporter (Crashlytics, Sentry) is App info and performance > Crash logs, plus Diagnostics for the device model and OS it attaches, and Device or other IDs for its install id. Purpose Analytics. Data processed only on the device (camera frames for a QR scan, a keyboard) is not collected. (Mapping decided 2026-11-10 from the field names, not checked against a provider's own Data safety page.)

## Ads SDK (AdMob)

Used on 2026-12-03 for an app with the Google Mobile Ads SDK and the `AD_ID` permission, from Google's own AdMob data disclosure page (read the page again before relying on it). Not yet reviewed by Google at the time of writing.

- Ads: "Yes, my app contains ads". Advertising ID: Yes.
- Collected and shared by the SDK: Location > Approximate location (derived from the IP address), App activity > App interactions, App info and performance > Diagnostics, Device or other IDs.
- Purposes for those types: Advertising or marketing, Analytics, Fraud prevention, security and compliance.
- Unlike a backend or a crash reporter that works for the developer, the ads SDK's data counts as shared.
- The privacy policy needs an Ads section naming AdMob and the consent form.

## Delete account URL

Required for any app that lets users create an account (except permanently private and enterprise apps). Entered in Play Console, Policy and programs, App content, Data safety, in the data deletion step.

The URL must open a working web page that:
- names the app or the developer;
- shows the way to request deletion prominently, without sending the user back to the app (a support email or a form both count as pathways);
- says which data is deleted, which is kept, and for how long.

A static page is enough: the steps in the app, plus "email `email@example.com` from the account's address" for users without the app. An email request is then handled by hand in the backend. A web form that signs in and deletes is optional extra work.

Template sections: In the app (numbered steps with the real Settings labels from the code), Without the app (mailto with a prefilled subject, a time frame such as 30 days), What is deleted, What is kept (backups or files that expire later, request logs, local data on the device), and a link to the privacy policy. Link the page from the home page and the privacy policy.

## Delete data URL (optional)

A second, optional field for deleting some or all data while keeping the account. An anchor on the same page (`/delete-account#data`) listing the in-app ways (delete one item, remove a device, clear history, automatic expiry) works. Not verified: the exact Console field label and whether a reviewer checks it; the help page does not name it.

## Deletion answer and badges

- "Do you provide a way for users to request that their data is deleted?": Yes when the in-app delete or the web page exists. Saying No while the app has Delete Account is a wrong declaration (see listing-audit.md).
- Not verified: a badge for apps that delete or anonymize data within 90 days on their own (seen only in a summary of the help page).
