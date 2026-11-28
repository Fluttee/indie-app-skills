---
name: flutter-android-process-text
description: Android text selection menu item (PROCESS_TEXT) for a Flutter app, and using it inside the app itself to teach users, e.g. an onboarding practice step. Use when adding "Send to <app>" to the menu that shows when text is selected in other apps, or when planning a tutorial that asks the user to try that item.
---

# Android PROCESS_TEXT item in a Flutter app

Android lets an app add an item to the floating menu that shows when text is selected in any app (Copy, Share, ⋮ and more). It is an activity with an intent filter for `android.intent.action.PROCESS_TEXT`, label from `android:label`.

```xml
<activity
    android:name=".<ProcessTextActivity>"
    android:label="@string/<process_text_label>"
    android:exported="true"
    android:theme="@style/<TranslucentTheme>">
  <intent-filter>
    <action android:name="android.intent.action.PROCESS_TEXT" />
    <category android:name="android.intent.category.DEFAULT" />
    <data android:mimeType="text/plain" />
  </intent-filter>
</activity>
```

The selected text arrives as `intent.getCharSequenceExtra(Intent.EXTRA_PROCESS_TEXT)`; `EXTRA_PROCESS_TEXT_READONLY` says whether the app may replace it.

## The app's own text shows its own item (verified)

Checked 2026-11-28, Flutter 3.50.1, Samsung Galaxy A22 (One UI): a `SelectableText` inside the same Flutter app shows the app's own PROCESS_TEXT item in its selection menu (on Samsung under ⋮, as the menu overflows). Flutter's default text menu lists the system's PROCESS_TEXT activities and does not filter out the host app (the engine side is believed to be its Android `ProcessTextPlugin`; not re-read in source).

So a tutorial can run the real gesture inside the app: show a `SelectableText` sample, ask the user to hold it, tap ⋮, then the app's item, and tick the step when the send lands (for example, watch the history for an item created after the step opened). No need to send the user to another app and hope they come back.

- A long press selects one word, not the line (same phone and date). Most users send that word. Count a send whose text is any part of the sample (two characters at least, so a stray letter does not count; two also covers a word in Chinese or Japanese), not only the exact sample.
- Coming back from the item's activity can turn the status bar icons light on a page with no app bar. See `flutter-android-navigation-bar`, Pitfalls.

Not verified: other OEM skins and Android versions, and the order of items. The item may sit under ⋮ or show directly, depending on room.

## Texts

- The menu label is the activity's Android string, not a Flutter l10n string. When the tutorial names the item, keep the Flutter text equal to the Android string per language (`res/values-<lang>/strings.xml`); note Indonesian is `values-in` on Android but `id` in Flutter.

## iOS has no equivalent

iOS lets an app change only its own text menu: no item in other apps' menus. The closest is the share extension (Share, then the app). Not verified yet: whether iOS lists an app's own share extension in a share sheet opened from that same app.
