---
name: android-copy-confirmation
description: Android 13 (API 33) and later show their own confirmation each time an app copies to the clipboard, so an app's own "Copied" toast or SnackBar says it twice. Skip the app's success message there and keep it on older Android and other platforms; keep failure messages everywhere. Use when users or testers see "Copied" twice, when adding a copy button, or when deciding where a copy should be confirmed.
---

# Android 13+ confirms copies itself

Checked 2026-11-26 with Flutter 3.50.1 and `device_info_plus` on a Samsung phone with Android 13 (One UI).

## What the system does

- Android docs ("Copy and paste", the visual confirmation section): from Android 13 the system shows a standard confirmation when content is copied, and apps should confirm a copy themselves only on Android 12L (API 32) and lower.
- Stock Android shows a preview in the corner. Samsung One UI shows a short "copied" toast instead. Either way the user already gets a confirmation.

## The rule

- Success: show the app's "Copied" message only when the system does not. On Android read `sdkInt` once at start and skip the message when it is 33 or more.
- Failure: always show the app's message. The system says nothing when the copy fails.
- iOS, macOS, Windows, Linux and the web show nothing on copy: keep the app's message there.

```dart
// Read once at start; false (the app says it) until read or when unknown.
bool systemShowsCopyNotice = false;

Future<void> readSystemCopyNotice() async {
  if (kIsWeb || defaultTargetPlatform != TargetPlatform.android) return;
  try {
    final info = await DeviceInfoPlugin().androidInfo;
    systemShowsCopyNotice = info.version.sdkInt >= 33;
  } on Object {
    // Unknown: the app says it, twice at worst.
  }
}

void showCopiedMessage(ScaffoldMessengerState messenger, String message) {
  if (!systemShowsCopyNotice) {
    messenger.showSnackBar(SnackBar(content: Text(message)));
  }
}
```

- Make the flag settable in tests (`@visibleForTesting`) and test both values.
- A message that says more than "copied" (for example "Copied, will clear in 60 s") still has a reason to show. Only drop the plain success message.

## Not verified

- Whether every OEM skin on Android 13+ shows a confirmation. Checked only on stock behavior from the docs and on Samsung One UI.
- Copies made in the background (a notification action, a widget): the system confirmation was not checked for those.
