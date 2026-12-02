import struct
import unittest

from blend_importer.blocks import BHead
from blend_importer.datablocks import BlendDataIndex
from blend_importer.decode import PointerRef, StructDecoder
from blend_importer.layout import SDNALayout
from blend_importer.sdna import SDNA, SDNAMember, SDNAStruct


class FakeBlendFile:
    def __init__(self, blocks):
        self.blocks = tuple(blocks)


class DatablockIndexTests(unittest.TestCase):
    def test_pointer_lookup_and_decode(self):
        names = ("value",)
        types = ("int", "Example")
        lengths = (4, 4)
        member = SDNAMember(0, 0, "int", "value", False, ())
        schema = SDNA(names, types, lengths, (SDNAStruct(1, "Example", (member,)),))
        payload = struct.pack("<i", 123)
        block = BHead("DATA", 4, 0x3000, 0, 1, 0, 0, memoryview(payload))
        index = BlendDataIndex(FakeBlendFile([block]))
        decoder = StructDecoder(SDNALayout(schema, 8), "<")
        self.assertEqual(index.blocks("DATA"), (block,))
        first = index.decode_pointer(PointerRef(0x3000), decoder)
        second = index.decode_pointer(PointerRef(0x3000), decoder)
        self.assertEqual(first, {"value": 123})
        self.assertIs(first, second)
        self.assertIsNone(index.decode_pointer(PointerRef(0), decoder))
        index.clear_cache()
        self.assertEqual(index.decode_pointer(PointerRef(0x3000), decoder), {"value": 123})
        self.assertIsNot(first, index.decode_pointer(PointerRef(0x3000), decoder))


if __name__ == "__main__":
    unittest.main()
