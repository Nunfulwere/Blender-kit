"""High-level container reader: header, BHeads, and embedded SDNA."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from .binary import BlendHeader, load_blend_bytes
from .blocks import BHead, iter_bheads
from .errors import InvalidBlendFileError
from .sdna import SDNA, parse_sdna


@dataclass(frozen=True)
class BlendFile:
    header: BlendHeader
    blocks: tuple[BHead, ...]
    sdna: SDNA | None
    raw_data: bytes

    @property
    def version_string(self) -> str:
        return f"{self.header.version // 100}.{self.header.version % 100:02d}"

    def blocks_by_code(self, code: str) -> tuple[BHead, ...]:
        return tuple(block for block in self.blocks if block.code == code)

    def create_decoder(self):
        """Create a typed SDNA decoder configured for this file's ABI."""
        if self.sdna is None:
            raise InvalidBlendFileError("This .blend file has no embedded SDNA schema")
        from .decode import StructDecoder
        from .layout import SDNALayout

        layout = SDNALayout(self.sdna, self.header.pointer_size)
        return StructDecoder(layout, self.header.endian_prefix)

    def data_index(self):
        """Build a generic block/address index for this file."""
        from .datablocks import BlendDataIndex

        return BlendDataIndex(self)


def open_blend(source: Any, *, max_file_size: int = 2 * 1024 * 1024 * 1024) -> BlendFile:
    """Read a .blend file or bytes-like object without importing Blender."""
    data, header = load_blend_bytes(source, max_file_size=max_file_size)
    blocks = tuple(iter_bheads(data, header))
    dna_blocks = [block for block in blocks if block.code == "DNA1"]
    if len(dna_blocks) > 1:
        raise InvalidBlendFileError("Multiple DNA1 schema blocks found")
    sdna = parse_sdna(dna_blocks[0].data, header.endian_prefix) if dna_blocks else None
    return BlendFile(header, blocks, sdna, data)
