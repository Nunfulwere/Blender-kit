import struct
import unittest

from blend_importer.sdna import parse_sdna


def pad4(data):
    return data + (b"\\0" * ((-len(data)) % 4))


def string_table(strings):
    data = struct.pack("<I", len(strings))
    for value in strings:
        data += value.encode("utf-8") + b"\\0"
    return pad4(data)


class SDNATests(unittest.TestCase):
    def test_reads_names_types_and_struct_members(self):
        payload = (
            b"SDNA"
            + b"NAME" + string_table(["*value"])
            + b"TYPE" + string_table(["int"])
            + b"TLEN" + struct.pack("<H", 4) + b"\\0\\0"
            + b"STRC" + struct.pack("<I", 1)
            + struct.pack("<HH", 0, 1)
            + struct.pack("<HH", 0, 0)
        )
        schema = parse_sdna(payload)
        self.assertEqual(schema.names, ("*value",))
        self.assertEqual(schema.types, ("int",))
        self.assertEqual(schema.type_lengths, (4,))
        self.assertEqual(len(schema.structs), 1)
        member = schema.structs[0].members[0]
        self.assertEqual(member.name, "value")
        self.assertTrue(member.pointer)
        self.assertEqual(member.type_name, "int")


if __name__ == "__main__":
    unittest.main()
