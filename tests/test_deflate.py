import hashlib
import random
import zlib

import pytest

from figkit import deflate

HEAD = bytes(range(1, 21))  # twenty different bytes, a repeat of them is worth a match
FILLER = b"\xff"  # three of them hash somewhere else than the bytes of HEAD
# The smallest distance of each distance symbol, and the largest one of the last symbol.
DISTANCES = [
    *(20, 24, 25, 32, 33, 48, 49, 64, 65, 96, 97, 128, 129, 192, 193, 256, 257, 384, 385, 512),
    *(513, 768, 769, 1024, 1025, 1536, 1537, 2048, 2049, 3072, 3073, 4096, 4097, 6144, 6145),
    *(8192, 8193, 12288, 12289, 16384, 16385, 24576, 24577, 32767, 32768),
]


def apart(distance: int, tail: bytes) -> bytes:
    """HEAD, filler, and ``tail`` starting exactly ``distance`` bytes after the start of HEAD."""
    return HEAD + FILLER * (distance - len(HEAD)) + tail


def random_bytes(count: int, seed: int = 7) -> bytes:
    return random.Random(seed).randbytes(count)


@pytest.mark.parametrize(
    "data",
    [
        b"",
        b"a",
        b"ab",
        b"abc",
        bytes(range(256)),
        bytes(1000),
        b"abc" * 1000,
        b"the quick brown fox jumps over the lazy dog " * 100,
        random_bytes(5000),
        random_bytes(20000) * 2,
        bytes((i * i + i // 7) % 251 for i in range(20000)),
    ],
    ids=[
        "empty",
        "one byte",
        "two bytes",
        "three bytes",
        "every byte",
        "a run",
        "a short period",
        "text",
        "random",
        "random twice",
        "pattern",
    ],
)
def test_compress_round_trips(data: bytes) -> None:
    assert zlib.decompress(deflate.compress(data)) == data


def test_a_run_becomes_a_few_matches() -> None:
    assert len(deflate.compress(bytes(100_000))) < 700


@pytest.mark.parametrize("length", [*range(3, 260), 300, 516, 517, 1000])
def test_every_match_length_round_trips(length: int) -> None:
    unit = random_bytes(400)
    data = unit + unit[:length]

    assert zlib.decompress(deflate.compress(data)) == data


@pytest.mark.parametrize("distance", DISTANCES)
def test_every_match_distance_round_trips_and_is_used(distance: int) -> None:
    data = apart(distance, HEAD)
    other = apart(distance, bytes(range(101, 121)))

    assert zlib.decompress(deflate.compress(data)) == data
    # Twenty bytes as one match are much shorter than as twenty literals.
    assert len(deflate.compress(data)) < len(deflate.compress(other)) - 10


def test_a_match_reaches_back_at_most_32768_bytes() -> None:
    near = apart(32768, HEAD)
    far = apart(32769, HEAD)
    other = apart(32769, bytes(range(101, 121)))

    assert zlib.decompress(deflate.compress(far)) == far
    # Beyond the window the repeat is written as literals, as long as any other bytes would be.
    assert len(deflate.compress(far)) == len(deflate.compress(other))
    assert len(deflate.compress(near)) < len(deflate.compress(far)) - 10


def test_compress_writes_the_same_bytes_on_every_platform() -> None:
    # Pins the output itself, which a roundtrip does not: a changed encoder would change every
    # committed SVG with an embedded image. The CI runs this on each platform and Python.
    data = bytes((i * i + i // 7) % 251 for i in range(20000)) + bytes(5000) + b"figkit" * 500

    packed = deflate.compress(data)

    assert zlib.decompress(packed) == data
    assert (len(packed), hashlib.sha256(packed).hexdigest()) == (
        2117,
        "8759ef561e4ed2097bcfb32af00cb6081db1b1b2a08de710611f0257441d8dc7",
    )


def test_compress_does_not_use_the_compressor_of_zlib(monkeypatch: pytest.MonkeyPatch) -> None:
    def forbidden(*args: object, **kwargs: object) -> None:
        raise AssertionError("the output would depend on the zlib of the build")

    monkeypatch.setattr(zlib, "compress", forbidden)
    monkeypatch.setattr(zlib, "compressobj", forbidden)
    data = b"figkit" * 1000

    assert zlib.decompress(deflate.compress(data)) == data
