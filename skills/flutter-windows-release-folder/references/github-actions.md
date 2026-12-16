# Building the Windows zip on GitHub Actions

Checked 2026-11-20 with Flutter 3.50.0 on a GitHub-hosted `windows-2022` runner (image 20261112, Visual Studio Enterprise 2022 17.14), private repo on an org's Free plan. Two green runs; the publish job (download and upload to a release) has not run yet.

## Runner label

- `windows-latest` and `windows-2025` point at the Windows Server 2025 image **with Visual Studio 2026** (runner-images README, 2026-11-20). `windows-2022` keeps Visual Studio 2022
- Pin `windows-2022` when the app is known to build with VS 2022 (for example a plugin needing C++20 that was checked there). Flutter 3.50 with VS 2026: not verified
- Print the version in the first step, so a failed build shows it:

```powershell
& "${env:ProgramFiles(x86)}\Microsoft Visual Studio\Installer\vswhere.exe" -latest -property catalog_productDisplayVersion
```

## Time and minutes

- A mid-size app (about 20 plugins, Firebase linked): 12m23s for the first run, 9m34s for the second. `flutter build windows` itself took about 7 minutes
- `firebase_core` downloads the Firebase C++ SDK in the first CMake run: it worked on the runner with no change. Its CMakeLists also reads `FIREBASE_CPP_SDK_DIR` for a pre-extracted SDK (not tried)
- `subosito/flutter-action` with `cache: true`: saving the cache took 3m12s on the first run, restoring it 2m16s on the next, against 1m34s for a fresh install. One sample each, but the cache did not pay off: leave it off
- The billing usage API (`/organizations/<org>/settings/billing/usage/summary`) lists the minutes as `actions_windows`
- `workflow_dispatch` only (a button) keeps a Free plan's minutes for releases. Windows minutes count double against the included minutes (GitHub docs; the multiplier was not checked in the billing data)

## Testing a workflow_dispatch workflow from a branch

- A `workflow_dispatch` workflow can be started only once its file is on the default branch. To try it before merging, add a temporary `push: branches: [<branch>]` trigger in its own commit, push, and drop that commit before the PR (`--force-with-lease`)
- `inputs.<name>` is empty on a push run, so a job gated with `if: inputs.publish` is skipped: a safe dry run

## The zip

- Zip with `$env:SystemRoot\System32\tar.exe -a -c -f <name>.zip -C <parent> <folder>` (bsdtar, Windows 10 1803 and later): entries use `/`. Call it by full path so another `tar` on PATH is not used. `tar -t -f <zip>` lists the entries for a check
- A zip made by hand on Windows was seen with `\` in its entry names; `unzip` on macOS and Linux then does not make folders. `Compress-Archive` in Windows PowerShell 5.1 is known to write `\` (not tested here)
- The Release folder also holds `dartjni.dll` when the `jni` plugin is in the dependency tree, even if only Android uses it: keep it, it is part of the build output
- Put the build and zip in one PowerShell script in the repo that works in Windows PowerShell 5.1 and PowerShell 7, so a PC by hand and CI make the same zip. Write `name=value` lines to `$env:GITHUB_OUTPUT` only when it is set

## Artifacts

- `actions/upload-artifact@v7` with `archive: false` uploads one file as is; the artifact is named after the file (`name` is ignored). The download from the run page and from the REST API (`gh api repos/<owner>/<repo>/actions/artifacts/<id>/zip > <file>`) is the file itself (checked: same size and sha256)
- `gh run download` (gh 2.97) extracts such a `.zip` into a folder: use the REST call above to get the zip
- `actions/download-artifact@v8` has `skip-decompress` to keep a downloaded zip as is; set it for a zip uploaded with `archive: false` (from its README; not run yet)
- Keep `retention-days` short: a private repo on the Free plan has 500 MB of artifact storage

## Smoke test: drive the built app with the keyboard

Checked 2026-12-16 with Flutter 3.50.1 on `windows-2022`. The hosted runner has a real desktop (1024x768), so a step can start the `.exe`, press keys and save screenshots (`Graphics.CopyFromScreen`). The whole job took about 8 minutes.

- First try: `WScript.Shell.AppActivate` plus `[System.Windows.Forms.SendKeys]::SendWait`. No key reached the Flutter window, and every screenshot was the same
- What worked: P/Invoke `SetForegroundWindow` on `MainWindowHandle`, then `keybd_event` with the scan code from `MapVirtualKey(vk, 0)`, key down and key up, flag 1 (extended key) for the arrows. Both parts were changed at once, so which one was the cause is not proven
- Stop the job when `GetForegroundWindow()` is not the app's window
- "The app did not close" is not a pass: it stays green when no key arrives. Check something only the finished flow writes, such as a saved file in the app's data folder
- `path_provider` puts that folder at `%APPDATA%\<CompanyName>\<ProductName>`, both from `windows/runner/Runner.rc`. Changing either one after a release hides the users' saved data
- Upload the screenshots with `if: always()`, they explain a failed run

## Check the runtime DLLs without Windows

Read the import table (and the delay-load table) of every `.exe` and `.dll` in the downloaded folder, and list the `msvcp*`, `vcruntime*` and `concrt*` names that are not next to the executable. An app with about 10 plugins needed only `msvcp140.dll`, `vcruntime140.dll` and `vcruntime140_1.dll` (2026-12-16).
