"""BHead block iteration for Blender .blend files."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterator

from .binary import BlendHeader, BinaryReader
from .errors import BoundsError, InvalidBlendFileError

MAX_BLOCK_SIZE = 512 * 1024 * 1024
MAX_BLOCKS = 10_000_000


@dataclass(frozen=True)
class BHead:
    code: str
    length: int
    old_address: int
    sdna_index: int
    count: int
    header_offset: int
    data_offset: int
    data: memoryview


def iter_bheads(data: bytes, header: BlendHeader,
                max_block_size: int = MAX_BLOCK_SIZE) -> Iterator[BHead]:
    reader = BinaryReader(data, header.endian_prefix, 12)
    pointer_size = header.pointer_size
    block_header_size = 4 + 4 + pointer_size + 4 + 4
    blocks_seen = 0

    while reader.offset < len(data):
        if len(data) - reader.offset < block_header_size:
            raise InvalidBlendFileError(
                f"Truncated BHead header at byte offset {reader.offset}"
            )
        header_offset = reader.offset
        code_bytes = reader.read(4)
        try:
            code = code_bytes.decode("ascii")
        except UnicodeDecodeError as exc:
            raise InvalidBlendFileError(
                f"Non-ASCII BHead code at byte offset {header_offset}"
            ) from exc
        (length,) = reader.unpack("I")
        old_address = reader.read_uint(pointer_size)
        sdna_index, count = reader.unpack("II")

        if length > max_block_size:
            raise BoundsError(
                f"Block {code!r} length {length} exceeds limit {max_block_size}"
            )
        data_offset = reader.offset
        payload = reader.read(length)
        blocks_seen += 1
        if blocks_seen > MAX_BLOCKS:
            raise BoundsError(f"Block count exceeds limit {MAX_BLOCKS}")

        yield BHead(
            code=code,
            length=length,
            old_address=old_address,
            sdna_index=sdna_index,
            count=count,
            header_offset=header_offset,
            data_offset=data_offset,
            data=memoryview(payload),
        )
        if code == "ENDB":
            return

    raise InvalidBlendFileError("Missing ENDB block")
