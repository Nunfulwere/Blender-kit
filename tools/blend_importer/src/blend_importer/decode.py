"""Typed decoding primitives for SDNA-described Blender blocks."""
from __future__ import annotations

from bisect import bisect_right
from dataclasses import dataclass
import struct
from typing import Any

from .errors import BoundsError, InvalidBlendFileError
from .layout import SDNALayout, StructLayout


@dataclass(frozen=True)
class PointerRef:
    """An unresolved Blender address; resolution is handled by AddressMap."""
    address: int


@dataclass(frozen=True)
class RawValue:
    """Bytes retained when a type has no known scalar interpretation."""
    type_name: str
    data: bytes


class StructDecoder:
    """Decode one SDNA structure while preserving unknown values."""

    _FORMATS = {
        "char": "b", "signed char": "b", "uchar": "B", "unsigned char": "B",
        "short": "h", "short int": "h", "ushort": "H", "unsigned short": "H",
        "int": "i", "int32_t": "i", "uint": "I", "unsigned int": "I",
        "long long": "q", "int64_t": "q",
        "ulong long": "Q", "unsigned long long": "Q", "uint64_t": "Q",
        "float": "f", "double": "d", "bool": "B",
    }

    def __init__(self, layout: SDNALayout, endian_prefix: str = "<"):
        if endian_prefix not in ("<", ">"):
            raise ValueError("endian_prefix must be '<' or '>'")
        self.layout = layout
        self.endian_prefix = endian_prefix

    def decode(self, data: bytes | memoryview, struct_type: int | str,
               offset: int = 0) -> dict[str, Any]:
        if isinstance(struct_type, str):
            matches = [s for s in self.layout.sdna.structs if s.type_name == struct_type]
            if len(matches) != 1:
                raise InvalidBlendFileError(f"Expected one SDNA struct named {struct_type!r}")
            struct = matches[0]
        else:
            try:
                struct = self.layout._struct_by_type[struct_type]
            except KeyError as exc:
                raise InvalidBlendFileError(f"No SDNA struct for type index {struct_type}") from exc
        view = memoryview(data)
        struct_layout = self.layout.struct_layout(struct)
        if offset < 0 or offset + struct_layout.size > len(view):
            raise BoundsError("Structure extends beyond block payload")
        return self._decode_struct(view, offset, struct_layout)

    def decode_block(self, block) -> list[dict[str, Any]]:
        """Decode the structure records stored in one BHead payload."""
        if block.sdna_index < 0 or block.sdna_index >= len(self.layout.sdna.structs):
            raise InvalidBlendFileError("BHead SDNA index is out of range")
        struct_info = self.layout.sdna.structs[block.sdna_index]
        struct_layout = self.layout.struct_layout(struct_info)
        if block.count < 0 or block.count * struct_layout.size > block.length:
            raise BoundsError("BHead structure count exceeds its payload")
        view = memoryview(block.data)
        return [
            self._decode_struct(view, index * struct_layout.size, struct_layout)
            for index in range(block.count)
        ]

    def _decode_struct(self, view: memoryview, base: int,
                       struct_layout: StructLayout) -> dict[str, Any]:
        result: dict[str, Any] = {}
        for field in struct_layout.members:
            member = field.member
            start = base + field.offset
            count = 1
            for dimension in member.array_dimensions:
                count *= dimension
            values = [
                self._decode_value(view[start + i * (field.size // count):
                                        start + (i + 1) * (field.size // count)],
                                   member.type_index, member.pointer)
                for i in range(count)
            ]
            value: Any = values if member.array_dimensions else values[0]
            key = member.name or f"member_{len(result)}"
            if key in result:
                key = f"{key}_{len(result)}"
            result[key] = value
        return result

    def _decode_value(self, raw: memoryview, type_index: int, pointer: bool) -> Any:
        if pointer:
            address = int.from_bytes(raw, "little" if self.endian_prefix == "<" else "big")
            return PointerRef(address)
        type_name = self.layout.sdna.types[type_index]
        nested_struct = self.layout._struct_by_type.get(type_index)
        if nested_struct is not None:
            return self._decode_struct(raw, 0, self.layout.struct_layout(nested_struct))
        fmt = self._scalar_format(type_name, len(raw))
        if fmt is not None and struct.calcsize(self.endian_prefix + fmt) == len(raw):
            return struct_module_unpack(self.endian_prefix + fmt, raw)
        if type_name in ("void",):
            return RawValue(type_name, bytes(raw))
        return RawValue(type_name, bytes(raw))

    @classmethod
    def _scalar_format(cls, type_name: str, width: int) -> str | None:
        # C long follows the ABI used to write the file, not the host Python ABI.
        if type_name == "long":
            return {4: "i", 8: "q"}.get(width)
        if type_name in ("ulong", "unsigned long"):
            return {4: "I", 8: "Q"}.get(width)
        return cls._FORMATS.get(type_name)


def struct_module_unpack(fmt: str, raw: memoryview) -> Any:
    values = struct.unpack(fmt, raw)
    return values[0] if len(values) == 1 else values


class AddressMap:
    """Index BHead payload address ranges and resolve pointers without recursion."""

    def __init__(self, blocks):
        self._ranges = sorted(
            ((block.old_address, block.old_address + block.length, block)
             for block in blocks if block.old_address and block.length),
            key=lambda item: (item[0], item[1]),
        )
        self._starts = [item[0] for item in self._ranges]

    def locate(self, address: int):
        if address == 0:
            return None
        # Find the last range whose start is not greater than the address.
        index = bisect_right(self._starts, address) - 1
        if index < 0:
            return None
        start, end, block = self._ranges[index]
        if start <= address < end:
            return block, address - start
        return None

    def resolve(self, pointer: PointerRef):
        """Return (BHead, byte offset), or None for null/unmapped addresses."""
        return self.locate(pointer.address)
