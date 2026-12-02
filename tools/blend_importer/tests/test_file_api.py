import unittest

from types import SimpleNamespace

from blend_importer.file import BlendFile
from blend_importer.errors import InvalidBlendFileError
from blend_importer.sdna import SDNA


class BlendFileConvenienceTests(unittest.TestCase):
    def test_create_decoder_uses_file_abi(self):
        schema = SDNA((), ("int", "Example"), (4, 4), ())
        header = SimpleNamespace(pointer_size=4, endian_prefix=">")
        blend = BlendFile(header, (), schema, b"")
        decoder = blend.create_decoder()
        self.assertEqual(decoder.layout.pointer_size, 4)
        self.assertEqual(decoder.endian_prefix, ">")

    def test_create_decoder_requires_schema(self):
        header = SimpleNamespace(pointer_size=8, endian_prefix="<")
        blend = BlendFile(header, (), None, b"")
        with self.assertRaises(InvalidBlendFileError):
            blend.create_decoder()

    def test_data_index_uses_file_blocks(self):
        header = SimpleNamespace(pointer_size=8, endian_prefix="<")
        blend = BlendFile(header, (), None, b"")
        index = blend.data_index()
        self.assertEqual(index.blocks("DATA"), ())


if __name__ == "__main__":
    unittest.main()
