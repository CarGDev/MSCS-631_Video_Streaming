"""RTP packet encoding/decoding (12-byte fixed header, no CSRC)."""

import time

from bitops import join_bytes, set_bit, set_bits, split16, split32

HEADER_SIZE = 12
RTP_VERSION = 2
MJPEG_PT = 26


class RtpPacket:
    """An RTP packet: 12-byte header followed by the payload."""

    def __init__(self):
        self.header = bytearray(HEADER_SIZE)
        self.payload = b""

    def encode(
        self, version, padding, extension, cc, seqnum, marker, pt, ssrc, payload
    ):
        """Fill the header fields and copy the payload."""
        timestamp = int(time.time()) & 0xFFFFFFFF
        header = bytearray(HEADER_SIZE)
        header[0] = set_bits(0, 0, 2, version)
        header[0] = set_bit(header[0], 2, padding)
        header[0] = set_bit(header[0], 3, extension)
        header[0] = set_bits(header[0], 4, 4, cc)
        header[1] = set_bit(0, 0, marker)
        header[1] = set_bits(header[1], 1, 7, pt)
        header[2:4] = split16(seqnum & 0xFFFF)
        header[4:8] = split32(timestamp)
        header[8:12] = split32(ssrc)
        self.header = header
        self.payload = bytes(payload)

    def decode(self, byteStream):
        """Split a received datagram into header and payload."""
        if len(byteStream) < HEADER_SIZE:
            raise ValueError("RTP packet shorter than header")
        self.header = bytearray(byteStream[:HEADER_SIZE])
        self.payload = bytes(byteStream[HEADER_SIZE:])

    def version(self):
        return self.header[0] >> 6

    def seqNum(self):
        return join_bytes(self.header[2:4])

    def timestamp(self):
        return join_bytes(self.header[4:8])

    def payloadType(self):
        return self.header[1] & 0x7F

    def ssrc(self):
        return join_bytes(self.header[8:12])

    def getPayload(self):
        return self.payload

    def getPacket(self):
        return bytes(self.header) + self.payload
