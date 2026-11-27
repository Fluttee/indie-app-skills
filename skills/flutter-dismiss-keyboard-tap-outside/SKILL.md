---
name: flutter-dismiss-keyboard-tap-outside
description: Hide the soft keyboard in a Flutter app on Android and iOS when the user touches anywhere outside the focused text field, for every field in the app at once. Covers why Flutter keeps the keyboard up on a phone (the default tap-outside action unfocuses only for a mouse, a stylus, on the web or on the desktop), overriding EditableTextTapOutsideIntent once at the app root, what still counts as inside the field (suffix button, toolbar, handles, TextFieldTapRegion), how one field opts out, and a widget test that proves it. Use when a phone keyboard cannot be closed after tapping a field, a number pad or multi-line field has no done key, or someone proposes a GestureDetector or a package around every screen to unfocus.
---

# Hide the keyboard on a touch outside the field

Checked on Flutter 3.50.0 stable (2026-11-18): the framework source, and widget tests with `TargetPlatform.android` and `TargetPlatform.iOS`. Checked by hand on an Android phone (2026-11-28): `adb shell dumpsys input_method | grep mInputShown` goes from `true` to `false` after a tap outside a multi-line field. Not yet checked by hand on iOS.

## Why the keyboard stays up

A focused `EditableText` sits in a `TextFieldTapRegion`. A pointer down outside that region calls the field's `onTapOutside`, or, when that is null, invokes `EditableTextTapOutsideIntent`. The default action (`_EditableTextTapOutsideAction` in `widgets/editable_text.dart`) does:

| Platform | Touch | Mouse, stylus |
|---|---|---|
| Android, iOS, Fuchsia (app) | nothing | unfocus |
| Android, iOS (web) | unfocus | unfocus |
| macOS, Windows, Linux | unfocus | unfocus |

So on a phone a tap outside keeps the focus and the keyboard. A number pad and a multi-line field have no key that closes it, so the user is stuck until they leave the screen.

## The fix: override the intent once at the root

The action is registered as overridable, so an `Actions` widget above every route replaces it for all fields:

```dart
Widget withKeyboardDismiss(Widget child) =>
    Actions(actions: _actions, child: child);

final Map<Type, Action<Intent>> _actions = {
  EditableTextTapOutsideIntent: _UnfocusOnTapOutside(),
};

class _UnfocusOnTapOutside
    extends ContextAction<EditableTextTapOutsideIntent> {
  @override
  void invoke(EditableTextTapOutsideIntent intent, [BuildContext? context]) {
    intent.focusNode.unfocus();
  }
}
```

Put it in `MaterialApp.builder` (or `CupertinoApp.builder`, `WidgetsApp.builder`), so it wraps the `Navigator` and covers every page, dialog and bottom sheet:

```dart
MaterialApp(
  builder: (context, child) =>
      withKeyboardDismiss(child ?? const SizedBox.shrink()),
  ...
)
```

If the app has more than one root (a splash app, an error app, a second engine window), wrap each one. The desktop and web behavior does not change, because they already unfocus.

## What still keeps the keyboard

- **The field and its parts:** a tap on the field, its prefix or suffix button, the selection toolbar or the handles is inside the region, so the focus stays. Tested with a suffix `IconButton`.
- **Your own controls:** to keep focus when a button sits next to the field (a spinner, a format bar), wrap it in `TextFieldTapRegion`. From the framework docs.
  - **A chat send button needs this.** Without it, every Send closes the keyboard and the user has to tap the field again for the next message. Wrap only Send; an image button that opens a picker can let the keyboard go. Tested: Send fires and the focus stays, a tap outside still drops it.
- **Opting out:** a field with its own `onTapOutside` never reaches the intent. `onTapOutside: (_) {}` keeps the keyboard up for that field, for example a search box over a list. Tested.

## Behavior to expect

- It fires on pointer **down**, so starting a scroll outside the field also hides the keyboard. That matches most native apps. A screen that must keep it while scrolling uses the opt-out above.
- A tap on a normal button outside the field (Save, Log in) hides the keyboard and still presses the button: the tap region does not take part in the gesture arena. Not shown in a test.
- The focus goes to the nearest scope, not to another field.

## Test it

```dart
for (final platform in [TargetPlatform.android, TargetPlatform.iOS]) {
  testWidgets('a touch outside hides the keyboard on $platform', (tester) async {
    debugDefaultTargetPlatformOverride = platform;
    try {
      final focus = FocusNode();
      addTearDown(focus.dispose);
      await tester.pumpWidget(MaterialApp(
        builder: (context, child) => withKeyboardDismiss(child!),
        home: Scaffold(
          body: Column(children: [
            TextField(key: const ValueKey('field'), focusNode: focus),
            const SizedBox(
              key: ValueKey('outside'),
              width: double.infinity,
              height: 200,
              // An empty SizedBox is not hit: tap() warns that it missed.
              child: ColoredBox(color: Colors.transparent),
            ),
          ]),
        ),
      ));
      await tester.tap(find.byKey(const ValueKey('field')));
      await tester.pump();
      expect(focus.hasFocus, isTrue);
      await tester.tap(find.byKey(const ValueKey('outside')));
      await tester.pump();
      expect(focus.hasFocus, isFalse);
    } finally {
      debugDefaultTargetPlatformOverride = null; // or the test framework fails
    }
  });
}
```

Add a case for the suffix button (focus stays) and one for a field with `onTapOutside: (_) {}` (focus stays).

If the test imports a package that re-exports Material (instead of `package:flutter/material.dart`), `debugDefaultTargetPlatformOverride` may not be visible (it lives in `package:flutter/foundation.dart`). Pass `variant: TargetPlatformVariant({TargetPlatform.android, TargetPlatform.iOS})` to `testWidgets` instead: it runs the test once per platform and resets the override itself, so no `try`/`finally`.

## Options not taken

- **`GestureDetector(onTap: unfocus)` around each screen or the app:** it joins the gesture arena, so a tap that a child button or list item wins never reaches it, and empty areas need `HitTestBehavior.opaque`. Not tested here.
- **A package such as `keyboard_dismisser`:** a `GestureDetector` wrapper with the same limits, plus a dependency, for what one `Actions` entry does.
- **`onTapOutside: (_) => FocusScope.of(context).unfocus()` on every field:** works, but each new field has to remember it. Keep it for the fields that need something different.
- **`keyboardDismissBehavior: ScrollViewKeyboardDismissBehavior.onDrag` on lists:** hides the keyboard only on a drag in that list, not on a tap. It can sit on top of the root fix.
