# Blender Importer Test Lab

The public test lab is deployed with GitHub Pages:

https://nunfulwere.github.io/Blender-kit/

## What it does

The page runs the standalone Python importer in-browser using Pyodide. It currently reports:

- Blender header version, pointer width, and byte order
- BHead block inventory
- Embedded SDNA name, type, and struct counts
- Generic ID-bearing datablocks and their names/addresses
- Parser exceptions for files the current implementation cannot read

## Privacy and limits

The selected file is read using the browser File API and written into the in-browser Python virtual filesystem. It is not sent to the GitHub Pages site or an application backend. The page does download Pyodide and the public importer source code.

The UI limit is 32 MiB on Android and 128 MiB on desktop. Browser memory availability may impose a lower practical limit on some devices. Test with copies of important files and avoid treating a successful container parse as proof of complete Blender project support.

## Deploying

The workflow `.github/workflows/deploy-test-lab.yml` publishes the `pages/` directory. In repository Settings → Pages, choose **GitHub Actions** as the deployment source. A manual run is also available through the Actions tab.

## Current coverage

The lab exercises header parsing, BHead traversal, SDNA parsing, typed record decoding, and generic ID name extraction. Object relationships, mesh geometry, shader/material graphs, texture data, armatures, animation, and complete scene reconstruction remain future milestones.


## Android use

1. Open the Pages URL in Chrome or Firefox on Android.
2. Tap **Choose file** and select the `.blend` file from Downloads or another folder in the Android file picker.
3. Tap **Run importer test** and keep the browser tab open until the report appears.
4. If the browser reloads or closes, try a smaller file. The Android upload limit is 32 MiB to reduce memory pressure; this is a practical limit, not a guarantee that every device can process a file of that size.

No Android app installation, Blender installation, paid server, or account is required to use the public test page.
