import unittest

import conftest  # noqa: F401
from RtpPacket import HEADER_SIZE, RtpPacket


class RtpPacketTest(unittest.TestCase):
    def test_encode_decode_round_trip(self):
        sender = RtpPacket()
        sender.encode(2, 0, 0, 0, 7, 0, 26, 0xCAFEBABE, b"jpegdata")
        raw = sender.getPacket()
        self.assertEqual(len(raw), HEADER_SIZE + 8)
        receiver = RtpPacket()
        receiver.decode(raw)
        self.assertEqual(receiver.version(), 2)
        self.assertEqual(receiver.seqNum(), 7)
        self.assertEqual(receiver.payloadType(), 26)
        self.assertEqual(receiver.ssrc(), 0xCAFEBABE)
        self.assertEqual(receiver.getPayload(), b"jpegdata")
        self.assertGreater(receiver.timestamp(), 0)

    def test_header_bytes(self):
        packet = RtpPacket()
        packet.encode(2, 0, 0, 0, 258, 0, 26, 1, b"")
        self.assertEqual(packet.header[0], 0x80)
        self.assertEqual(packet.header[1], 26)
        self.assertEqual(bytes(packet.header[2:4]), b"\x01\x02")

    def test_cc_and_marker_bits(self):
        packet = RtpPacket()
        packet.encode(2, 0, 0, 3, 1, 1, 26, 1, b"")
        self.assertEqual(packet.header[0], 0b10000011)
        self.assertEqual(packet.header[1], 0x80 | 26)

    def test_decode_short_packet(self):
        with self.assertRaises(ValueError):
            RtpPacket().decode(b"123")

    def test_sequence_wraps_to_16_bits(self):
        packet = RtpPacket()
        packet.encode(2, 0, 0, 0, 65537, 0, 26, 1, b"")
        self.assertEqual(packet.seqNum(), 1)


if __name__ == "__main__":
    unittest.main()
