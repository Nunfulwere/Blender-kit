"""SDNA-derived structure layouts.

Offsets are calculated from the embedded type sizes and target pointer width.
The layout is intentionally exposed as metadata so callers can inspect it;
real-file compatibility still requires fixture validation across Blender builds.
"""
from __future__ import annotations

from dataclasses import dataclass

from .errors import InvalidBlendFileError
from .sdna import SDNA, SDNAStruct, SDNAMember


@dataclass(frozen=True)
class MemberLayout:
    member: SDNAMember
    offset: int
    size: int
    alignment: int


@dataclass(frozen=True)
class StructLayout:
    struct: SDNAStruct
    size: int
    alignment: int
    members: tuple[MemberLayout, ...]


def _align(value: int, alignment: int) -> int:
    return (value + alignment - 1) // alignment * alignment


class SDNALayout:
    """Calculate member offsets for the target .blend ABI."""

    def __init__(self, sdna: SDNA, pointer_size: int):
        if pointer_size not in (4, 8):
            raise ValueError("pointer_size must be 4 or 8")
        self.sdna = sdna
        self.pointer_size = pointer_size
        self._struct_by_type = {item.type_index: item for item in sdna.structs}
        self._cache: dict[int, StructLayout] = {}
        self._active: set[int] = set()

    def type_size(self, type_index: int, pointer: bool = False) -> int:
        if pointer:
            return self.pointer_size
        if type_index < 0 or type_index >= len(self.sdna.type_lengths):
            raise InvalidBlendFileError("SDNA type index out of range")
        return self.sdna.type_lengths[type_index]

    def type_alignment(self, type_index: int, pointer: bool = False) -> int:
        if pointer:
            return self.pointer_size
        struct = self._struct_by_type.get(type_index)
        if struct is not None:
            return self.struct_layout(struct).alignment
        size = self.type_size(type_index)
        return max(1, min(size, self.pointer_size))

    def member_size(self, member: SDNAMember) -> int:
        count = 1
        for dimension in member.array_dimensions:
            count *= dimension
        return self.type_size(member.type_index, member.pointer) * count

    def struct_layout(self, struct: SDNAStruct | int) -> StructLayout:
        if isinstance(struct, int):
            try:
                struct = self._struct_by_type[struct]
            except KeyError as exc:
                raise InvalidBlendFileError(f"No SDNA struct for type index {struct}") from exc
        cached = self._cache.get(struct.type_index)
        if cached is not None:
            return cached
        if struct.type_index in self._active:
            raise InvalidBlendFileError("Recursive by-value SDNA structure")
        self._active.add(struct.type_index)
        try:
            offset = 0
            maximum_alignment = 1
            members = []
            for member in struct.members:
                alignment = self.type_alignment(member.type_index, member.pointer)
                size = self.member_size(member)
                offset = _align(offset, alignment)
                members.append(MemberLayout(member, offset, size, alignment))
                offset += size
                maximum_alignment = max(maximum_alignment, alignment)
            calculated_size = _align(offset, maximum_alignment)
            declared_size = self.sdna.type_lengths[struct.type_index]
            if calculated_size > declared_size:
                raise InvalidBlendFileError(
                    f"Calculated layout for {struct.type_name} ({calculated_size}) "
                    f"exceeds SDNA declared size ({declared_size})"
                )
            result = StructLayout(struct, declared_size, maximum_alignment, tuple(members))
            self._cache[struct.type_index] = result
            return result
        finally:
            self._active.remove(struct.type_index)
