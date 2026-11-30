# Native text in the app's language

The text Android and iOS show for the app outside Flutter: notifications, home screen widgets, a keyboard extension, shortcuts, permission prompts, toasts.

## Android

Checked 2026-11-09 on a Samsung phone with Android 13, Kotlin, AGP 8.x.

### Strings and the per-app language

- Put `res/values-<code>/strings.xml` for each language. Indonesian is `values-in`, Chinese Simplified `values-zh` (or `values-b+zh+Hans`).
- Generate the per-app language list with `android { androidResources { generateLocaleConfig = true } }` and `res/resources.properties` holding `unqualifiedResLocale=en-US`. Then Settings > Apps > Language lists the app (Android 13+).
- With an app bundle on Google Play, turn language splits off (`bundle { language { enableSplit = false } }`): Play installs the device's languages only, so another app language falls back to the default strings. Lint flags it as `AppBundleLocaleChanges` (seen 2026-11-09, AGP with Gradle 9.3). The other way is Play Core's on-demand language download. An APK has every language
- Keep the in-app Language setting and Android's per-app language in step through a small method channel. Set it with `LocaleManager.applicationLocales = LocaleList.forLanguageTags(code)`, or `LocaleList.getEmptyLocaleList()` for System. Read it back on start, so a change made in Settings shows in the app.
- Read the language with `locales[0].toLanguageTag().substringBefore('-')`, not `Locale.language`, which says `in` for Indonesian.
- AndroidX `AppCompatDelegate.setApplicationLocales` does the same but needs an AppCompat activity. A plain `FlutterActivity` app can call `LocaleManager` directly behind an SDK 33 check.
- Upgrade path: an app that saved a language before it synced it has no per-app language yet. Keep a "set once" flag, so "none set" means System only after the app wrote it.

### What follows the per-app language (verified on the device)

| Context | Language |
|---|---|
| Activity | per-app language |
| Application, Service, `Locale.getDefault()` after a **fresh process start** | **system** language |
| Any context **after a change while running** | per-app language (`onConfigurationChanged` fires) |
| `InputMethodService` (keyboard) | always the **system** language |
| Widget `RemoteViews` layout `@string/...` | **system** (the launcher resolves them) |
| Widget text set from code | the context you call `getString` on |
| Widget picker description (`android:description`) | system, cannot be changed |

The fix is a localized context built from `LocaleManager`:

```kotlin
fun localized(context: Context): Context {
    if (Build.VERSION.SDK_INT < 33) return context
    val locales = context.getSystemService(LocaleManager::class.java)
        .applicationLocales.takeUnless { it.isEmpty } ?: return context
    val config = context.resources.configuration
    if (config.locales[0] == locales[0]) return context
    return context.createConfigurationContext(Configuration(config).apply { setLocales(locales) })
}
```

- Use it for notification text, channel names, toasts, a bubble or overlay view, shortcuts and widget text.
- Take it once per notification build: each call is a binder call plus a new context.
- `applicationContext.resources.configuration` is **not** the app's language in a service. On the device it showed the system list while `LocaleManager` had the app's.

### Keyboard (InputMethodService)

- Inflate the view with `LayoutInflater.from(ui)`, where `ui` is `ContextThemeWrapper(this, android.R.style.Theme_DeviceDefault_InputMethod)` with `applyOverrideConfiguration(Configuration(config).apply { setLocales(locales) })`. A plain `createConfigurationContext` loses the IME theme.
- Pass the same `ui` to `getString`, `Formatter` and `DateUtils`, or digits and dates come out in the system language next to translated labels.
- Set `view.layoutDirection = ui.resources.configuration.layoutDirection`: the IME window is in the system's direction.
- In `onStartInputView`, rebuild the view (`setInputView(onCreateInputView())`) when its locale differs from the current one.

### Widgets

