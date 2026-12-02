"""Bounded binary primitives for Blender's .blend container format."""

from __future__ import annotations

from dataclasses import dataclass
import gzip
import io
import os
import struct
from typing import BinaryIO

from .errors import BoundsError, InvalidBlendFileError

HEADER_SIZE = 12
DEFAULT_MAX_FILE_SIZE = 2 * 1024 * 1024 * 1024


@dataclass(frozen=True)
class BlendHeader:
    pointer_size: int
    byte_order: str
    version: int
    raw: bytes

    @property
    def endian_prefix(self) -> str:
        return "<" if self.byte_order == "little" else ">"


def _read_all(source: bytes | bytearray | memoryview | str | os.PathLike[str] | BinaryIO,
              max_file_size: int) -> bytes:
    if isinstance(source, (bytes, bytearray, memoryview)):
        data = bytes(source)
    elif isinstance(source, (str, os.PathLike)):
        with open(os.fspath(source), "rb") as handle:
            data = handle.read(max_file_size + 1)
    else:
        data = source.read(max_file_size + 1)
    if len(data) > max_file_size:
        raise BoundsError(f"Input exceeds configured limit ({max_file_size} bytes)")
    # Blender files may be gzip-compressed. Decompress with an output cap.
    if data.startswith(b"\x1f\x8b"):
        try:
            with gzip.GzipFile(fileobj=io.BytesIO(data)) as gz:
                data = gz.read(max_file_size + 1)
        except (OSError, EOFError) as exc:
            raise InvalidBlendFileError(f"Invalid gzip-compressed .blend: {exc}") from exc
        if len(data) > max_file_size:
            raise BoundsError("Decompressed .blend exceeds configured size limit")
    return data


def parse_header(data: bytes) -> BlendHeader:
    if len(data) < HEADER_SIZE:
        raise InvalidBlendFileError("File is shorter than the 12-byte Blender header")
    raw = data[:HEADER_SIZE]
    if raw[:7] != b"BLENDER":
        raise InvalidBlendFileError("Missing BLENDER file signature")
    pointer_code, endian_code, version_text = raw[7:8], raw[8:9], raw[9:12]
    if pointer_code == b"-":
        pointer_size = 8
    elif pointer_code == b"_":
        pointer_size = 4
    else:
        raise InvalidBlendFileError(f"Unknown pointer-size marker: {pointer_code!r}")
    if endian_code == b"v":
        byte_order = "little"
    elif endian_code == b"V":
        byte_order = "big"
    else:
        raise InvalidBlendFileError(f"Unknown byte-order marker: {endian_code!r}")
    if not version_text.isdigit():
        raise InvalidBlendFileError(f"Invalid Blender version marker: {version_text!r}")
    return BlendHeader(pointer_size, byte_order, int(version_text), raw)


class BinaryReader:
    """A cursor over immutable bytes with explicit bounds checks."""

    def __init__(self, data: bytes, endian_prefix: str = "<", offset: int = 0):
        self.data = data
        self.endian_prefix = endian_prefix
        self.offset = offset

    def require(self, size: int) -> None:
        if size < 0 or self.offset < 0 or self.offset + size > len(self.data):
            raise BoundsError(
                f"Read out of bounds at {self.offset} for {size} bytes "
                f"(buffer size {len(self.data)})"
            )

    def read(self, size: int) -> bytes:
        self.require(size)
        start = self.offset
        self.offset += size
        return self.data[start:self.offset]

    def unpack(self, fmt: str):
        full_fmt = self.endian_prefix + fmt
        size = struct.calcsize(full_fmt)
        self.require(size)
        result = struct.unpack_from(full_fmt, self.data, self.offset)
        self.offset += size
        return result

    def read_uint(self, size: int) -> int:
        if size not in (1, 2, 4, 8):
            raise ValueError("Integer width must be 1, 2, 4, or 8")
        return int.from_bytes(self.read(size), "little" if self.endian_prefix == "<" else "big")


def load_blend_bytes(source, max_file_size: int = DEFAULT_MAX_FILE_SIZE) -> tuple[bytes, BlendHeader]:
    data = _read_all(source, max_file_size)
    header = parse_header(data)
    return data, header
