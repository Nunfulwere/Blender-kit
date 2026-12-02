"""Standalone Blender .blend file importer.

This package reads the file container independently of Blender and bpy.
"""

from .errors import (
    BlendImportError,
    BoundsError,
    InvalidBlendFileError,
    UnsupportedBlendFeatureError,
)
from .file import BlendFile, open_blend
from .datablocks import BlendDataIndex
from .decode import AddressMap, PointerRef, RawValue, StructDecoder
from .layout import MemberLayout, SDNALayout, StructLayout

__all__ = [
    "BlendFile",
    "BlendDataIndex",
    "AddressMap",
    "PointerRef",
    "RawValue",
    "StructDecoder",
    "MemberLayout",
    "SDNALayout",
    "StructLayout",
    "BlendImportError",
    "BoundsError",
    "InvalidBlendFileError",
    "UnsupportedBlendFeatureError",
    "open_blend",
]

__version__ = "0.1.0"
