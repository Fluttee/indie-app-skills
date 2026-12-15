---
name: flutter-linux-ci-headless
description: Build a Flutter Linux app and try it with no Linux PC, on GitHub Actions under headless X11 (Xvfb) and the Wayland compositors of GNOME (mutter), KDE (KWin) and sway, with an unlocked GNOME Keyring and integration tests that drive the clipboard from another process. Covers the build packages, a zip that keeps the execute bit, ldd checks, SQLite through sqflite_common_ffi (libsqlite3.so needs the dev package), the keyring password, a keyboard for the seat, Weston's missing seat, checking a tray icon and close to tray (StatusNotifierWatcher), a sign-in and sync test against the real backend with a CI account, a .deb through Fastforge 0.7 with an install check, and pgrep pitfalls. Use when someone has only a Mac or Windows PC and wants to know if the Linux app builds and runs, when a Linux CI job fails on the keyring or wl-copy, or when a Linux user's app opens with no database.
---

# Flutter Linux app on headless CI

Checked on 2026-12-14 and 15 on GitHub Actions with Flutter 3.50.1 (the `.deb` with Fastforge 0.7.2): built on `ubuntu-22.04`, run on `ubuntu-24.04` (GTK 3.24, weston 13, sway 1.9, mutter 46, KWin 5.27), `sqlite3` package 3.8.0, `flutter_secure_storage` 11, `nativeapi` 0.6.0 for the tray.

CI shows whether the app builds, starts, renders and whether its plugins work. It does not replace one run on a real GNOME or KDE desktop: no panel to draw a tray icon, no real focus, no user input.

## Jobs

- Build on the oldest Ubuntu image GitHub still offers: the binary links against its glibc and runs there and on newer systems. Checked that a 22.04 build runs on 24.04
- Test the zip on a second job, on a newer image, without the build packages: that is closer to a user's machine
- Run the integration tests in a third step or job: `flutter test integration_test/<file>.dart -d linux --reporter expanded`. Without `--reporter expanded`, the GitHub reporter prints a list of passes even when the app died after half of them
- Linux minutes count 1x on private repos (Windows 2x, macOS 10x). Three jobs took about 9 to 10 minutes of wall time

Build packages (22.04): `clang cmake ninja-build pkg-config libgtk-3-dev libstdc++-12-dev liblzma-dev`, plus each plugin's dev package (`libsecret-1-dev` for `flutter_secure_storage`), plus `zip`.

## Zip

- `actions/upload-artifact` drops the execute bit. Zip the bundle yourself (`zip -qry`, Info-ZIP keeps the bit and `unzip` restores it), upload with `archive: false`, download with `skip-decompress: true`
- `ldd` on each plugin `.so` reports `libflutter_linux_gtk.so => not found`: the plugins find it through the executable's RUNPATH (`$ORIGIN/lib`), not their own. Run `LD_LIBRARY_PATH="$bundle/lib" ldd ...` for the check
- A library opened at run time (`dlopen`, Dart FFI) never shows in `ldd`. Check it by running the zip on a clean image
- `gh run download` fails on an artifact uploaded with `archive: false` ("zip: not a valid zip file"). Fetch it raw: `gh api repos/<owner>/<repo>/actions/artifacts/<id>/zip > <name>` (ids from `.../actions/runs/<run>/artifacts`), then compare its sha256 with the build log

## .deb

Checked 2026-12-15 with Fastforge 0.7.2:

- Use the Rust release binary from its GitHub release (the x86_64 Linux asset), pinned by its sha256 in the workflow. It is linked against glibc 2.34, so it runs on 22.04 (2.35). The pub.dev package (0.6.x) names the `.desktop` file after the binary, not the app id, and GNOME on Wayland matches a window to its menu entry and icon by the app id (`g_set_prgname`, `StartupWMClass`)
- Config in `.fastforge/config.yaml` (`project:` with `display_name`, `app_id`, `package_name`, `icon`, `maintainer`, ...) and the desktop entry as a template in `.fastforge/packaging/linux/shared/<name>.desktop` (`Exec=${APP_BINARY_NAME}`, `Icon=${APP_ID}`, `StartupWMClass=${APP_ID}`). It installs as `/usr/share/applications/<app id>.desktop`, the icon resized into `hicolor` 16 to 512 px, the bundle in `/opt/<binary>` and a `/usr/bin/<binary>` link
- `fastforge package --platform linux --targets deb --skip-build --output <dir> --artifact-name <file>.deb` packages the release bundle already built. Install `dpkg-dev`: `dpkg-shlibdeps` fills `Depends`. When it fails, Fastforge only warns and ships `Depends: libgtk-3-0` alone, so assert a plugin's library (`libsecret-1-0`) is in `dpkg-deb --field <deb> Depends`
- Check job on the newer image: `sudo apt-get install -y ./<deb>`, `desktop-file-validate` on the entry, the icons and the `/usr/bin` link, the smoke test from `/opt/<binary>`, then `apt-get remove` and check the files are gone. AppImage was left out: Ubuntu 24.04 has no `libfuse2`
- A publish job that adds files to a shared release, in workflows for several platforms: give it one `concurrency` group across them, or two runs make two drafts or drop each other's checksums

