# Blender-kit Android Test Lab

Native Android direction for testing real Blender files on phones.

## Build

The GitHub Actions workflow at .github/workflows/build-android-apk.yml builds a debug APK. Download the blender-kit-android-debug artifact from a successful workflow run and install it on Android.

The app uses Android's Storage Access Framework. The user chooses a file from Downloads or another document provider. It does not need broad storage permission and does not upload the file.

## Current milestone: streaming container scan

Version 0.1.0 reads the 12-byte Blender header, detects pointer width and byte order, then walks BHead blocks sequentially. Payloads are skipped rather than copied into one giant byte array, except the embedded DNA1 schema, which is read with a 64 MiB safety ceiling and decoded into SDNA names, types, type sizes, structures, and member fields. There is no arbitrary 32 MiB cap. The scanner displays the first 120 blocks and key Blender structure fields.

This is a first native milestone, not a complete importer. It does not yet reconstruct datablocks, import geometry/materials/animation, or render a 3D preview. Those are subsequent milestones. Parsing is CPU work; GPU acceleration belongs to the future 3D preview/rendering layer, not binary parsing.

## Device limitations

Removing the browser's 32 MiB cap does not mean every file of any size will work on every phone. Available storage, document-provider behavior, CPU speed, Android process limits, and file validity still matter. The scan runs off the UI thread and reads the input as a stream.

## Architecture

- Kotlin native Android shell and file picker.
- Streaming binary reader for large files.
- Port the standalone importer into a native-friendly core, keeping format logic separate from Android UI.
- Add GPU-backed preview only after geometry extraction exists.

## License and credit

This app is part of Blender-kit and uses the repository's custom Nunfulwere Public Credit License. See the root LICENSE. Public releases must carry the required public credit.
