# Importer tests

Tests will cover binary headers, BHead block boundaries, SDNA schema decoding, pointer reconstruction, datablock extraction, and end-to-end parsing.

Fixtures should include files from multiple Blender versions, endianness/pointer-width variants where available, and representative scenes containing meshes, shape keys, armatures, animation, images, and PBR materials.

Keep test fixtures small and redistributable. Record the Blender version and the feature each fixture is intended to exercise.
