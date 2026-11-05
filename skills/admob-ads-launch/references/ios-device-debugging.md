# Debugging ads on a physical iPhone or iPad

## Find the device

```bash
xcrun devicectl list devices          # physical devices show "available (paired)"
U=<udid>
```

Use the connected device. Do not create or boot a simulator for this: ads, ATT and IDFA behave differently there.

## Install and launch a release build

```bash
flutter build ios --release
xcrun devicectl device install app --device $U build/ios/iphoneos/Runner.app
xcrun devicectl device process launch --device $U --terminate-existing <bundle id>
```

Installing a local build replaces the TestFlight install. Tell the user, and remind them to reinstall from TestFlight when done.

## Console log without sudo (idevicesyslog)

Flutter ships `idevicesyslog` in its cache, but run in place it fails with a `@loader_path` dylib error. Copy it with its dylibs one level up:

```bash
F=$(dirname "$(readlink -f "$(which flutter)")")/cache/artifacts
D=<scratch dir>/imd
mkdir -p $D/bin
cp $F/libimobiledevice/idevicesyslog $D/bin/
cp $F/libimobiledevice/*.dylib $F/libimobiledeviceglue/*.dylib \
   $F/libplist/*.dylib $F/libusbmuxd/*.dylib $F/openssl/*.dylib $D/
$D/bin/idevicesyslog -u $U -p Runner > run.log 2>&1 &
```

- Bound the capture (for example `perl -e 'alarm 45; exec @ARGV' $D/bin/idevicesyslog ...`) so it does not run forever.
- Dart `debugPrint` lines appear as `Runner(Flutter) flutter: ...`, also in release builds. Temporary diagnostics (UMP error code and message, ATT status, ad load error) are enough to find most causes. Remove them before committing.

## Google SDK lines (unified log, needs sudo)

`<Google>` lines from the Mobile Ads SDK, including the test device hint, are not in the idevicesyslog stream. Collect the unified log. `sudo` needs a terminal, so the user runs it in their own Terminal:

```bash
sudo /usr/bin/log collect --device-udid <udid> --last 5m --output ipad.logarchive
```

Then read it (no sudo needed):

```bash
/usr/bin/log show ipad.logarchive --style compact --predicate 'process == "Runner"' | rg -i "google|consent|tracking"
/usr/bin/log show ipad.logarchive --style compact \
  --predicate 'eventMessage CONTAINS[c] "UserTracking" OR eventMessage CONTAINS[c] "TrackingAuthorization"'
```

In zsh `log` is a builtin: always call `/usr/bin/log`.

Lines to look for:

| Line | Meaning |
| --- | --- |
| `no form(s) configured for the input app ID` | No published message in AdMob Privacy & messaging for this app ID |
| `To get test ads on this device, set: ... testDeviceIdentifiers = @[ @"<hash>" ]` | The hashed test device ID for this install |
| `Request Error: No ad to show` (code 1) | No fill. Code and setup are fine |
| ATT status `3` authorized, `2` denied, `0` not determined | From the app's ATT call or a diagnostic print |

## Which build is installed?

```bash
xcrun devicectl device info apps --device $U --bundle-id <bundle id> --json-output apps.json
jq '.result.apps[0] | {version, bundleVersion, url}' apps.json
```

- Compare `url` (the bundle container path, `.../Application/<UUID>/Runner.app/`) with the path from your own `devicectl device install`. A different UUID means someone reinstalled, for example from TestFlight.
- `builtByDeveloper` and `containerAccessible` were `true` for a TestFlight install. They do not tell a TestFlight build from a local one.
- TestFlight shows **Open** instead of **Install** when a build with the same version and build number is already installed, so a local build can hide behind it. When in doubt, ask the user to delete the app first.
- Believe the user's account of what they installed unless the evidence is direct. Say what you checked and ask before contradicting them.

## Settings to check on the device

- Settings > Privacy & Security > Tracking: the app is listed only after it has asked for ATT. "Allow Apps to Request to Track" off means no prompt for any app.
- Reinstalling resets the ATT status for that app and can change the hashed test device ID.
