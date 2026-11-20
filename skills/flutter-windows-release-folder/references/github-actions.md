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
