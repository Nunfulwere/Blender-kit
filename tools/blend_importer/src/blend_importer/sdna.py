"""Parser for Blender's embedded SDNA schema (DNA1 block)."""

from __future__ import annotations

from dataclasses import dataclass

from .binary import BinaryReader
from .errors import InvalidBlendFileError, BoundsError

MAX_SCHEMA_ITEMS = 1_000_000


@dataclass(frozen=True)
class SDNAMember:
    type_index: int
    name_index: int
    type_name: str
    name: str
    pointer: bool
    array_dimensions: tuple[int, ...]


@dataclass(frozen=True)
class SDNAStruct:
    type_index: int
    type_name: str
    members: tuple[SDNAMember, ...]


@dataclass(frozen=True)
class SDNA:
    names: tuple[str, ...]
    types: tuple[str, ...]
    type_lengths: tuple[int, ...]
    structs: tuple[SDNAStruct, ...]


def _align4(reader: BinaryReader) -> None:
    reader.offset = (reader.offset + 3) & ~3
    if reader.offset > len(reader.data):
        raise BoundsError("SDNA alignment exceeds DNA1 block")


def _read_c_string(reader: BinaryReader) -> str:
    chars = bytearray()
    while True:
        byte = reader.read(1)
        if byte == b"\\0":
            break
        chars.extend(byte)
        if len(chars) > 65536:
            raise BoundsError("SDNA string exceeds 64 KiB")
    return chars.decode("utf-8", errors="replace")


def _read_string_table(reader: BinaryReader, label: str) -> tuple[str, ...]:
    (count,) = reader.unpack("I")
    if count > MAX_SCHEMA_ITEMS:
        raise BoundsError(f"SDNA {label} count exceeds safety limit")
    return tuple(_read_c_string(reader) for _ in range(count))


def _array_dimensions(member_name: str) -> tuple[int, ...]:
    dims = []
    pos = 0
    while True:
        left = member_name.find("[", pos)
        if left < 0:
            break
        right = member_name.find("]", left + 1)
        if right < 0:
            raise InvalidBlendFileError(f"Malformed SDNA array member: {member_name}")
        value = member_name[left + 1:right]
        if not value.isdigit() or int(value) <= 0:
            raise InvalidBlendFileError(f"Invalid SDNA array dimension: {member_name}")
        dims.append(int(value))
        pos = right + 1
    return tuple(dims)


def _is_pointer(member_name: str) -> bool:
    return member_name.lstrip().startswith("*")


def _clean_member_name(member_name: str) -> str:
    name = member_name.strip()
    while name.startswith("*"):
        name = name[1:]
    return name.split("[", 1)[0].strip()


def parse_sdna(payload: bytes | memoryview, endian_prefix: str = "<") -> SDNA:
    reader = BinaryReader(bytes(payload), endian_prefix)
    if reader.read(4) != b"SDNA":
        raise InvalidBlendFileError("DNA1 block does not begin with SDNA")
    if reader.read(4) != b"NAME":
        raise InvalidBlendFileError("SDNA NAME section missing")
    names = _read_string_table(reader, "name")
    _align4(reader)
    if reader.read(4) != b"TYPE":
        raise InvalidBlendFileError("SDNA TYPE section missing")
    types = _read_string_table(reader, "type")
    _align4(reader)
    if reader.read(4) != b"TLEN":
        raise InvalidBlendFileError("SDNA TLEN section missing")
    if len(types) > MAX_SCHEMA_ITEMS:
        raise BoundsError("SDNA type count exceeds safety limit")
    type_lengths = tuple(reader.unpack("H")[0] for _ in types)
    _align4(reader)
    if reader.read(4) != b"STRC":
        raise InvalidBlendFileError("SDNA STRC section missing")
    (struct_count,) = reader.unpack("I")
    if struct_count > MAX_SCHEMA_ITEMS:
        raise BoundsError("SDNA struct count exceeds safety limit")

    structs = []
    for _ in range(struct_count):
        type_index, member_count = reader.unpack("HH")
        if type_index >= len(types):
            raise InvalidBlendFileError("SDNA struct type index is out of range")
        if member_count > MAX_SCHEMA_ITEMS:
            raise BoundsError("SDNA member count exceeds safety limit")
        members = []
        for _ in range(member_count):
            member_type_index, name_index = reader.unpack("HH")
            if member_type_index >= len(types) or name_index >= len(names):
                raise InvalidBlendFileError("SDNA member index is out of range")
            raw_name = names[name_index]
            members.append(SDNAMember(
                type_index=member_type_index,
                name_index=name_index,
                type_name=types[member_type_index],
                name=_clean_member_name(raw_name),
                pointer=_is_pointer(raw_name),
                array_dimensions=_array_dimensions(raw_name),
            ))
        structs.append(SDNAStruct(type_index, types[type_index], tuple(members)))

    return SDNA(names, types, type_lengths, tuple(structs))
