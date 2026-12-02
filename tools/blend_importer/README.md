# Standalone .blend Importer

A self-contained reader for Blender's native `.blend` files. This tool is designed to be embedded or copied into unrelated applications without requiring Blender or its Python API.

## Goals

- Parse Blender files directly, independently of a Blender installation.
- Follow Blender's file-format behavior closely while maintaining an independent implementation.
- Decode file headers, BHead blocks, SDNA schemas, and datablock relationships.
- Expose application-neutral data rather than assuming a particular engine, renderer, or host application's object model.
- Preserve unrecognized data where practical so newer or unsupported Blender structures are not silently discarded.

## Planned data coverage

- Mesh geometry, topology, normals, UV maps, color attributes, and other mesh attributes.
- Shape keys and deformation data.
- Armatures, bones, skinning weights, and animation.
- Materials and shader graphs, including PBR properties such as base color, alpha, metallic, roughness, normal inputs, ambient occlusion, emission, transmission, IOR, and subsurface parameters.
- Images, textures, texture-coordinate mappings, and external/packed resources.
- Objects, transforms, collections, scenes, cameras, lights, curves, and other useful datablocks.

The importer will expose material properties and graph connections as neutral data. A consuming application will decide how to map them to its own rendering system.

## Design constraints

- No dependency on `bpy`, Blender executables, or a running Blender process.
- Keep binary decoding, SDNA interpretation, datablock reconstruction, and high-level extraction as separate layers.
- Handle file endianness, pointer width, supported file versions, and malformed input explicitly.
- Do not silently discard unknown blocks or fields.
- Keep this tool isolated under `tools/blend_importer/` so other Blender-kit tools can be developed independently.

## Development status

Planning and architecture. Implementation and test fixtures will be added incrementally, beginning with the binary file reader and SDNA/BHead parsing.

## Reference

The implementation may study Blender's publicly available source and file-format behavior as a technical reference. The importer will be independently written; Blender source code will not be copied into this project.
