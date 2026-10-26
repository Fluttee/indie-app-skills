# Flutter splash and bootstrap

Written against Flutter 3.4x. `AppTheme`, `AppIconImage`, `logError` and the config loader are placeholders for the app's own theme, icon widget, logger and config. Keep `SplashScreen.logoSize` equal to the native logo size.

## main

```dart
Future<void> main() async {
  // The native launch screen stays until the splash logo is decoded, so the
  // first frame already shows it.
  final binding = WidgetsFlutterBinding.ensureInitialized()..deferFirstFrame();
  unawaited(SplashScreen.precacheLogo().whenComplete(binding.allowFirstFrame));
  // The splash is the first frame; everything below runs behind it.
  runApp(
    AppBootstrap(
      bootstrap: _bootstrap, // builds and returns the real app widget
      minimumSplashDuration: () async =>
          (await loadStartupConfig()).splashConfig.minDuration,
      // Only if the app has a theme setting.
      splashThemeMode: readSavedThemeMode,
    ),
  );
}
```

`loadStartupConfig` and `readSavedThemeMode` stand for the project's own config and settings reads. For a fixed duration pass `() async => const Duration(seconds: 1)`. Cache the futures that `_bootstrap`, `minimumSplashDuration` and `splashThemeMode` share (storage, startup config), so the splash callbacks do not open them a second time.

## App icon widget with a matching image provider

```dart
class AppIconImage extends StatelessWidget {
  const AppIconImage({required this.size, super.key});

  static const asset = 'assets/app_icon.png';

  final double size;

  /// The image as drawn at [size], so a precache hits the same cache entry.
  /// The source is large, so it is decoded at the size it is shown.
  static ImageProvider imageProvider({
    required double size,
    required double devicePixelRatio,
  }) => ResizeImage.resizeIfNeeded(
    (size * devicePixelRatio).round(),
    null,
    const AssetImage(asset),
  );

  @override
  Widget build(BuildContext context) {
    return ClipRRect(
      // Same ratio as the native splash drawable and launch image.
      borderRadius: BorderRadius.circular(size * 0.225),
      child: Image(
        image: imageProvider(
          size: size,
          devicePixelRatio: MediaQuery.devicePixelRatioOf(context),
        ),
        width: size,
        height: size,
        excludeFromSemantics: true,
      ),
    );
  }
}
```

## Splash screen

