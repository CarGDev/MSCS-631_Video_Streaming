import unittest

import conftest  # noqa: F401
from bitops import get_bits, join_bytes, set_bit, set_bits, split16, split32


class BitopsTest(unittest.TestCase):
    def test_lab_bit_example_first_byte(self):
        byte = set_bits(0, 0, 2, 2)
        byte = set_bits(byte, 4, 4, 3)
        self.assertEqual(byte, 0b10000011)

    def test_set_bit_uses_diagram_numbering(self):
        self.assertEqual(set_bit(0, 0), 0x80)
        self.assertEqual(set_bit(0, 7), 0x01)
        self.assertEqual(set_bit(0xFF, 0, 0), 0x7F)

    def test_get_bits_round_trip(self):
        self.assertEqual(get_bits(0b10000011, 0, 2), 2)
        self.assertEqual(get_bits(0b10000011, 4, 4), 3)

    def test_split16_and_split32(self):
        self.assertEqual(split16(0x1234), b"\x12\x34")
        self.assertEqual(split32(0x01020304), b"\x01\x02\x03\x04")
        self.assertEqual(join_bytes(split32(0xDEADBEEF)), 0xDEADBEEF)

    def test_rejects_out_of_range(self):
        for call in (
            lambda: set_bit(0, 8),
            lambda: set_bits(0, 0, 2, 4),
            lambda: split16(0x10000),
            lambda: split32(-1),
        ):
            with self.assertRaises(ValueError):
                call()


if __name__ == "__main__":
    unittest.main()
