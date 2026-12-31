---
name: flutter-form-first-error
description: Scroll a long Flutter form to its first wrong field when Save is pressed, and make sure every field is really checked. Covers why a Form inside a lazy ListView skips fields that are scrolled away, validateGranularly with Scrollable.ensureVisible, picking the topmost field, and the test. Also how to ask before a half-filled form is left with back. Use when a Save button under a long form seems to do nothing, a form saves although a field above is empty, or back loses what the user typed.
---

# Scroll a form to its first error

Checked 2026-12-31 with Flutter 3.50.4 in widget tests and by hand on an Android phone. Not checked on iOS.

## Two causes of "Save does nothing"

1. The error shows on a field above the screen, and nothing scrolls there.
2. The fields sit in a `ListView`. It disposes children far off screen, so their `FormField` leaves the `Form` and `validate()` never asks it. The form can then pass with a required field empty.

## Fix

- Put the fields in a `SingleChildScrollView` with a `Column` (`crossAxisAlignment: CrossAxisAlignment.stretch` keeps the widths a `ListView` gives). A form is short enough to build whole.
- Use `FormState.validateGranularly()`: it returns the fields with an error. It is a set, so do not rely on its order: compare the positions and take the topmost one.

```dart
bool validateAndReveal(BuildContext context, GlobalKey<FormState> form) {
  final invalid = form.currentState!.validateGranularly();
  if (invalid.isEmpty) return true;
  double top(FormFieldState<Object?> field) =>
      (field.context.findRenderObject()! as RenderBox)
          .localToGlobal(Offset.zero)
          .dy;
  final first = invalid.reduce((a, b) => top(b) < top(a) ? b : a);
  // alignment 0.2: the label above the field shows too.
  Scrollable.ensureVisible(first.context, alignment: 0.2, duration: duration);
  return false;
}
```

Use a zero duration when `MediaQuery.disableAnimationsOf(context)` is true.

## Test

Leave the first field empty, scroll to the button, tap it, `pumpAndSettle`, then check that the error text is inside the screen (`tester.getRect`), not only found. The form must be taller than the 800x600 test screen, or the test passes without the fix.

## Ask before leaving with unsaved input

Checked 2026-12-31 with Flutter 3.50.4 and go_router, on an Android phone.

- `PopScope(canPop: !dirty)` covers the system back only. A header button that calls go_router's `context.pop()` leaves without asking, so it must run the same check first. After "Discard", the same `context.pop()` leaves although `canPop` is still false.
- Typing does not rebuild the screen: wrap `PopScope` in a `ListenableBuilder` over `Listenable.merge([controllers])`, or `canPop` stays stale.
- Dirty means different from the saved values, not only "not empty". Count dropdowns, switches and a picked image too. Ignore back while a save runs.
- Not verified: on iOS, `canPop: false` may turn off the edge swipe with no callback, so the swipe does nothing. Try it on a device.
