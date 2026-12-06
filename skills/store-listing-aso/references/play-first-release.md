# First Play release: closed test and App content

Checked 2026-11-10 against Play help pages. The Apply for production form was walked through in the Console on 2026-12-05; the rest is from help pages unless a line says otherwise.

## Closed test before production (new personal accounts)

- A personal developer account created after November 13, 2023 cannot publish to production until a closed test had at least 12 testers opted in for 14 days in a row. Organization accounts are exempt. (The 12 and 14 checked 2026-11-10; the cut-off date and the exemption from memory, not rechecked.)
- The 14 days count only while 12 or more stay opted in: invite a few extra, ask testers not to leave early.
- Then Dashboard, "Apply for production", with a questionnaire: how testers were recruited, what they tested, what changed from their feedback. Keep notes during the test.
- Apply for production form, walked through for a real app on 2026-12-05 (result not known yet):
  - The button turns active once the Dashboard checklist shows 3 ticks (a closed release published, 12 testers opted in, 14 days with 12). "Show test tracks" on the Dashboard shows the opted-in count ("Active · N testers · 1 track").
  - A dialog with 3 parts, Next between them, **Apply** at the end. Every text box takes at most 300 characters (a counter shows it), so write answers ahead and count. Next stays blocked until the part is filled.
  - Part 1 "About your closed test": how you recruited testers (text, it names friends and family and paid testing providers as examples); "How easy was it to recruit testers" (Very difficult, Difficult, Neither difficult or easy, Easy, Very easy); engagement (did testers use all features, did usage match a real user); a feedback summary and how it was collected.
  - Part 2 "About your app": intended audience; how the app gives users value; expected installs in the first year (0 - 10K, 10K - 100K, 100K - 1M, 1M+, I don't know).
  - Part 3 "Your production readiness": what changed from what the test taught; how you decided the app is ready.
  - No policy or export declaration was asked on Apply. The Dashboard then reads "We have your application for production access", review "usually takes 7 days or less", the result goes to the account owner by email.
  - Result for that app: granted about 29 hours after Apply (email "Congratulations! Your app has been granted Google Play production access"), although most testers had stopped opening the app the day before applying. One case, not a rule.
  - After approval the Dashboard lists the next tasks (select countries and regions, create a release, preview and confirm, send for review, publish) and notes that open testing is now available. Production > Countries / regions starts empty: the closed test's countries are not copied, so add them before the first production release (seen 2026-12-07).
  - Good inputs: the opted-in count, monthly active devices from the app list on Play Console Home, the builds uploaded during the test with what each fixed, and a dated log of tester feedback and the fix for each. Android vitals reads "Data unavailable" with few users, so do not claim a crash rate from it.
- App updates during the test (one app, 2026-12-05): 11 builds uploaded over the test and the 14 days still completed, so an update did not reset the count there. Google's help page does not say this; one case, not a rule.
- Testers join with the Google account they use on Play (an email list or a Google Group), through the opt-in link; the app then installs and updates from Play. A tester guide should cover the opt-in link, leaving, first run and how to send feedback.
- The first upload can be versionCode 1; every later upload needs a higher one.
- Google Group testers (checked 2026-12-04 against the Directory API docs): a personal `name@googlegroups.com` group has no API, so a service cannot create it, add members or check membership. Only Workspace or Cloud Identity groups have the Admin SDK (`members.insert`, `members.hasMember`), and Play's help names Workspace groups "on the same domain as the developer account" (a Gmail developer using another domain's group is not verified). For a personal group, membership is checked by hand: the owner opens `https://groups.google.com/g/<name>/members`; a tester opens `https://groups.google.com/g/<name>`, where a Join group button means not joined yet. A tester who installs from Play has both joined and opted in.
- One shared group for many apps has been banned by Google as spam on tester-exchange platforms: one group per app.

## App content forms to expect

- Privacy policy URL, App access (test account and steps when everything is behind sign-in), Ads, Content rating, Target audience, Data safety ([data-safety.md](data-safety.md)).
- Foreground service permissions: apps targeting Android 14+ declare each foreground service type they use, with a description and a video link per feature showing how the user triggers it (help page [13392821](https://support.google.com/googleplay/android-developer/answer/13392821)). `specialUse` needs the declaration and `PROPERTY_SPECIAL_USE_FGS_SUBTYPE` in the manifest. Checked Nov 2026:
  - The form lists only the `FOREGROUND_SERVICE_*` permissions in the bundle: `shortService` (no permission) is not asked.
  - The release review blocks Save with "You must let us know whether your app uses any Foreground Service permissions". Open the form from that error's **Go to declaration** link: its URL carries `releaseId` and `trackId`. App content > Foreground service permissions opened directly listed nothing for a first release, since no saved release had the bundle yet.
  - For `specialUse` the only task is **Other**, then a video link and a description of "why the task must start immediately and cannot be paused or restarted": say what the user turned on, why it must start right away, what happens if the system stops it, and why no other type fits.
  - The video link took a Google Drive file shared to anyone with the link (saved without error; review result not known yet). Unlisted YouTube is the safe default; a private or sign-in link can get the app rejected.
  - Record on a device with `adb shell screenrecord --time-limit 120 /sdcard/<name>.mp4` while driving it with `adb shell input tap` and `cmd statusbar expand-notifications`. Clear media and personal notifications first, and run the overlay over a neutral app, not a home screen with a location widget.
- Check the merged release manifest (`build/app/intermediates/merged_manifests/release/`) and `build/app/outputs/logs/manifest-merger-release-report.txt` for permissions plugins add (camera from a QR scanner, biometric from `androidx.biometric`), so the declarations match the real APK.
