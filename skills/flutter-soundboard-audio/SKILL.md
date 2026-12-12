---
name: flutter-soundboard-audio
description: Play short bundled clips from tappable cards in Flutter (a soundboard, an exam or referee buzzer, a teaching aid) with audioplayers, one clip at a time, with a "playing" highlight that clears when the clip ends. Covers the player mode that sends completion events, the iOS and Android audio context for the silent switch and car Bluetooth, races between quick taps and stale completion events, preloading, and what the plugin does not report. Use when building tap-to-play sound buttons, when a card stays highlighted after its clip ends, when the wrong card shows as playing after quick taps, or when sounds are silent with the iPhone silent switch on.
---

# Tap-to-play clips with audioplayers

Checked with audioplayers 6.8.1 (audioplayers_darwin 6.5.0), Flutter 3.50.1, iOS simulator, 2026-11-30. Items marked "not verified on device" were read from the plugin source or docs only.

## 1. Pick the player

| Option | Fit |
|---|---|
| `audioplayers`, `PlayerMode.mediaPlayer` | Chosen. Sends `onPlayerComplete`, so a card can show "playing" until its clip ends. Has `AudioContext` for the iOS category and Android usage |
| `audioplayers`, `PlayerMode.lowLatency` (Android SoundPool) | Lowest latency on Android, but sends no completion event. Fine for fire-and-forget taps with no playing state |
| `flutter_soloud` | Lowest latency, but does not decode AAC `.m4a`. Convert clips to wav/ogg/mp3 first |
| `just_audio` | Solid, more latency and features than a soundboard needs |

One `AudioPlayer` for the whole board gives "one clip at a time" for free.

## 2. Audio context

```dart
AudioContext(
  iOS: AudioContextIOS(
    category: AVAudioSessionCategory.playback, // plays with the silent switch on
    options: const {AVAudioSessionOptions.duckOthers}, // lowers music, does not stop it
  ),
  android: const AudioContextAndroid(
    contentType: AndroidContentType.speech,
    usageType: AndroidUsageType.media, // media volume, routes to car Bluetooth
    audioFocus: AndroidAudioFocus.gainTransientMayDuck,
  ),
)
```

- `ambient` (often used for tap feedback sounds) is muted by the silent switch. A soundboard the user relies on needs `playback`.
- Silent switch and Bluetooth behaviour: not verified on device yet (the simulator has no silent switch).
- Set the context once with `player.setAudioContext(ctx)` before the first play.

## 3. Races to guard (verified in unit tests with a fake player)

- **Stale completion clears the new card.** The cubit marks card B as playing at tap time, then starts B, which takes tens of ms. A completion event from clip A (it ended, or was already in the channel) arrives in that window and clears the state, so B plays with no highlight and the next tap restarts it instead of stopping it. Fix: keep the id of the tap whose clip is still starting, and ignore completion events while it is set. Clear it in a `finally` only if it is still that tap. Clear it in `stop()` too.
- **Quick taps interleave the plugin calls.** `play()` is `setSource` then `resume`, and the player's desired state is shared, so two taps can resume tap 1 while tap 2 loads. Fix: a generation counter bumped by every `play` and `stop`, starts chained on the previous one, and each step skipped once the generation moved on:

```dart
Future<void> play(String path) {
  final generation = ++_generation;
  bool replaced() => generation != _generation;
  final start = _lastStart.then((_) async {
    if (replaced()) return;
    await _player.stop();
    if (replaced()) return;
    await _player.setSource(AssetSource(path));
    if (replaced()) return;
    await _player.resume();
  });
  _lastStart = start.then((_) {}, onError: (Object _) {}); // one failure never blocks later taps
  return start;
}

Future<void> stop() { _generation++; return _player.stop(); }
```

- **A late failure of an old tap.** Guard the "clear on error" with the same tap counter, so an old tap that fails does not clear a newer card.

## 4. Preload

- `player.audioCache.loadAll(paths)` copies the clips out of the bundle at start, so the first tap of each card is as fast as later ones. Run it unawaited with a `catchError`: one bad path otherwise throws an unhandled async error. A clip that failed loads again on its first tap.
- `AssetSource` adds the `assets/` prefix: pass `sounds/a.m4a` for `assets/sounds/a.m4a`.

## 5. What the plugin does not tell you

- **iOS interruptions** (a call, Siri) pause the clip with no event from audioplayers_darwin 6.5.0 (no interruption handling in its Swift sources). The card stays "playing" until the next tap. To fix, listen to `AVAudioSession.interruptionNotification`, for example through the `audio_session` package. Not verified on device.
- **Android focus loss** with `gainTransientMayDuck`: not checked yet whether the plugin reports a state change.

## 6. UI notes

- Stop the clip when the user leaves the board (`PopScope.onPopInvokedWithResult`, when `didPop`).
- Put boards on full screen pages pushed from a home list, not in tabs, when the user taps without looking (a teacher in a car): no tab bar to hit by mistake.
- Keep the screen on with `wakelock_plus` and catch its errors; a failure should not break the setting.
