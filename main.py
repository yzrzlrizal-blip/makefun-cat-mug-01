#!/usr/bin/env python3
"""Emit the entry picture, checking the competition gate before writing.

The picture is a 1024x1024 PNG committed beside this file. The program
verifies the PNG signature, the IHDR dimensions, the 1 MiB size cap and
the closing IEND chunk, then writes the exact bytes to
$MAKEFUN_OUTPUT_DIR/entry.png (falling back to /output) through a
temporary file in the same directory, so the output is never partial.
Only the standard library is used, and the run is deterministic: the
same committed bytes come out every time.
"""

import os
import struct
import sys
from pathlib import Path

PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
MAX_BYTES = 1_048_576
EXPECTED_WIDTH = 1024
EXPECTED_HEIGHT = 1024


def check_gate(data: bytes) -> None:
    """Raise ValueError unless data is a gate-valid entry picture."""
    if len(data) > MAX_BYTES:
        raise ValueError(f"entry.png is {len(data)} bytes, over the 1 MiB cap")
    if not data.startswith(PNG_SIGNATURE):
        raise ValueError("entry.png does not start with the PNG signature")
    # First chunk after the signature must be IHDR: length, type, then
    # width and height as big-endian 32-bit integers.
    if len(data) < 33 or data[12:16] != b"IHDR":
        raise ValueError("entry.png has no IHDR chunk where one belongs")
    width, height = struct.unpack(">II", data[16:24])
    if (width, height) != (EXPECTED_WIDTH, EXPECTED_HEIGHT):
        raise ValueError(f"entry.png is {width}x{height}, not 1024x1024")
    if b"IEND" not in data[-16:]:
        raise ValueError("entry.png does not end with an IEND chunk")


def main() -> int:
    here = Path(__file__).resolve().parent
    data = (here / "entry.png").read_bytes()
    check_gate(data)

    out_dir = Path(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"))
    out_dir.mkdir(parents=True, exist_ok=True)
    target = out_dir / "entry.png"
    staging = out_dir / "entry-staging.png"
    staging.write_bytes(data)
    os.chmod(staging, 0o644)
    os.replace(staging, target)

    if target.read_bytes() != data:
        raise RuntimeError("written entry.png differs from the committed bytes")
    return 0


if __name__ == "__main__":
    sys.exit(main())
