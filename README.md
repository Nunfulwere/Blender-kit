# Blender-kit

A toolkit for standalone tools and functionality inspired by Blender.

## License and required public credit

This repository, including its standalone .blend importer, is licensed under
the **Nunfulwere Public Credit License**, a custom permissive license based on
MIT with an additional mandatory public-attribution condition. See [LICENSE](LICENSE).

If you publicly release, distribute, publish, or make available a product,
application, service, project, or other work incorporating this repository's
software or a substantial portion of it, you must provide a clear public credit
identifying **Nunfulwere** and **Blender-kit**, with a link to this repository.
The credit may appear in the work's credits or acknowledgements, documentation,
public project/repository page, or an equivalent public credits page.

Suggested credit:

> Powered by / incorporates Blender-kit by Nunfulwere:
> https://github.com/Nunfulwere/Blender-kit

Private, internal, or personal use that is not made available to the public
does not by itself trigger the public-credit condition. This is a custom
license, not the unmodified standard MIT License or Apache-2.0.

## Importer Test Lab

The browser-based [Blender Importer Test Lab](https://nunfulwere.github.io/Blender-kit/) lets you select real `.blend` files and inspect the current parser's results without installing Blender or Python locally.

- Files are read in your browser; the selected `.blend` is not uploaded to the site.
- The lab loads the Python runtime and importer source code from public hosting.
- file-size limit: 32 MiB on Android and 128 MiB on desktop.
- Reports include header details, binary blocks, embedded SDNA counts, and currently recognized ID datablocks.
- A successful test covers only the implemented parser layers; it does not imply full mesh, material, animation, or scene import support.

**First-time Pages setup:** in the repository's GitHub Settings → Pages, set the build/deployment source to **GitHub Actions**. The `.github/workflows/deploy-test-lab.yml` workflow then publishes the `pages/` directory on pushes affecting the lab or importer source.
