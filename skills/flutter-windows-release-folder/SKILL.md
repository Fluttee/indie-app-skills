---
name: flutter-windows-release-folder
description: Ship a Flutter Windows app as the build folder (zip, no installer). Use when a Windows build must start on a PC without Visual Studio, when adding InstallRequiredSystemLibraries to windows/CMakeLists.txt, when a Release build fails in the install step, or when building the zip on GitHub Actions (runner label, minutes, zip separators, artifacts, a keyboard smoke test with screenshots). Excludes MSIX, installers and code signing.
---

# Flutter Windows release folder

Verified on 2026-11-17 with Flutter 3.50.0, Visual Studio 2022 (CMake bundled with it), Windows 10 19045, x64.

## The VC++ runtime

- `flutter build windows` leaves `build\windows\x64\runner\Release` without the Visual C++ runtime. A PC without the VC++ redistributable cannot start the app (`vcruntime140.dll`, `vcruntime140_1.dll`, `msvcp140.dll` missing). A machine with Visual Studio has the runtime, so it never shows the problem there
- CMake's `InstallRequiredSystemLibraries` finds the runtime of the compiler in use. Its own `install()` does not work with the Flutter template: `CMAKE_INSTALL_PREFIX` is set to `$<TARGET_FILE_DIR:...>`, a generator expression, and the module's destination is relative to that prefix. The install step then fails with `file cannot create directory: .../$<TARGET_FILE_DIR:<binary>>/..`
- Let the module only list the files, then install them like the template's other files, in `windows/CMakeLists.txt` after `INSTALL_BUNDLE_LIB_DIR` is set:

```cmake
set(CMAKE_INSTALL_SYSTEM_RUNTIME_LIBS_SKIP TRUE)
include(InstallRequiredSystemLibraries)
install(PROGRAMS ${CMAKE_INSTALL_SYSTEM_RUNTIME_LIBS}
  DESTINATION "${INSTALL_BUNDLE_LIB_DIR}"
  COMPONENT Runtime)
```

- With Visual Studio 2022 this copies `vcruntime140.dll`, `vcruntime140_1.dll`, `msvcp140.dll`, `msvcp140_1.dll`, `msvcp140_2.dll`, `msvcp140_atomic_wait.dll`, `msvcp140_codecvt_ids.dll` and `concrt140.dll` next to the executable, in Debug and Release builds
- Windows looks for a DLL in the executable's folder before `System32`, so the copies next to the executable are the ones loaded, even on a PC that has the redistributable. A PC with Visual Studio or with games installed usually has it, so "it starts on the tester's PC" proves little. Check what the running app loads instead:

```powershell
(Get-Process <binary>).Modules | Where-Object ModuleName -match '^(vcruntime|msvcp|concrt)' | Select-Object FileName
```

- Every match should be in the app's folder. Seen 2026-11-17 on Windows 10 19045: `msvcp140.dll`, `vcruntime140.dll` and `vcruntime140_1.dll` from the app's folder. From `System32` it loaded only parts of Windows: `ucrtbase.dll`, `msvcp_win.dll`, `msvcrt.dll` (the Universal CRT ships with Windows 10 and 11), `icu.dll`, `winsqlite3.dll`, and the graphics driver
- Flutter registers every plugin at startup, so the plugin DLLs are in that list once the first window shows
- Not verified yet: a start on a PC or VM without the redistributable. The module check above is strong evidence, not that run

## The folder to zip

- The build folder keeps files from earlier builds. A plugin removed from `pubspec.yaml` leaves its `<plugin>_plugin.dll` in `runner\Release`. Zip a clean build (delete `build\windows` first), not a folder that has been built many times
- The app must not be running from that folder while it builds. Seen with an instance running from `runner\Release`: the install step stopped with `file INSTALL cannot copy file ... flutter_assets/... Invalid argument`. Not proven to be the only cause, but quit the app before building
- An unsigned executable from a downloaded zip shows SmartScreen on the first start: testers click "More info", then "Run anyway"
- A login item made with the `Run` registry key points at the executable's path. Tell testers to unzip it where it can stay; after a move, turn Open at Login off and on again

## Checks before handing it out

- [ ] A clean Release build, the runtime DLLs next to the executable
- [ ] The version and build number raised (the `.exe` shows `pubspec.yaml`'s version in its file properties)
- [ ] Started once from the unzipped folder, the runtime DLLs loaded from that folder (the module check above)
- [ ] Without `.lib` and `.exp` files: the link step leaves them in `runner\Release` and the app does not use them

## Building it on GitHub Actions

- `windows-latest` and `windows-2025` now carry Visual Studio 2026: pin `windows-2022` for Visual Studio 2022 (checked 2026-11-20)
- About 10 minutes a build for a mid-size app; the Flutter SDK cache was slower than a fresh install
- Zip with `System32\tar.exe -a` for `/` in entry names; upload with `archive: false` so the artifact download is the zip itself
- Details, testing a `workflow_dispatch` workflow from a branch, and what is not verified yet: `references/github-actions.md`
- A step can open the built app, go through a flow with real key events and save screenshots. `SendKeys` did not reach the Flutter window: see the smoke test in the same file
