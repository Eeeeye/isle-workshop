"""Copy PNG artwork for publication without the renderer's machine-specific annotations."""

import zlib
from pathlib import Path
from struct import unpack

SIGNATURE = b"\x89PNG\r\n\x1a\n"
CHANNELS = {b"IHDR", b"sRGB", b"gAMA", b"cHRM", b"pHYs", b"PLTE", b"tRNS", b"IDAT", b"IEND"}


def artwork(source, dest):
    data = Path(source).read_bytes()
    if not data.startswith(SIGNATURE):
        raise ValueError("Expected a PNG rendering")
    parts = [SIGNATURE]
    offset = len(SIGNATURE)
    complete = False
    while offset < len(data):
        length, label = unpack(">I4s", data[offset : offset + 8])
        end = offset + length + 12
        if end > len(data) or zlib.crc32(data[offset + 4 : end - 4]) != int.from_bytes(
            data[end - 4 : end], "big"
        ):
            raise ValueError("Corrupt frame")
        if label in CHANNELS:
            parts.append(data[offset:end])
        elif label[:1].isupper():
            raise ValueError("Unknown critical chunk")
        offset = end
        if label == b"IEND":
            complete = True
            break
    if not complete or offset != len(data):
        raise ValueError("Expected exactly one complete image")
    dest = Path(dest)
    dest.parent.mkdir(exist_ok=True, parents=True)
    dest.write_bytes(b"".join(parts))
