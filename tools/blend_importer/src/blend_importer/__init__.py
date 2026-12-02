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

__all__ = [
    "BlendFile",
    "BlendImportError",
    "BoundsError",
    "InvalidBlendFileError",
    "UnsupportedBlendFeatureError",
    "open_blend",
]

__version__ = "0.1.0"