```dart
class SplashScreen extends StatelessWidget {
  const SplashScreen({
    this.themeMode = ThemeMode.system,
    this.failed = false,
    this.onRetry,
    super.key,
  });

  /// Matches the logo in the native launch screens, so the hand-off does not
  /// move or resize it.
  static const logoSize = 96.0;

  /// Decodes the logo ahead of the first frame. Gives up after [timeout], so
  /// a stuck decode cannot hold the app. Never throws: main waits on it.
  static Future<void> precacheLogo({
    Duration timeout = const Duration(milliseconds: 500),
  }) async {
    try {
      final pixelRatio =
          WidgetsBinding.instance.platformDispatcher.implicitView
              ?.devicePixelRatio ??
          1;
      final stream = AppIconImage.imageProvider(
        size: logoSize,
        devicePixelRatio: pixelRatio,
      ).resolve(
        // The same configuration Image builds, so the cache entry matches.
        ImageConfiguration(
          bundle: rootBundle,
          devicePixelRatio: pixelRatio,
          platform: defaultTargetPlatform,
        ),
      );
      final decoded = Completer<void>();
      late final ImageStreamListener listener;
      void finish() {
        if (!decoded.isCompleted) {
          decoded.complete();
        }
        // Keep the listener until the splash has drawn the logo, as
        // precacheImage does, so the cache does not drop it.
        SchedulerBinding.instance.addPostFrameCallback(
          (_) => stream.removeListener(listener),
        );
      }

      listener = ImageStreamListener(
        (image, synchronousCall) => finish(),
        onError: (error, stackTrace) {
          logError('splash.precacheLogo', error, stackTrace);
          finish();
        },
      );
      stream.addListener(listener);
      await decoded.future.timeout(timeout, onTimeout: () {});
    } on Object catch (error, stackTrace) {
      logError('splash.precacheLogo', error, stackTrace);
    }
  }

  /// The theme picked in the app. The native launch screens can only follow
  /// the system, so the splash starts there and animates to this.
  final ThemeMode themeMode;
  final bool failed;
  final VoidCallback? onRetry;

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      debugShowCheckedModeBanner: false,
      theme: AppTheme.light,
      darkTheme: AppTheme.dark,
      themeMode: themeMode,
      themeAnimationDuration: const Duration(milliseconds: 300),
      themeAnimationCurve: Curves.easeOut,
      home: _SplashBody(failed: failed, onRetry: onRetry),
    );
  }
}

class _SplashBody extends StatelessWidget {
  const _SplashBody({required this.failed, required this.onRetry});

  final bool failed;
  final VoidCallback? onRetry;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    return Scaffold(
      body: SizedBox.expand(
        child: Stack(
          alignment: Alignment.center,
          children: [
            // Exact screen center, like the native splash, and already there
            // at the hand-off, so it does not animate.
            const AppIconImage(size: SplashScreen.logoSize),
            Align(
              child: Transform.translate(
                offset: const Offset(0, SplashScreen.logoSize / 2 + 16),
                child: FractionalTranslation(
                  // Hangs the text from just under the logo, so its height
                  // never moves the logo.
                  translation: const Offset(0, 0.5),
                  child: _FadeIn(
                    child: Column(
                      mainAxisSize: MainAxisSize.min,
                      children: [
                        Text(
                          'App Name',
                          style: theme.textTheme.titleLarge?.copyWith(
                            fontWeight: FontWeight.w700,
                            color: theme.colorScheme.onSurface,
                          ),
                        ),
                        const SizedBox(height: 4),
                        _FadeIn(
                          delay: const Duration(milliseconds: 250),
                          rise: 8,
                          child: Text(
                            'Slogan',
                            style: theme.textTheme.bodyLarge?.copyWith(
                              color: theme.colorScheme.onSurfaceVariant,
                            ),
                          ),
                        ),
                        if (failed) ...[
                          const SizedBox(height: 32),
                          FilledButton.icon(
                            onPressed: onRetry,
                            icon: const Icon(Icons.refresh_rounded),
                            label: const Text('Retry'),
                          ),
                        ],
                      ],
                    ),
                  ),
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }
}

/// Fades in after [delay], rising [rise] px into place unless animations are
/// off.
class _FadeIn extends StatelessWidget {
  const _FadeIn({required this.child, this.delay = Duration.zero, this.rise = 0});

  static const _duration = Duration(milliseconds: 500);

  final Widget child;
  final Duration delay;
  final double rise;

  @override
  Widget build(BuildContext context) {
    final total = delay + _duration;
    final effectiveRise = MediaQuery.disableAnimationsOf(context) ? 0.0 : rise;
    return TweenAnimationBuilder<double>(
      tween: Tween(begin: 0, end: 1),
      duration: total,
      curve: Interval(
        delay.inMilliseconds / total.inMilliseconds,
        1,
        curve: Curves.easeOut,
      ),
      builder: (context, t, child) => Opacity(
        opacity: t,
        child: Transform.translate(
          offset: Offset(0, effectiveRise * (1 - t)),
          child: child,
        ),
      ),
      child: child,
    );
  }
}
```

`'App Name'`, `'Slogan'` and `'Retry'` are placeholders: use the app's strings (localized if the app is). Drop the slogan line if there is none. The 16 px gap and 4 px line spacing are starting points.

## Bootstrap

