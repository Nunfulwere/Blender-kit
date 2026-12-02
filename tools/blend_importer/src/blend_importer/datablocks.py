"""Generic index for Blender datablocks and their address-based references.

This layer does not assign engine-specific meaning to Blender structs. It
provides safe lookup, lazy record decoding, and pointer-resolution primitives.
"""
from __future__ import annotations

from bisect import bisect_right
from collections import defaultdict
from typing import Any

from .decode import AddressMap, PointerRef, StructDecoder
from .errors import BoundsError, InvalidBlendFileError


class BlendDataIndex:
    """Index BHeads and lazily decode their SDNA records on demand."""

    def __init__(self, blend_file):
        self.blend_file = blend_file
        grouped = defaultdict(list)
        for block in blend_file.blocks:
            grouped[block.code].append(block)
        self.by_code = {code: tuple(items) for code, items in grouped.items()}
        self.addresses = AddressMap(blend_file.blocks)
        self._record_cache: dict[tuple[int, StructDecoder], tuple[dict[str, Any], ...]] = {}

    def blocks(self, code: str) -> tuple:
        """Return all blocks with the requested four-character BHead code."""
        return self.by_code.get(code, ())

    def locate(self, pointer: PointerRef):
        """Return the target block and in-block byte offset, or None."""
        return self.addresses.resolve(pointer)

    def records(self, block, decoder: StructDecoder) -> tuple[dict[str, Any], ...]:
        """Decode and cache all records in a block for this decoder instance."""
        key = (id(block), decoder)
        cached = self._record_cache.get(key)
        if cached is None:
            cached = tuple(decoder.decode_block(block))
            self._record_cache[key] = cached
        return cached

    def decode_pointer(self, pointer: PointerRef,
                       decoder: StructDecoder) -> dict[str, Any] | None:
        """Resolve a pointer to its SDNA record, or return None if unmapped.

        Pointers into the middle of a record are rejected rather than guessed.
        Decoded records are cached per block and decoder, avoiding repeated
        parsing when many datablocks refer to the same BHead.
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
        record_index = offset // struct_layout.size
        records = self.records(block, decoder)
        if record_index >= len(records):
            raise BoundsError("Pointer target is outside the decoded BHead records")
        return records[record_index]

    def clear_cache(self) -> None:
        """Release decoded record dictionaries and allow them to be rebuilt."""
        self._record_cache.clear()
