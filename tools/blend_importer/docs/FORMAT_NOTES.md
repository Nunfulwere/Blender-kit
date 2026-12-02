# .blend container format notes

These notes describe the first implementation layer. They are not a complete specification of every Blender datablock.

## File header

The initial 12 bytes contain:

- `BLENDER`: seven-byte signature.
- Pointer marker: `-` for 64-bit pointers or `_` for 32-bit pointers.
- Byte-order marker: `v` for little-endian or `V` for big-endian.
- Three ASCII digits identifying the Blender file version (for example, `400`).

## BHead blocks

The file body is a sequence of BHead records. Each record contains a four-byte block code, a 32-bit payload length, an address-sized old-memory pointer, a 32-bit SDNA struct index, a 32-bit element count, and then the payload bytes. The address field width follows the file header.

The `ENDB` block terminates the sequence. The `DNA1` block contains the embedded SDNA schema used to interpret typed structures. Other block codes carry datablock or direct-data payloads.

## SDNA

The DNA1 payload describes the C-like layouts used by the file:

1. `SDNA` signature.
2. `NAME` string table.
3. `TYPE` string table.
4. `TLEN` array of 16-bit type sizes.
5. `STRC` struct definitions and their member type/name indices.

String-table and structure sections are padded to four-byte boundaries as defined by the format. Member names encode pointer markers and array dimensions.

## Implementation boundary

The current reader decodes the header, BHead records, and SDNA metadata. It does not yet reconstruct typed values, resolve pointers, interpret ID datablocks, or extract mesh/material data. Those are subsequent layers and must be implemented with version-aware layout handling.
