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

    def test_decode_bhead(self):
        payload = struct.pack("<ifQii", 5, 1.25, 0, 2, 3)
        block = BHead("DATA", len(payload), 0x2000, 0, 1, 0, 0, memoryview(payload))
        decoded = StructDecoder(SDNALayout(self.sdna, 8), "<").decode_block(block)
        self.assertEqual(len(decoded), 1)
        self.assertEqual(decoded[0]["value"], 5)
        self.assertEqual(decoded[0]["pair"], [2, 3])

    def test_decode_long_uses_embedded_type_width(self):
        for width, fmt, expected in ((4, "i", -123456), (8, "q", -9876543210)):
            with self.subTest(width=width):
                names = ("value",)
                types = ("long", "LongValue")
                lengths = (width, width)
                member = SDNAMember(0, 0, "long", "value", False, ())
                sdna = SDNA(names, types, lengths, (SDNAStruct(1, "LongValue", (member,)),))
                decoder = StructDecoder(SDNALayout(sdna, 8), "<")
                self.assertEqual(decoder.decode(struct.pack("<" + fmt, expected), "LongValue")["value"], expected)

    def test_decode_unsigned_long_uses_embedded_type_width(self):
        for width, fmt, expected in ((4, "I", 4000000000), (8, "Q", 2**63 + 5)):
            with self.subTest(width=width):
                names = ("value",)
                types = ("unsigned long", "UnsignedLongValue")
                lengths = (width, width)
                member = SDNAMember(0, 0, "unsigned long", "value", False, ())
                sdna = SDNA(names, types, lengths, (SDNAStruct(1, "UnsignedLongValue", (member,)),))
                decoder = StructDecoder(SDNALayout(sdna, 8), "<")
                self.assertEqual(decoder.decode(struct.pack("<" + fmt, expected), "UnsignedLongValue")["value"], expected)

    def test_address_map(self):
        block = BHead("DATA", 8, 0x1000, 0, 1, 0, 0, memoryview(b"abcdefgh"))
        found = AddressMap([block]).resolve(PointerRef(0x1003))
        self.assertEqual(found, (block, 3))
        self.assertIsNone(AddressMap([block]).resolve(PointerRef(0)))


if __name__ == "__main__":
    unittest.main()
