#!/usr/bin/env python3
"""news-image-20261203 entrypoint.

Writes the front page for Thursday 3 December 2026 to the output
directory. The front page is composed at authoring time and shipped in
this repository as entry.png; this program checks that the shipped file
is a whole PNG within the competition limits and then writes those exact
bytes to $MAKEFUN_OUTPUT_DIR/entry.png (default /output/entry.png).

Standard library only. No network, no randomness, no clock: two runs
produce byte-identical output.
"""

import hashlib
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SOURCE = os.path.join(HERE, "entry.png")

PNG_MAGIC = b"\x89PNG\r\n\x1a\n"
MAX_BYTES = 1048576
MAX_SIDE = 1024


def fail(message: str) -> int:
    print(f"error: {message}", file=sys.stderr)
    return 1


def png_dimensions(data: bytes):
    """Read width/height from the PNG IHDR chunk; None if malformed."""
    if len(data) < 33 or data[:8] != PNG_MAGIC:
        return None
    if data[12:16] != b"IHDR":
        return None
    width = int.from_bytes(data[16:20], "big")
    height = int.from_bytes(data[20:24], "big")
    return width, height


def sha256_file(path: str) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> int:
    if not os.path.isfile(SOURCE):
        return fail(f"source image missing: {SOURCE}")
    with open(SOURCE, "rb") as fh:
        data = fh.read()
    if len(data) > MAX_BYTES:
        return fail(f"source image {len(data)} bytes exceeds 1 MiB")
    dims = png_dimensions(data)
    if dims is None:
        return fail("source image is not a whole PNG")
    width, height = dims
    if width > MAX_SIDE or height > MAX_SIDE:
        return fail(f"source image {width}x{height} exceeds 1024x1024")

    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    target = os.path.join(out_dir, "entry.png")
    with open(target, "wb") as fh:
        fh.write(data)
    if sha256_file(target) != hashlib.sha256(data).hexdigest():
        return fail(f"written bytes differ from source: {target}")
    print(f"wrote {target} ({len(data)} bytes, {width}x{height})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
