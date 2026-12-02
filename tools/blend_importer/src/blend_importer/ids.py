"""Application-neutral identification of Blender ID datablock records."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class IDRecord:
    """A decoded Blender ID-bearing record without engine-specific conversion.

    fields retains the complete decoded SDNA record. raw_name is Blender's ID
    name including its two-character type prefix; name omits that prefix.
    """

    block_code: str
    struct_name: str
    address: int
    id_code: str
    name: str
    raw_name: str
    fields: dict[str, Any]


def make_id_record(block, struct_name: str, record_index: int,
                   record_size: int, fields: dict[str, Any]) -> IDRecord | None:
    """Build an IDRecord when a decoded SDNA record contains a valid ID.name."""
    id_fields = fields.get("id")
    if not isinstance(id_fields, dict):
        return None
    name_values = id_fields.get("name")
    if not isinstance(name_values, (list, tuple)):
        return None
    try:
        raw_bytes = bytes(int(value) & 0xFF for value in name_values)
    except (TypeError, ValueError):
        return None
    raw_bytes = raw_bytes.split(b"\0", 1)[0]
    if len(raw_bytes) < 2:
        return None
    raw_name = raw_bytes.decode("utf-8", errors="replace")
    id_code = raw_bytes[:2].decode("ascii", errors="replace")
    name = raw_bytes[2:].decode("utf-8", errors="replace")
    return IDRecord(
        block_code=block.code,
        struct_name=struct_name,
        address=block.old_address + record_index * record_size,
        id_code=id_code,
        name=name,
        raw_name=raw_name,
        fields=fields,
    )
