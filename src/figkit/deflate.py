"""A zlib encoder that writes the same bytes with every Python and every platform.

``zlib.compress`` depends on the zlib of the build: Python 3.14 ships zlib-ng, which compresses
the same data to other bytes than the zlib of 3.12 and 3.13. Where figkit promises the same file
on every platform, such as an image inside an SVG, it compresses here instead. The result is an
ordinary zlib stream, so every reader takes it. The encoder trades compression for a simple,
fixed algorithm: LZ77 with one candidate per hash and the fixed Huffman codes of RFC 1951.
"""

import struct
import zlib
from bisect import bisect_right

_WINDOW = 32768
_MIN_MATCH = 3
_MAX_MATCH = 258
_HASH_BITS = 16
_END_OF_BLOCK = 256


def _reversed(code: int, width: int) -> int:
    """``code`` with its ``width`` bits in reverse order, since Huffman codes start at the top."""
    return int(f"{code:0{width}b}"[::-1], 2)


def _literal_codes() -> list[tuple[int, int]]:
    """Code and width of the 288 literal and length symbols of the fixed table, RFC 1951 3.2.6."""
    codes = []
    for symbol in range(288):
        if symbol < 144:
            code, width = 0x30 + symbol, 8
        elif symbol < 256:
            code, width = 0x190 + symbol - 144, 9
        elif symbol < 280:
            code, width = symbol - 256, 7
        else:
            code, width = 0xC0 + symbol - 280, 8
        codes.append((_reversed(code, width), width))
    return codes


def _length_codes() -> list[tuple[int, int, int]]:
    """Symbol, count of extra bits and their value for each match length, indexed by length."""
    table = [(0, 0, 0)] * (_MAX_MATCH + 1)
    base = _MIN_MATCH
    for index in range(28):
        extra = max(0, index // 4 - 1)
        for length in range(base, min(base + (1 << extra), _MAX_MATCH)):
            table[length] = (257 + index, extra, length - base)
        base += 1 << extra
    table[_MAX_MATCH] = (285, 0, 0)
    return table


def _distance_bases() -> list[int]:
    """The smallest distance of each of the 30 distance symbols."""
    bases = []
    base = 1
    for index in range(30):
        bases.append(base)
        base += 1 << max(0, index // 2 - 1)
    return bases


_LITERAL = _literal_codes()
_LENGTH = _length_codes()
_DISTANCE_BASE = _distance_bases()
_DISTANCE_EXTRA = [max(0, index // 2 - 1) for index in range(30)]
_DISTANCE_CODE = [_reversed(index, 5) for index in range(30)]


class _Bits:
    """Bits written starting at the least significant one, the way deflate packs them."""

    def __init__(self) -> None:
        self.data = bytearray()
        self._pending = 0
        self._count = 0

    def put(self, value: int, width: int) -> None:
        self._pending |= value << self._count
        self._count += width
        while self._count >= 8:
            self.data.append(self._pending & 0xFF)
            self._pending >>= 8
            self._count -= 8

    def finish(self) -> bytes:
        """The bytes written, the last one padded with zero bits."""
        if self._count:
            self.data.append(self._pending & 0xFF)
        return bytes(self.data)


def _hash(data: bytes, position: int) -> int:
    """Slot of the three bytes at ``position`` in a table of ``2 ** _HASH_BITS`` entries."""
    key = (data[position] << 16) | (data[position + 1] << 8) | data[position + 2]
    return ((key * 2654435761) >> 12) & ((1 << _HASH_BITS) - 1)


def _match_length(data: bytes, earlier: int, position: int) -> int:
    """How many bytes from ``earlier`` and from ``position`` are equal, at most 258.

    The two runs may overlap, which is how a run of equal bytes becomes one short match.
    """
    limit = min(_MAX_MATCH, len(data) - position)
    length = 0
    while (
        length + 8 <= limit
        and data[earlier + length : earlier + length + 8]
        == data[position + length : position + length + 8]
    ):
        length += 8
    while length < limit and data[earlier + length] == data[position + length]:
        length += 1
    return length


def compress(data: bytes) -> bytes:
    """``data`` as a zlib stream that every platform writes with the same bytes.

    Args:
        data: The bytes to compress.

    Returns:
        A zlib stream that ``zlib.decompress`` and every other reader turns back into ``data``.
    """
    bits = _Bits()
    bits.put(0b011, 3)  # the last block, with the fixed Huffman codes
    latest = [-1] * (1 << _HASH_BITS)  # the last position of each hash
    size = len(data)
    position = 0
    while position < size:
        length = 0
        distance = 0
        if position + _MIN_MATCH <= size:
            slot = _hash(data, position)
            earlier = latest[slot]
            latest[slot] = position
            if earlier >= 0 and position - earlier <= _WINDOW:
                length = _match_length(data, earlier, position)
                distance = position - earlier
        if length < _MIN_MATCH:
            bits.put(*_LITERAL[data[position]])
            position += 1
            continue
        symbol, extra, value = _LENGTH[length]
        bits.put(*_LITERAL[symbol])
        if extra:
            bits.put(value, extra)
        code = bisect_right(_DISTANCE_BASE, distance) - 1
        bits.put(_DISTANCE_CODE[code], 5)
        if _DISTANCE_EXTRA[code]:
            bits.put(distance - _DISTANCE_BASE[code], _DISTANCE_EXTRA[code])
        # The bytes inside the match stay findable for later matches.
        for inside in range(position + 1, min(position + length, size - _MIN_MATCH + 1)):
            latest[_hash(data, inside)] = inside
        position += length
    bits.put(*_LITERAL[_END_OF_BLOCK])
    # 0x78 0x9C: deflate with a 32 KiB window, and a header that is a multiple of 31.
    return b"\x78\x9c" + bits.finish() + struct.pack(">I", zlib.adler32(data))
