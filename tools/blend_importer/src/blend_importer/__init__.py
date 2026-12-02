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

__all__ = [
    "BlendFile",
    "BlendDataIndex",
    "BlendImportError",
    "BoundsError",
    "InvalidBlendFileError",
    "UnsupportedBlendFeatureError",
    "open_blend",
]

__version__ = "0.1.0"
