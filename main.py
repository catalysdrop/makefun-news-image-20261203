#!/usr/bin/env python3
"""Entrypoint for the make.fun news-image-20261203 entry.

The entry is one image: a newspaper front page summing up the world's news
of Thursday 3 December 2026. This program verifies that image (``entry.png``,
kept beside this script) is a whole PNG within the competition limits --
at most 1 MiB and at most 1024 by 1024 pixels -- and writes those exact
bytes to ``$MAKEFUN_OUTPUT_DIR/entry.png`` (default ``/output/entry.png``).

Python 3.13, standard library only. No network, no randomness, no clock:
two runs write identical bytes.
"""

import hashlib
import os
import struct
import sys
import zlib
from pathlib import Path

SOURCE_NAME = "entry.png"
OUTPUT_NAME = "entry.png"
MAX_BYTES = 1_048_576  # 1 MiB
MAX_DIMENSION = 1024
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


class EntryError(Exception):
    """The source image fails a competition rule."""


def _parse_png(data: bytes) -> tuple[int, int]:
    """Validate *data* as a whole PNG and return its (width, height).

    Walks every chunk, checks each chunk's CRC, and requires both an IHDR
    chunk (for the dimensions) and a terminating IEND chunk, so a truncated
    or corrupted file is rejected instead of copied.
    """
    if len(data) > MAX_BYTES:
        raise EntryError(f"entry.png is {len(data)} bytes, over the 1 MiB limit")
    if not data.startswith(PNG_SIGNATURE):
        raise EntryError("entry.png does not start with the PNG signature")

    offset = len(PNG_SIGNATURE)
    width = height = None
    saw_iend = False
    while offset < len(data):
        if offset + 8 > len(data):
            raise EntryError("entry.png ends in the middle of a chunk header")
        (length,) = struct.unpack(">I", data[offset:offset + 4])
        chunk_type = data[offset + 4:offset + 8]
        chunk_end = offset + 12 + length
        if chunk_end > len(data):
            raise EntryError(f"entry.png chunk {chunk_type!r} is truncated")
        chunk_data = data[offset + 8:offset + 8 + length]
        (stored_crc,) = struct.unpack(">I", data[offset + 8 + length:chunk_end])
        actual_crc = zlib.crc32(chunk_type + chunk_data) & 0xFFFFFFFF
        if stored_crc != actual_crc:
            raise EntryError(f"entry.png chunk {chunk_type!r} fails its checksum")
        if chunk_type == b"IHDR":
            if length != 13:
                raise EntryError("entry.png has a malformed IHDR chunk")
            width, height = struct.unpack(">II", chunk_data[:8])
        elif chunk_type == b"IEND":
            saw_iend = True
            break
        offset = chunk_end

    if width is None or height is None:
        raise EntryError("entry.png has no IHDR chunk")
    if not saw_iend:
        raise EntryError("entry.png has no IEND chunk")
    if width > MAX_DIMENSION or height > MAX_DIMENSION:
        raise EntryError(
            f"entry.png is {width}x{height}, over the 1024x1024 limit"
        )
    return width, height


def main() -> int:
    script_dir = Path(__file__).resolve().parent
    source = script_dir / SOURCE_NAME
    output_dir = Path(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"))
    destination = output_dir / OUTPUT_NAME

    try:
        data = source.read_bytes()
    except FileNotFoundError:
        raise EntryError(f"entry.png not found beside {script_dir}") from None
    width, height = _parse_png(data)

    output_dir.mkdir(parents=True, exist_ok=True)
    destination.write_bytes(data)

    # Verify the copy: the bytes on disk must hash exactly like the source,
    # so a partial or corrupted write is caught instead of silently shipped.
    written = destination.read_bytes()
    if hashlib.sha256(written).digest() != hashlib.sha256(data).digest():
        raise EntryError(f"{destination} failed SHA-256 verification after copy")

    print(f"wrote {destination} ({len(data)} bytes, {width}x{height} PNG)")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except EntryError as exc:
        print(f"error: {exc}", file=sys.stderr)
        sys.exit(1)
