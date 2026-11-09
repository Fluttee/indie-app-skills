---
name: android-16kb-page-size
description: Check that an Android release build (APK or AAB) works on 16 KB memory page devices, as Google Play requires for apps targeting Android 15+. Covers zipalign's page check, reading each native library's LOAD segment alignment with llvm-objdump, which ABIs must pass, and what to do with a library that fails. Use when asked "is my app 16 KB ready", before a Play release, or after adding a plugin with native code.
---

# Android 16 KB page size check

Checked 2026-11-09 on a Flutter 3.47.7 release APK, with Android build-tools 37.0.0 and NDK 28.2.13676358 on macOS.

## Activation triggers

- "Is the app 16 KB compatible", "Play says my app does not support 16 KB pages".
- Before a Play release, or after adding a dependency with `.so` files (ML Kit, camera, database, crypto plugins).

## Check

Build the release first (`flutter build apk --release`, or check the APKs a bundle produces). A debug build passing proves nothing about the release.

1. **The zip alignment.** Native libraries stored uncompressed must sit on 16 KB boundaries in the APK:
   ```sh
   SDK=<android sdk>
   BT=$(ls -d $SDK/build-tools/* | sort -V | tail -1)
   $BT/zipalign -c -P 16 -v 4 app-release.apk | tail -3
   ```
   It ends with "Verification successful" when every entry is aligned.
2. **Each library's ELF alignment.** The LOAD segments must be aligned to 2**14 (16 KB) or more:
   ```sh
   D=<empty scratch dir>
   unzip -q app-release.apk 'lib/*' -d $D
   OBJ=$(ls $SDK/ndk/*/toolchains/llvm/prebuilt/*/bin/llvm-objdump | sort -V | tail -1)
   for f in $(find $D/lib -name '*.so'); do
     echo "$($OBJ -p $f | awk '/LOAD/{print $NF}' | sort -u | tr '\n' ' ') $f"
   done
   ```
   Each line shows the alignments of one library, such as `2**14` or `2**16`.

## Reading the result

- Only the 64-bit ABIs must pass: `arm64-v8a` and `x86_64`. A 32-bit library (`armeabi-v7a`, `x86`) at `2**12` is fine; 16 KB devices run 64-bit code.
- A 64-bit library at `2**12` fails. Find which dependency ships it (the file name usually says), update that dependency, or ask its maintainers for a build with NDK r28+ (16 KB by default) or the `-Wl,-z,max-page-size=16384` link flag. Own native code: build with NDK r28+, or add that flag on older NDKs.
- Flutter's own `libflutter.so` and `libapp.so` passed in the check above (Flutter 3.47.7). Not verified: older Flutter versions.

## Not verified yet

- Running the app on a 16 KB emulator image (the real proof that nothing loads at the wrong alignment).
- The AAB path: `bundletool build-apks` and checking the split APKs it makes.
