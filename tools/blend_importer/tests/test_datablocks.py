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

    def test_extracts_id_records_without_engine_specific_conversion(self):
        names = ("name[8]", "id")
        types = ("char", "ID", "Object")
        lengths = (1, 8, 8)
        id_member = SDNAMember(0, 0, "char", "name", False, (8,))
        object_id_member = SDNAMember(1, 1, "ID", "id", False, ())
        schema = SDNA(
            names,
            types,
            lengths,
            (
                SDNAStruct(1, "ID", (id_member,)),
                SDNAStruct(2, "Object", (object_id_member,)),
            ),
        )
        payload = b"OBCube\0\0"
        block = BHead("OB", len(payload), 0x5000, 1, 1, 0, 0, memoryview(payload))
        index = BlendDataIndex(FakeBlendFile([block]))
        decoder = StructDecoder(SDNALayout(schema, 8), "<")

        records = index.id_records(decoder)

        self.assertEqual(len(records), 1)
        self.assertEqual(records[0].block_code, "OB")
        self.assertEqual(records[0].struct_name, "Object")
        self.assertEqual(records[0].address, 0x5000)
        self.assertEqual(records[0].id_code, "OB")
        self.assertEqual(records[0].name, "Cube")
        self.assertEqual(records[0].raw_name, "OBCube")
        self.assertEqual(records[0].fields["id"]["name"][:6], [79, 66, 67, 117, 98, 101])


if __name__ == "__main__":
    unittest.main()
