#!/usr/bin/env python3
"""Graded program for the news-image-20261128 entry (standard library only).

The front page itself is drawn by render.py (Pillow, run locally); the
committed entry.png is its output.  This program only proves that the
committed PNG is complete and copies it, byte for byte, to the output
directory the grader provides:

    python3 main.py        # writes $MAKEFUN_OUTPUT_DIR/entry.png

It installs nothing and reads no network.  Exit code 0 means the PNG was
validated and copied; any problem exits non-zero with a message on stderr.
"""

import os
import struct
import sys
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
SOURCE = os.path.join(HERE, "entry.png")

PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


def fail(message):
    print("main.py: " + message, file=sys.stderr)
    return 1


def read_png(path):
    """Read path and check it is a complete, well-formed PNG.

    Returns the raw bytes.  Every chunk header must fit inside the file,
    every chunk CRC must match, and the stream must end with IEND.
    """
    try:
        with open(path, "rb") as handle:
            data = handle.read()
    except OSError as exc:
        raise ValueError("cannot read %s: %s" % (path, exc))
    if len(data) < 8 or data[:8] != PNG_SIGNATURE:
        raise ValueError("not a PNG file (bad signature)")
    pos = 8
    saw_ihdr = False
    saw_iend = False
    width = height = None
    while pos < len(data):
        if pos + 8 > len(data):
            raise ValueError("truncated chunk header at offset %d" % pos)
        length, ctype = struct.unpack(">I4s", data[pos:pos + 8])
        end = pos + 8 + length + 4
        if end > len(data):
            raise ValueError("truncated %s chunk at offset %d"
                             % (ctype.decode("latin-1"), pos))
        body = data[pos + 8:pos + 8 + length]
        stored_crc, = struct.unpack(">I", data[pos + 8 + length:end])
        actual_crc = zlib.crc32(ctype + body) & 0xFFFFFFFF
        if stored_crc != actual_crc:
            raise ValueError("bad CRC in %s chunk"
                             % ctype.decode("latin-1"))
        if ctype == b"IHDR":
            if saw_ihdr:
                raise ValueError("duplicate IHDR chunk")
            saw_ihdr = True
            width, height = struct.unpack(">II", body[:8])
        if ctype == b"IEND":
            saw_iend = True
            if end != len(data):
                raise ValueError("trailing bytes after IEND")
            break
        pos = end
    if not saw_ihdr:
        raise ValueError("missing IHDR chunk")
    if not saw_iend:
        raise ValueError("missing IEND chunk (truncated PNG)")
    if (width, height) != (1024, 1024):
        raise ValueError("entry.png is %dx%d, expected 1024x1024"
                         % (width, height))
    return data


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or os.path.join(
        HERE, "output")
    try:
        data = read_png(SOURCE)
    except ValueError as exc:
        return fail(str(exc))
    try:
        os.makedirs(out_dir, exist_ok=True)
        out_path = os.path.join(out_dir, "entry.png")
        with open(out_path, "wb") as handle:
            handle.write(data)
    except OSError as exc:
        return fail("cannot write output: %s" % exc)
    print("main.py: copied %d bytes to %s" % (len(data), out_path))
    return 0


if __name__ == "__main__":
    sys.exit(main())
