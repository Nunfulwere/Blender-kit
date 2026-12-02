import struct
import unittest

from blend_importer.decode import AddressMap, PointerRef, StructDecoder
from blend_importer.layout import SDNALayout
from blend_importer.sdna import SDNA, SDNAMember, SDNAStruct
from blend_importer.blocks import BHead


class TypedDecodeTests(unittest.TestCase):
    def setUp(self):
        names = ("value", "ratio", "*target", "pair[2]")
        types = ("int", "float", "void", "Example")
        lengths = (4, 4, 8, 24)
        members = (
            SDNAMember(0, 0, "int", "value", False, ()),
            SDNAMember(1, 1, "float", "ratio", False, ()),
            SDNAMember(2, 2, "void", "target", True, ()),
            SDNAMember(0, 3, "int", "pair", False, (2,)),
        )
        self.sdna = SDNA(names, types, lengths, (SDNAStruct(3, "Example", members),))

    def test_decode_scalars_array_and_pointer(self):
        layout = SDNALayout(self.sdna, 8)
        decoder = StructDecoder(layout, "<")
        payload = struct.pack("<ifQii", 42, 0.5, 0x1234, 7, 9)
        result = decoder.decode(payload, "Example")
        self.assertEqual(result["value"], 42)
        self.assertAlmostEqual(result["ratio"], 0.5)
        self.assertEqual(result["target"], PointerRef(0x1234))
        self.assertEqual(result["pair"], [7, 9])

    def test_address_map(self):
        block = BHead("DATA", 8, 0x1000, 0, 1, 0, 0, memoryview(b"abcdefgh"))
        found = AddressMap([block]).resolve(PointerRef(0x1003))
        self.assertEqual(found, (block, 3))
        self.assertIsNone(AddressMap([block]).resolve(PointerRef(0)))


if __name__ == "__main__":
    unittest.main()