- Give each layout label an id and set it from code with the localized context. Do not rely on `@string` in the layout.
- For right-to-left, call `setInt(rootId, "setLayoutDirection", localized.resources.configuration.layoutDirection)` (verified on Android 13). Guard it with SDK 33: below that, nothing differs.

### Redraw on a change

- `Application.onConfigurationChanged` fires on a per-app language change while the process runs. There, redraw the widgets, update the dynamic shortcuts, and rename the existing notification channels (`createNotificationChannel` with the same id changes only the name).
- The language can change while no process runs (Settings > Apps > Language). Save the last language the native text was made in, compare it in `Application.onCreate` too, and redraw when it differs.
- Compare the effective language (per-app, else system), not the configuration. On a fresh start the configuration is already the system's, so a switch back to System looks like no change.

### Right-to-left

- Without `android:supportsRtl="true"` on `<application>`, native views never mirror, whatever the language.
- With it, check every `Gravity.START` used as a coordinate origin. An overlay window placed with `x` from the left needs `Gravity.LEFT`.

Not verified: `DateUtils` times show Latin "AM/PM" in Arabic.

## iOS

Checked 2026-11-09 with Xcode 27.1 and a simulator build. Not yet checked on screen in another language.

- Native text follows the iOS language, or the per-app one in Settings > App > Language. It does not follow the language picked inside a Flutter app. There is no API to set it, so do not try.
- Add `CFBundleLocalizations` (the language list) to the main app's `Info.plist`, and the languages to `knownRegions` in the project. Then Settings offers a language for the app.
- Swift: `String(localized: "...")`. For helpers, take `String.LocalizationValue`, or `LocalizedStringKey` for SwiftUI views. `Text(someString)` with a `String` variable is **not** looked up. Use `Text(verbatim:)` for brand names and separators.
- Interpolation becomes the key format: `"Image · \(size)"` is the key `Image · %@`, and an `Int` gives `%lld`.
- `String(localized:)` reads `Bundle.main`, which in an extension is the extension's bundle. Add the string catalog (`Localizable.xcstrings`) to the Resources phase of **every** target that looks up strings: the app, each extension, and a test target that compiles shared code.
- Permission prompts: `InfoPlist.xcstrings` in the app target, keyed by the `Info.plist` key.
- Or the older `<lang>.lproj/InfoPlist.strings` (`"NSUserTrackingUsageDescription" = "...";`), only for the languages that differ from `Info.plist`: a missing key falls back to it. Checked 2026-11-30, Xcode 26, a Flutter template project:
  - It needs a `PBXVariantGroup` named `InfoPlist.strings` holding a `PBXFileReference` per language (`name = vi; path = vi.lproj/InfoPlist.strings; lastKnownFileType = text.plist.strings`), the group in the `Runner` group, one `PBXBuildFile` in the app's Resources phase, and the language in `knownRegions`. Check with `plutil -lint` on `project.pbxproj` and `plutil -p Runner.app/<lang>.lproj/InfoPlist.strings` in the build.
  - The `xcodeproj` Ruby gem (1.28.1) adds it correctly but also reorders unrelated entries of a Flutter project (the Swift package product moved inside the target and the project). Adding the five entries by hand keeps the diff small.
  - A rename script that changes the display name must change it in these files too.
  - Not seen yet: the ATT prompt itself in the other language.
- App Intents phrases: `AppShortcuts.xcstrings` builds only when the deployment target is iOS 17 or later. Below that the build fails ("only supported for iOS 17.0 and above"). Use `<lang>.lproj/AppShortcuts.strings` in a variant group instead, and keep `${applicationName}` in each phrase.
- An older project (`objectVersion` 60, no synchronized folders) needs a `PBXFileReference` (`lastKnownFileType = text.json.xcstrings`), one `PBXBuildFile` per target, and entries in each target's Resources phase. Check the built `.app` and each `.appex` for the `<lang>.lproj` folders.
- Text a Swift intent shows from a Flutter background engine is already translated on the Dart side: pass it through as is.
- Tests that assert English text pass only on an English simulator.
