import struct
import tempfile
import unittest
from pathlib import Path

from blend_importer import InvalidBlendFileError, open_blend
from blend_importer.binary import parse_header
from blend_importer.blocks import iter_bheads


def make_header(pointer=b"-", endian=b"v", version=b"400"):
    return b"BLENDER" + pointer + endian + version


def make_block(code, payload=b"", pointer_size=8, endian="<", sdna=0, count=0):
    address = (0x1234).to_bytes(pointer_size, "little" if endian == "<" else "big")
    return (
        code.encode("ascii")
        + struct.pack(endian + "I", len(payload))
        + address
        + struct.pack(endian + "II", sdna, count)
        + payload
    )


class HeaderTests(unittest.TestCase):
    def test_little_endian_64_bit_header(self):
        header = parse_header(make_header())
        self.assertEqual(header.pointer_size, 8)
        self.assertEqual(header.byte_order, "little")
        self.assertEqual(header.version, 400)

    def test_big_endian_32_bit_header(self):
        header = parse_header(make_header(b"_", b"V", b"293"))
        self.assertEqual(header.pointer_size, 4)
        self.assertEqual(header.byte_order, "big")
        self.assertEqual(header.version, 293)

    def test_invalid_signature_is_rejected(self):
        with self.assertRaises(InvalidBlendFileError):
            parse_header(b"NOTBLENDER!")

    def test_invalid_version_is_rejected(self):
        with self.assertRaises(InvalidBlendFileError):
            parse_header(make_header(version=b"4x0"))


class BlockTests(unittest.TestCase):
    def test_iterates_blocks_and_stops_at_end(self):
        data = (
            make_header()
            + make_block("TEST", b"abc")
            + make_block("ENDB")
        )
        header = parse_header(data)
        blocks = tuple(iter_bheads(data, header))
        self.assertEqual([b.code for b in blocks], ["TEST", "ENDB"])
        self.assertEqual(bytes(blocks[0].data), b"abc")
        self.assertEqual(blocks[0].old_address, 0x1234)

    def test_open_blend_without_schema(self):
        data = make_header() + make_block("ENDB")
        blend = open_blend(data)
        self.assertEqual(blend.version_string, "4.00")
        self.assertIsNone(blend.sdna)
        self.assertEqual(len(blend.blocks), 1)

    def test_open_blend_from_pathlib_path(self):
        data = make_header() + make_block("ENDB")
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "minimal.blend"
            path.write_bytes(data)
            blend = open_blend(path)
            self.assertEqual(blend.version_string, "4.00")
            self.assertEqual(len(blend.blocks), 1)


if __name__ == "__main__":
    unittest.main()