## SQLite through sqflite_common_ffi

- `sqlite3`'s `source: system` makes it load `libsqlite3.so`. Only the dev package (`libsqlite3-dev`, `sqlite-devel`) installs that name; a desktop usually has only `libsqlite3.so.0`. The GitHub image has the dev package, which hides the problem
- Seen without it: `Failed to load dynamic library 'libsqlite3.so'`; the window opens with no database
- Fix used: bundle the package's own build on Linux only. `source` can be a map per OS (`doc/hook.md` of `sqlite3` 3.8.0):

```yaml
hooks:
  user_defines:
    sqlite3:
      source:
        default: system
        linux: sqlite3
```

  The bundle gains `lib/libsqlite3.so` (1.8 MB). The old `name_<os>` keys still apply
- To prove it, remove the dev package on the test job (`apt-get remove -y libsqlite3-dev`, `libsqlite3-0` stays) and start the zip

## The session

One script (`scripts/<session>.sh x11|wayland <command>`) that:

1. Makes `XDG_RUNTIME_DIR` when the runner has none (`mktemp -d`, `chmod 700`)
2. Starts its own bus: `exec dbus-run-session -- "$0" ...`
3. Unlocks a keyring with a **non-empty** password: `eval "$(printf 'ci' | gnome-keyring-daemon --unlock --components=secrets)"`. With an empty password (`--login` fed nothing) the daemon asks for one through `gcr-prompter`, which cannot open a display, and libsecret fails with `Object does not exist at path /org/freedesktop/secrets/collection/login`. Probe it right away with `secret-tool store` and `lookup` (`libsecret-tools`) so a broken keyring fails early with a clear message
4. Sets `LIBGL_ALWAYS_SOFTWARE=1`. Flutter used Impeller on OpenGL ES through Mesa llvmpipe (`libegl-mesa0 libglx-mesa0 libgl1-mesa-dri`)
5. X11: `xvfb-run -a -s '-screen 0 1280x800x24' <command>`
6. Wayland: one job per compositor (a matrix, each `continue-on-error`). Start it in the background, wait for its `wayland-*` socket in `XDG_RUNTIME_DIR`, export `WAYLAND_DISPLAY` and `GDK_BACKEND=wayland`:
   - sway (`sway`): `WLR_BACKENDS=headless WLR_RENDERER=pixman WLR_LIBINPUT_NO_DEVICES=1 sway -c <config>`, a one-line config (`output * resolution 1280x800`). "Cannot find Xwayland binary" in its log is harmless. `swaymsg` needs `SWAYSOCK`, which sway gives only to clients it starts: find `sway-ipc.*.sock` in `XDG_RUNTIME_DIR`
   - GNOME (`mutter`): `mutter --headless --wayland --no-x11 --sm-disable --wayland-display wayland-ci --virtual-monitor 1280x800`
   - KDE (`kwin-wayland`): `kwin_wayland --virtual --width 1280 --height 800 --socket wayland-ci --no-lockscreen --no-global-shortcuts`

## Wayland compositors

- KWin `--virtual` behaved like a desktop: another app's copy moved GTK's `owner-change` count, the app's own writes reached other apps, a second launch handed over to the first. Nothing added
- mutter headless has a seat with no keyboard: `wl-copy` and the app's writes fail with "This seat has no keyboard". Give it one through mutter's RemoteDesktop D-Bus API (`org.gnome.Mutter.RemoteDesktop`, `CreateSession`, then `Start` on the session, then `NotifyKeyboardKeysym(u keysym, b pressed)`, a Shift press and release). Keep that session open for the whole run, and press once more after each copy. With it, all clipboard checks passed as on KWin. Needs `python3-gi` for a small Gio script
- sway: a key through `wtype -k Shift_L` gives the keyboard focus; the first copy before it is missed (count 0 to 0), later ones move it
- Weston's headless backend has no seat. `wl-copy` refuses ("The compositor does not seem to implement seat, which is required for wl-clipboard to work"), and a GTK app ended its process on `gtk_clipboard_set_with_data`. Weston also has no data-control protocol
- sway headless has a seat (with no input devices) and data-control, so `wl-copy` and `wl-paste` work with no window
- What headless sway with no key pressed showed, all gone under KWin and under mutter with a keyboard, so read them as the headless session, not the app:
  - GTK3 sends no `owner-change` for another app's copy, though `Clipboard.getData` reads it
  - The app's own clipboard writes do not reach other apps
  - A second launch of a unique `GApplication` hangs instead of handing over to the first (still so on sway with a key)
- So under Wayland, print what each clipboard check saw and do not fail on it; fail only on what does not depend on input (keyring, database)

## Tray icon and close to tray

