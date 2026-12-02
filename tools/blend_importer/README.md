# Standalone .blend Importer

A self-contained reader for Blender's native `.blend` files. It is designed to be embedded or copied into unrelated applications without requiring Blender or its Python API.

## Goals

- Parse Blender files directly, independently of a Blender installation.
- Follow Blender's file-format behavior while maintaining an independent implementation.
- Decode file headers, BHead blocks, SDNA schemas, and eventually datablock relationships.
- Expose application-neutral data for consuming applications and renderers.
- Preserve unrecognized data where practical instead of silently discarding it.

## Planned data coverage

- Mesh geometry, topology, normals, UV maps, color attributes, and other mesh attributes.
- Shape keys and deformation data.
- Armatures, bones, skinning weights, and animation.
- Materials and shader graphs, including PBR properties: base color, alpha, metallic, roughness, normals, AO, emission, transmission, IOR, and subsurface.
- Images, textures, texture-coordinate mappings, and external or packed resources.
- Objects, transforms, collections, scenes, cameras, lights, curves, and other useful datablocks.

Material properties and graph connections will be represented as neutral data. The consuming application chooses how to map them into its own rendering system.

## Current implementation

The package currently includes:

- Header parsing for 32-bit/64-bit and little-/big-endian files.
- File input from bytes, file-like objects, strings, and `pathlib.Path`/other path-like objects.
- BHead block iteration with bounds checks.
- Embedded SDNA table parsing.
- Initial SDNA layout calculation and typed scalar/array/pointer decoding.
- BHead structure-array decoding using each block's SDNA index and record count.
- ABI-width-aware decoding of C `long` and `unsigned long` fields using the widths embedded in SDNA.
- A generic datablock index for grouping block codes, resolving pointer addresses, and lazily caching decoded records.
- Initial ID datablock discovery: extracts the two-character ID type code, user-facing name, struct name, record address, and complete decoded fields.

Example:

```python
from blend_importer import open_blend

blend = open_blend("model.blend")
print(blend.version_string)
print(len(blend.blocks))
print(blend.sdna.types if blend.sdna else None)

# When the file includes SDNA, create a decoder and address index:
if blend.sdna is not None:
    decoder = blend.create_decoder()  # uses this file's pointer width and byte order
    data_index = blend.data_index()
    for datablock in data_index.id_records(decoder):
        print(datablock.id_code, datablock.name, hex(datablock.address))
```

Use `blend.create_decoder()` to obtain a decoder configured for the file's pointer width and endianness, and `blend.data_index()` to create its block/address index. `data_index.id_records(decoder)` discovers top-level records embedding Blender's `ID` struct and returns `IDRecord` values. Each record includes its BHead code, SDNA struct name, memory address, two-character ID code, decoded name, and complete decoded fields. This is an initial generic ID layer, not yet a complete semantic importer: object-to-data relationships, mesh geometry, material graphs, linked-library handling, and type-specific extraction remain future work. Pointer values are represented as `PointerRef` objects and can be looked up through the generic index. Records are decoded lazily and cached per block/decoder, and the cache can be cleared explicitly.

## Design constraints

- No dependency on `bpy`, Blender executables, or a running Blender process.
- Keep binary decoding, SDNA interpretation, datablock reconstruction, and high-level extraction separate.
- Handle endianness, pointer width, file versions, and malformed input explicitly.
- Keep this tool isolated under `tools/blend_importer/`.

## Validation status

Synthetic unit tests cover the container, SDNA tables, and initial typed decoding. A GitHub Actions workflow runs the importer unit suite on pushes and pull requests that change this tool. The tests have not yet been validated against real `.blend` fixtures from multiple Blender versions. SDNA layout and ABI assumptions must be validated against such fixtures before claiming broad compatibility.

## Licensing and required public credit

The importer is licensed under the **Nunfulwere Public Credit License**, a
custom permissive license based on MIT with an additional mandatory
public-attribution condition. See [LICENSE](LICENSE).

If you publicly release, distribute, publish, or make available a product,
application, service, project, or other work incorporating this importer or a
substantial portion of it, you must provide a clear public credit identifying
**Nunfulwere** and **Blender-kit**, with a link to
https://github.com/Nunfulwere/Blender-kit. The credit may appear in the
product's credits or acknowledgements, documentation, public project page, or
an equivalent public credits page.

Suggested importer-specific credit:

> Uses the Blender-kit .blend importer by Nunfulwere:
> https://github.com/Nunfulwere/Blender-kit

Private, internal, or personal use that is not made available to the public
does not by itself trigger the public-credit condition. This is a custom
license, not the unmodified standard MIT License.

## Browser test lab

Use the [Blender-kit Importer Test Lab](https://nunfulwere.github.io/Blender-kit/) to try real `.blend` files in a browser. It runs this package client-side through Pyodide and currently checks the container, embedded SDNA, typed record decoding, and generic ID datablock discovery.

The selected file stays in the browser; it is not uploaded to the Pages site. The browser UI limit is 32 MiB on Android and 128 MiB on desktop. A native Android test app is under development for larger files; see [the Android app notes](../../android/README.md). See [the lab documentation](../../pages/README.md) for coverage and deployment details. This is a development test harness, not yet a complete Blender project importer.