```dart
typedef AppBootstrapper = Future<Widget> Function();

class AppBootstrap extends StatefulWidget {
  const AppBootstrap({
    required this.bootstrap,
    this.startAfter,
    this.minimumSplashDuration,
    this.splashThemeMode,
    super.key,
  });

  final AppBootstrapper bootstrap;

  /// When [bootstrap] may start. Defaults to the first frame being on screen.
  final Future<void>? startAfter;

  /// Called after [bootstrap] succeeds, so it can read config loaded there.
  final Future<Duration> Function()? minimumSplashDuration;

  /// Runs alongside [bootstrap].
  final Future<ThemeMode> Function()? splashThemeMode;

  @override
  State<AppBootstrap> createState() => _AppBootstrapState();
}

class _AppBootstrapState extends State<AppBootstrap> {
  final _splashTime = Stopwatch()..start();
  Widget? _app;
  bool _failed = false;
  ThemeMode _themeMode = ThemeMode.system;
  bool _fadingSplash = false;
  bool _splashGone = false;

  @override
  void initState() {
    super.initState();
    // Plugin calls during startup run on the Android main thread and can
    // starve the first frame, so they wait until the splash is on screen.
    unawaited(
      (widget.startAfter ??
              WidgetsBinding.instance.waitUntilFirstFrameRasterized)
          .then((_) {
            unawaited(_loadThemeMode());
            return _run();
          }),
    );
  }

  Future<void> _loadThemeMode() async {
    final load = widget.splashThemeMode;
    if (load == null) return;
    try {
      final themeMode = await load();
      if (mounted) setState(() => _themeMode = themeMode);
    } on Object catch (error, stackTrace) {
      // Stays on the system theme; bootstrap reports the cause.
      logError('bootstrap.splashThemeMode', error, stackTrace);
    }
  }

  Future<void> _run() async {
    try {
      final app = await widget.bootstrap();
      await _holdSplash();
      if (!mounted) return;
      setState(() => _app = app);
      // The app builds its first, slowest frame under the splash, and the
      // splash only fades once that is done.
      await SchedulerBinding.instance.endOfFrame;
      if (mounted) setState(() => _fadingSplash = true);
    } on Object catch (error, stackTrace) {
      logError('bootstrap', error, stackTrace);
      if (mounted) setState(() => _failed = true);
    }
  }

  Future<void> _holdSplash() async {
    var minimum = Duration.zero;
    try {
      minimum = await widget.minimumSplashDuration?.call() ?? Duration.zero;
    } on Object catch (error, stackTrace) {
      // The app is ready; a missing hold time must not block it.
      logError('bootstrap.minimumSplashDuration', error, stackTrace);
    }
    final remaining = minimum - _splashTime.elapsed;
    if (remaining > Duration.zero) {
      await Future<void>.delayed(remaining);
    }
  }

  void _retry() {
    setState(() => _failed = false);
    unawaited(_run());
  }

  @override
  Widget build(BuildContext context) {
    final app = _app;
    // The splash fades out over the app instead of a crossfade, which would
    // let the empty window show through half way.
    return Stack(
      textDirection: TextDirection.ltr,
      fit: StackFit.expand,
      children: [
        if (app != null)
          KeyedSubtree(
            key: const ValueKey('app'),
            child: ExcludeSemantics(excluding: !_fadingSplash, child: app),
          ),
        if (!_splashGone)
          IgnorePointer(
            key: const ValueKey('splash'),
            ignoring: _fadingSplash,
            child: AnimatedOpacity(
              opacity: _fadingSplash ? 0 : 1,
              duration: const Duration(milliseconds: 350),
              curve: Curves.easeInOut,
              onEnd: () => setState(() => _splashGone = true),
              child: SplashScreen(
                themeMode: _themeMode,
                failed: _failed,
                onRetry: _retry,
              ),
            ),
          ),
      ],
    );
  }
}
```

The `KeyedSubtree` key keeps the app's state when the splash is removed from the stack.

## Minimum duration config

```dart
class SplashConfig {
  const SplashConfig({this.minDurationMs = defaultMinDurationMs});

  static const defaultMinDurationMs = 1000;

  /// 0 hides the splash as soon as the app is ready.
  static const minDurationMsLowerBound = 0;
  static const minDurationMsUpperBound = 5000;

  final int minDurationMs;

  Duration get minDuration => Duration(milliseconds: minDurationMs);
}
```

Local default in the app's config file (for example `{"splash_config": {"min_duration_ms": 1000}}`), optionally overridden by a Remote Config parameter of the same shape. Values outside the bounds or of the wrong type fall back to the local value. Document that a remote value only applies once activated at startup.

## Tests

Put them where the project keeps app-level widget tests. Skip the theme and duration cases if the app has no theme setting or fixed duration.

Bootstrap tests, with `startAfter: Future.value()` so tests do not wait for rasterization:

- shows the splash until bootstrap completes, then the app (pump past the 350 ms fade, splash gone, app found).
- keeps the app mounted (same `State`) when the splash goes away.
- keeps the splash for the minimum duration (fast bootstrap, pump less than the minimum: splash still there).
- opens the app when the minimum duration fails to load (throwing callback).
- offers retry when bootstrap fails, and retry runs bootstrap again.
- turns the splash to the app theme before bootstrap is done (bootstrap on a never-completing `Completer`).
- keeps the system theme when the app theme fails to load.

Splash screen tests:

- shows the logo at `logoSize`, centered on the screen, with the name below it.
- starts on the system theme (`tester.platformDispatcher.platformBrightnessTestValue`) like the native screen.
- fades to the theme picked in the app (canvas color after the 300 ms theme animation).
- draws the logo on the first frame once precached (`tester.runAsync(SplashScreen.precacheLogo)`, then one pump: the `RawImage` has an image).
- brings the slogan in a beat after the name (opacities at 0, 250 and 750 ms).
- fades the slogan in without rising when animations are off (`MediaQuery(data: ...copyWith(disableAnimations: true))`).
- offers a retry under the name when start up failed.
