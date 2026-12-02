"""Generic index for Blender datablocks and their address-based references.

This layer does not assign engine-specific meaning to Blender structs. It
provides safe lookup and decoding primitives for later semantic extractors.
"""
from __future__ import annotations

from collections import defaultdict
from typing import Any

from .decode import AddressMap, PointerRef, StructDecoder
from .errors import BoundsError, InvalidBlendFileError


class BlendDataIndex:
    """Index BHeads by code and old address, with optional typed pointer decoding."""

    def __init__(self, blend_file):
        self.blend_file = blend_file
        self.by_code: dict[str, tuple] = {}
        grouped = defaultdict(list)
        for block in blend_file.blocks:
            grouped[block.code].append(block)
        self.by_code = {code: tuple(items) for code, items in grouped.items()}
        self.addresses = AddressMap(blend_file.blocks)

    def blocks(self, code: str) -> tuple:
        """Return all blocks with the requested four-character BHead code."""
        return self.by_code.get(code, ())

    def locate(self, pointer: PointerRef):
        """Return the target block and in-block byte offset, or None."""
        return self.addresses.resolve(pointer)

    def decode_pointer(self, pointer: PointerRef,
                       decoder: StructDecoder) -> dict[str, Any] | None:
        """Decode the SDNA record addressed by a pointer, if it maps to a block.

        Interior pointers are supported when they point to a record boundary.
        Pointers into the middle of a record are rejected rather than guessed.
        """
        located = self.locate(pointer)
        if located is None:
            return None
        block, offset = located
        if block.sdna_index < 0 or block.sdna_index >= len(decoder.layout.sdna.structs):
            raise InvalidBlendFileError("Target BHead has an invalid SDNA index")
        struct_info = decoder.layout.sdna.structs[block.sdna_index]
        struct_layout = decoder.layout.struct_layout(struct_info)
        if struct_layout.size <= 0 or offset % struct_layout.size:
            raise InvalidBlendFileError("Pointer does not address an SDNA record boundary")
        if offset + struct_layout.size > block.length:
            raise BoundsError("Pointer target extends beyond its BHead payload")
        return decoder.decode(block.data, struct_info.type_index, offset)