- A StatusNotifierItem tray (as `nativeapi` uses on Linux) owns `org.kde.StatusNotifierItem-<pid>-<n>` on the session bus whether or not a panel shows it: check `dbus-send --session --print-reply --dest=org.freedesktop.DBus /org/freedesktop/DBus org.freedesktop.DBus.ListNames`. Read the output into a variable before `grep -q`: with `pipefail`, `grep -q` stopping early can fail the pipe
- Stock GNOME has no StatusNotifierWatcher (only with the AppIndicator extension), so the icon never shows and a window hidden to the tray cannot come back. Hide on close, and start hidden at login, only while `org.kde.StatusNotifierWatcher` (or `org.freedesktop.StatusNotifierWatcher`) has an owner, and watch `NameOwnerChanged` for a panel that starts later (`package:dbus`, `nameHasOwner`, `nameOwnerChanged`). A stand-in for CI: a Gio script that owns `org.kde.StatusNotifierWatcher` until killed
- Close the window as its title bar would: under KWin load a script over D-Bus (`/Scripting`, `org.kde.kwin.Scripting.loadScript <file.js> <name>`, then `org.kde.kwin.Scripting.start`) that calls `closeWindow()` on each window whose `pid` matches (`workspace.windowList()` on KWin 6, `workspace.clientList()` on KWin 5). Its `print()` lines land in KWin's log as `js: ...`. Checked: with the stand-in watcher the window hid and the app ran on; with none the app quit
- Under sway, `swaymsg '[pid=<pid>] kill'` closed a plain GTK 3 window (`delete-event` arrived) but no close reached the Flutter window, which stayed mapped. Cause not found; do not use sway for this check
- A release build prints no `debugPrint` line on Linux. A log line meant for CI has to go to `stderr`

## Driving the clipboard from a test

- From the app's integration test, run `xclip -selection clipboard` or `wl-copy` with `Process.run`. Both fork to keep serving the clip; if their stdout or stderr is a pipe, the fork holds `Process.run` open. Send stdout to `/dev/null` and stderr to a temp file, through `sh -c 'printf %s "$1" | xclip ... >/dev/null 2>"$3"' sh <text> <type> <file>`, inside `timeout 10`
- `xclip -t <type>` offers the clip as that one target only: enough to test a "private" hint such as `x-kde-passwordManagerHint`
- Under Xvfb with no window manager, GTK's `owner-change` fires for every copy by another client: a change counter went 0, 1, 2

## Sign-in and sync against the real backend

Checked 2026-12-15 with a Supabase backend (`supabase_flutter`, gotrue 2.16), one CI run about 25 s.

- A dedicated CI account, never a shared test account: the test wipes it. Create it confirmed through the admin API (`POST <project>/auth/v1/admin/users` with `email_confirm: true`, service key from `supabase projects api-keys`), so no confirmation email is sent. Generate the password and PIN in the shell and pipe each straight into `gh secret set NAME` (stdin), never printed or stored elsewhere
- Pass them to the step as `env:` from `secrets.*`; a fork's run gets none, so the test skips when they are empty
- Start the app's side with the app's own bootstrap (its `Supabase.initialize` with the session storage it uses on Linux, the real auth and data repositories), not a test double. A second `SupabaseClient` in the same process, signed in to the same account and registered as its own device, plays the other device
- Guard it: skip unless `CI=true` and the email matches a CI-only pattern. It uses the app's real data folder and keyring entries and signs out at the end, so on a developer's machine it would sign their app out
- Clean up on a client of its own, before and after, and wait for each delete: rows, devices, stored files, then `signOut(scope: SignOutScope.global)` to end every session, the ones a killed run left too. Do not rely on the app's own delete paths for this when they queue work and return early
- A cancelled run skips `tearDownAll`. With a per-account device limit that counts devices with live sessions, one cancelled run fails every later one. Use `concurrency` with `cancel-in-progress: false` on that workflow, a `timeout-minutes` on the step, and the cleanup at the start as well
- A realtime test: wait for the first catch-up batch (sent once the channel is subscribed), then make the remote change, and assert the batch that carries it is not a catch-up, or a missed live event passes unnoticed
- After a restart test (dispose the client, bootstrap again), also make one server call: a restored but revoked session still reads as signed in

## Smoke script

- `xdotool search --sync --onlyvisible --name '^<title>$'` inside `timeout 60` waits for the window. With no GNOME window manager the template runner sets the title on the window itself. On failure print `xwininfo -root -tree` (`x11-utils`)
- `import -window root out.png` (ImageMagick) for a screenshot to look at
- Under Wayland no tool reads windows: wait a fixed time for the first frame (20 s was enough)
- Count running copies with a fixed string, not `pgrep -cfx "$path"`: `pgrep` reads the path as a regex, and a version folder such as `app-1.0.2+3` never matches (`+` repeats the `2`). Use `ps -eo args= | grep -cxF -- "$path"`
- Grep the log for `EXCEPTION CAUGHT BY`, `Unhandled Exception`, `Failed to load dynamic library`. The AT-SPI and `atk_socket_embed` warnings are normal with no accessibility bus

## Testing the workflow before main

A `workflow_dispatch` workflow runs only once it is on the default branch. Add a temporary `push: branches: [<branch>]` trigger in a commit of its own, push, iterate, and drop that commit before the pull request (`git push --force-with-lease`).
