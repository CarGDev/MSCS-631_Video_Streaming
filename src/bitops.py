"""Pure bit-manipulation helpers for building RTP headers.

Bit numbers follow the RTP diagram: bit 0 is the most significant bit of a
byte (2^7) and bit 7 is the least significant (2^0).
"""

BITS_PER_BYTE = 8
BYTE_MASK = 0xFF


def set_bit(byte: int, bit_number: int, value: int = 1) -> int:
    """Return ``byte`` with diagram bit ``bit_number`` set to ``value`` (0 or 1)."""
    if not 0 <= bit_number < BITS_PER_BYTE:
        raise ValueError("bit_number must be in 0..7")
    if value not in (0, 1):
        raise ValueError("value must be 0 or 1")
    mask = 1 << (BITS_PER_BYTE - 1 - bit_number)
    return (byte | mask) if value else (byte & ~mask & BYTE_MASK)


def set_bits(byte: int, first_bit: int, width: int, value: int) -> int:
    """OR ``value`` (``width`` bits wide) into ``byte`` starting at diagram bit ``first_bit``."""
    if width < 1 or first_bit < 0 or first_bit + width > BITS_PER_BYTE:
        raise ValueError("bit field does not fit in a byte")
    if not 0 <= value < (1 << width):
        raise ValueError("value does not fit in %d bits" % width)
    shift = BITS_PER_BYTE - first_bit - width
    return (byte | (value << shift)) & BYTE_MASK


def get_bits(byte: int, first_bit: int, width: int) -> int:
    """Extract ``width`` bits of ``byte`` starting at diagram bit ``first_bit``."""
    if width < 1 or first_bit < 0 or first_bit + width > BITS_PER_BYTE:
        raise ValueError("bit field does not fit in a byte")
    shift = BITS_PER_BYTE - first_bit - width
    return (byte >> shift) & ((1 << width) - 1)


def split16(value: int) -> bytes:
    """Split a 16-bit integer into 2 big-endian bytes."""
    if not 0 <= value <= 0xFFFF:
        raise ValueError("value does not fit in 16 bits")
    return bytes([(value >> 8) & BYTE_MASK, value & BYTE_MASK])


def split32(value: int) -> bytes:
    """Split a 32-bit integer into 4 big-endian bytes."""
    if not 0 <= value <= 0xFFFFFFFF:
        raise ValueError("value does not fit in 32 bits")
    return bytes((value >> shift) & BYTE_MASK for shift in (24, 16, 8, 0))


def join_bytes(data: bytes) -> int:
    """Join big-endian bytes into an integer."""
    return int.from_bytes(data, "big")
