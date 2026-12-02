"""Exceptions raised by the standalone .blend reader."""

class BlendImportError(Exception):
    """Base class for importer errors."""


class InvalidBlendFileError(BlendImportError):
    """The input does not have a valid or supported .blend structure."""


class UnsupportedBlendFeatureError(BlendImportError):
    """A valid file feature is not supported by this parser version."""


class BoundsError(InvalidBlendFileError):
    """A file-controlled offset or length exceeds configured safety bounds."""
