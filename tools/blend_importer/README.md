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
- BHead block iteration with bounds checks.
- Embedded SDNA table parsing.
- Initial SDNA layout calculation and typed scalar/array/pointer decoding.
- BHead structure-array decoding using each block's SDNA index and record count.
- A generic datablock index for grouping block codes, resolving pointer addresses, and lazily caching decoded records.

Example:

```python
from blend_importer import open_blend

blend = open_blend("model.blend")
print(blend.version_string)
print(len(blend.blocks))
print(blend.sdna.types if blend.sdna else None)
```

The typed decoder and datablock index are low-level foundations, not yet a complete semantic importer. Pointer values are represented as `PointerRef` objects and can be looked up through the generic index. Records are decoded lazily and cached per block/decoder, and the cache can be cleared explicitly. Full object/mesh/material relationships, linked-library handling, and semantic extraction remain future work.

## Design constraints

- No dependency on `bpy`, Blender executables, or a running Blender process.
- Keep binary decoding, SDNA interpretation, datablock reconstruction, and high-level extraction separate.
- Handle endianness, pointer width, file versions, and malformed input explicitly.
- Keep this tool isolated under `tools/blend_importer/`.

## Validation status

Synthetic unit tests cover the container, SDNA tables, and initial typed decoding. They have not yet been run against real `.blend` fixtures from multiple Blender versions. SDNA layout and ABI assumptions must be validated against such fixtures before claiming broad compatibility.

## Licensing and attribution

This standalone importer is licensed under the MIT License; see [LICENSE](LICENSE). If you use or redistribute this importer, retain its copyright notice and the MIT license text. The main Blender-kit repository is licensed separately under Apache-2.0. The importer subdirectory has its own MIT license, which applies to this importer rather than changing the license of the rest of the repository.

Blender's public source and file-format behavior may be studied as a technical reference. This project is independently implemented and does not intentionally copy Blender source code.
