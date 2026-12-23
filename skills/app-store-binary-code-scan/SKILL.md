---
name: app-store-binary-code-scan
description: Remove and prove the absence of payment, checkout, storefront or loyalty code in an iOS or Android binary when App Review rejects an app for code it found in the binary rather than on a screen (Guideline 2.5.19, "payment checkout code", "storefront components"). Covers what a Flutter release binary exposes to `strings`, why obfuscation is not a fix, what keeps dead code compiled in, and how to scan an IPA or AAB before sending it back. Use for a WebView or lite edition built from a commerce codebase, or when a customer finds commerce strings in their IPA.
---

# App Review and code in the binary

Checked Dec 2026 on a Flutter app built from a shared commerce codebase (Flutter 3.x, Xcode 26). The removal steps and the scan are verified. Whether the cleaned build passes review was **not verified yet** when this was written.

## What the rejection looks like

App Review rejected a WebView app for "payment collection outside of in-app purchase", then explained it judged **code in the submitted binary, not a screen**. It listed payment checkout code, payment interface screens, and loyalty and storefront components. It asked to remove the functionality and all code related to it, and said the developer is responsible for third-party SDK and library code too. The rejection came with an Extended Review warning, so each extra round costs a lot.

## Do not obfuscate

Guideline 2.5.19 counts obfuscation as a way to hide features. Turning on `--obfuscate` to make the strings unreadable makes the case worse. Ship the release build unobfuscated, so App Review (and the customer) can see that the code is gone.

## What a Flutter release binary shows

Without obfuscation, the Dart AOT snapshot (`App.framework/App` on iOS, `lib/arm64-v8a/libapp.so` in the AAB) keeps:

- Every compiled library URI: `package:<app>/screens/<name>/<file>.dart`. `strings -a App | grep -o 'package:[^ ]*\.dart' | sort -u` lists what is really compiled in. It is the best map of what is left.
- Every key and value of config written as a Dart map literal (an `env.dart` style map). Config for features the app never uses still ends up in the binary.
- Every translation string. Generated `intl` message tables keep every ARB key, used or not.
- String constants, enum names, class names and log messages from reachable code.
- Icon name maps (a `Map<String, IconData>` so config can name any icon) carry words like `loyalty`, `storefront` or `payment`. These are names, not features, but a reviewer's grep finds them.

## What keeps dead code compiled

Tree shaking drops code only when nothing reachable refers to it. Code stays in when:

- A route table, a layout `switch`, a provider list, a dependency injection registry or a plugin registry names the class. Remove the entry points first, then delete the files.
- A third-party package is a dependency and some hook calls it, even behind a config flag that is off. Check the `package:<name>/` list for packages with commerce screens. One coupon package was found only after a cloud build.
- A sample or debug line names the feature, for example a log line in a deep link handler.
- An unused translation key or config key is still in the source.

## Removal order

1. Remove the entry points: routes, layout cases, tabs, deep link handlers, providers, service methods.
2. Delete the screens, widgets, models and packages they reached. Replace hooks other code calls with empty stubs, so callers keep compiling.
3. Remove the config keys and their defaults, then prune the translation keys no code uses and regenerate.
4. Drop assets with commerce names from the bundle (empty cart, coupon, order images, sample store configs).
5. If the build server writes config for the app, strip those keys there too. Removing the reader does not remove the keys.

## Scan before anyone rebuilds

A cloud or CI build is slow, and every extra round costs the owner time. Before asking for one:

1. Build release locally **with the customer's real config** (`flutter build ios --release --no-codesign`, `flutter build appbundle --release`).
2. Run a scan script that fails on: payment SDK names and classes, the exact strings App Review or the customer named, removed library paths, and third-party library paths with commerce words (`coupon|cart|checkout|payment|wallet|loyalty`).
3. Also grep the plain words by hand (`coupon`, `wallet`, `checkout`, `loyalty`, `storefront`, `payment`) and explain each remaining hit. The customer greps the same words.
4. Only then ask for the cloud build, and scan the delivered IPA the same way. Put `Payload/*.app` from the IPA where the script expects the build output, or point the script at it.

Words that stay on their own and are not features: Material icon names, Firebase Analytics and Facebook SDK purchase logging (`in_app_purchase`, `APMInAppPurchase`), WebKit settings such as `applePayAPIEnabled` in a WebView plugin. Say so in the reply instead of chasing them.

## Reply to the reviewer or customer

List what was removed (screens, packages, config keys, strings), state that obfuscation is off, give the scan result and explain every word that still shows. Ask the customer to check the IPA before resubmitting, and add a short App Review note: the app is a WebView client, payment and storefront code including third-party code was removed, obfuscation is off.
