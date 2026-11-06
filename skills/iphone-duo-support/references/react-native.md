# React Native and Expo recipes

Names (`useWindowRoom`, `SideInsets`) are placeholders. Use the project's own.

## Window and insets

```tsx
import { useWindowDimensions } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';

/// The width a screen can lay content in: the window minus the side insets.
/// The iPhone Duo has an 84 pt system column on one side, so never use the
/// window width alone, and never `left * 2`.
export function useWindowRoom() {
  const { width, height } = useWindowDimensions();
  const insets = useSafeAreaInsets();
  return {
    width: width - insets.left - insets.right,
    height,
    insets,
  };
}
```

- `useWindowDimensions` follows the window, so it is right on the inner screen. Do not use `Dimensions.get('screen')` for layout or locks.
- Wrap each screen's content in a view padded by the real side insets (`paddingLeft: insets.left`, `paddingRight: insets.right`) on the page background. Inside it, the side insets read as 0.
- A full-window `Modal` (side menu, gallery, dialog over the tab bar) draws outside that frame. Pad it again, and start a side menu panel after the column at its edge.
- A drawn tab bar keeps its surface across the window and its tabs out of the column. iOS's own tab bar (`NativeTabs`) moves into the column by itself.
- Size parts from the room they are laid in (`onLayout`, or the frame width), not from `useWindowDimensions().width`.
- Floating buttons and overlay controls (a FAB, onboarding Skip and Next) add the side inset at their edge: `end: spacing + (isRTL ? insets.left : insets.right)`. iOS's vertical tab capsule sits in the column, and a button there overlaps it.
- Edge-to-edge lists and bottom bars inside shared components often ignore the side insets. Check the components, not only the screens.

## Orientation

Expo apps set `orientation` in the app config (`portrait` locks the whole app). To keep phones in portrait and let the Duo and tablets rotate:

1. Set `orientation: "default"` so the native project lists every orientation.
2. Lock at runtime from the window with `expo-screen-orientation`:

```tsx
import * as ScreenOrientation from 'expo-screen-orientation';
import { useEffect, useRef } from 'react';
import { useWindowDimensions } from 'react-native';

const PHONE_RATIO = 1.7;
const TABLET_SHORTEST_SIDE = 600;

export function usePhonePortraitLock() {
  const { width, height } = useWindowDimensions();
  const last = useRef<boolean | null>(null);
  useEffect(() => {
    const shortest = Math.min(width, height);
    const longest = Math.max(width, height);
    const canRotate =
      shortest >= TABLET_SHORTEST_SIDE || longest / shortest < PHONE_RATIO;
    if (last.current === canRotate) return;
    last.current = canRotate;
    void ScreenOrientation.lockAsync(
      canRotate
        ? ScreenOrientation.OrientationLock.DEFAULT
        : ScreenOrientation.OrientationLock.PORTRAIT_UP,
    );
  }, [width, height]);
}
```

Or the native option B from SKILL.md through a config plugin that adds `supportedInterfaceOrientations(for:)` to the scene delegate (Swift code in [flutter.md](flutter.md#option-b-native-scene-delegate-on-ios-dart-on-android)). Not tried in a React Native app: check first that the app uses a scene delegate. The AppDelegate method `application(_:supportedInterfaceOrientationsFor:)` is deprecated in the iOS 27 SDK.

On the inner screen the lock call may log the same error 101. It is harmless.

## Fold transitions

- **The first frame after unfold shows the old layout at the new width.** The app renders again one frame later. Keep that frame harmless: clip rows that are wider than the window with a flex-sized `overflow: 'hidden'` view, so nothing draws over the column.
- **Grow springs, shrink snaps.** A width that springs down on fold is cut at the column for about 150 ms. Snap sizes that shrink, spring sizes that grow.
- **Images:** an image already loaded draws at once at the new size. A fade-in on every mount looks like a reload on fold. Turn the transition off for cached images (for example `expo-image` `transition={0}` when the source is in memory, or a per-image "already shown" flag).
- **Pagers and carousels:** scroll back to the current page when the width changes.
- **State:** keep the selection in the route params (for example `?selected=<id>`), so a fold or unfold can rebuild the right screen: a detail pushed on the cover becomes the selected row on the book, and back.
- **Panes:** a screen that measures itself one layout late cannot place a pane on its first frame. Pass the pane width down as a prop from the parent that knows it.
- **Lists:** with a selected row in a list next to a detail pane, scroll the row into view (`scrollToIndex` or an equivalent), or it can stay under a bar after a fold.
