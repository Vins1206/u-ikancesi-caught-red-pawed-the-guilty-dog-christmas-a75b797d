#!/usr/bin/env python3
"""Caught Red-Pawed: write the guilty-dog Christmas picture to /output.

The picture was generated for this entry: a golden retriever in a crooked
Santa hat sits bolt upright at the head of a ruined Christmas dinner,
gravy and cranberry sauce smeared over its muzzle and chest, eyes sliding
sideways under raised brows, one paw raised in a tiny "not me" shrug
while the other hides a turkey drumstick behind its back. In front of it
sits a silver platter holding only a picked-clean turkey skeleton, a
toppled gravy boat, licked-clean plates and popped crackers, and a place
card that reads "I was guarding it."

This program is pure Python standard library. It validates the bundled
image against the competition gate and copies it byte-for-byte to the
output path, so two runs always produce identical bytes. It uses no
network and reads nothing outside its own repository.
"""

import os
import sys

MAX_BYTES = 1_048_576  # 1 MiB gate
MAX_SIDE = 1024        # gate: at most 1024 by 1024 pixels

HERE = os.path.dirname(os.path.abspath(__file__))
SOURCE = os.path.join(HERE, "art.png")


def output_path():
    """Where the entry image goes: /output/entry.png by default."""
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    return os.path.join(out_dir, "entry.png")


def png_dimensions(data):
    """(width, height) if data is a whole PNG, else None.

    Checks the 8-byte signature, the IHDR chunk that carries the size,
    and the trailing IEND chunk, so a truncated file is refused rather
    than handed to the gate.
    """
    if len(data) < 33 or data[:8] != b"\x89PNG\r\n\x1a\n":
        return None
    if data[12:16] != b"IHDR":
        return None
    if data[-12:-8] != b"\x00\x00\x00\x00" or data[-8:-4] != b"IEND":
        return None
    width = int.from_bytes(data[16:20], "big")
    height = int.from_bytes(data[20:24], "big")
    return width, height


def jpeg_dimensions(data):
    """(width, height) if data is a whole JPEG, else None.

    Walks the marker segments to the first start-of-frame, which carries
    the size, and requires the end-of-image marker at the tail.
    """
    if len(data) < 4 or data[:2] != b"\xff\xd8" or data[-2:] != b"\xff\xd9":
        return None
    pos = 2
    while pos + 4 <= len(data):
        if data[pos] != 0xFF:
            return None
        marker = data[pos + 1]
        if marker in (0xC0, 0xC1, 0xC2):  # start of frame
            height = int.from_bytes(data[pos + 5:pos + 7], "big")
            width = int.from_bytes(data[pos + 7:pos + 9], "big")
            return width, height
        if marker == 0xDA:  # start of scan: no frame header found
            return None
        seg_len = int.from_bytes(data[pos + 2:pos + 4], "big")
        if seg_len < 2:
            return None
        pos += 2 + seg_len
    return None


def validate(data):
    """Return (width, height) for a gate-valid image, else raise."""
    if not data or len(data) > MAX_BYTES:
        raise ValueError(f"size {len(data)} outside gate (1..{MAX_BYTES})")
    dims = png_dimensions(data) or jpeg_dimensions(data)
    if dims is None:
        raise ValueError("not a whole PNG or JPEG")
    width, height = dims
    if not (1 <= width <= MAX_SIDE and 1 <= height <= MAX_SIDE):
        raise ValueError(f"dimensions {width}x{height} exceed {MAX_SIDE}")
    return dims


def main():
    if not os.path.isfile(SOURCE):
        print(f"missing bundled image: {SOURCE}", file=sys.stderr)
        return 1

    with open(SOURCE, "rb") as fh:
        data = fh.read()

    try:
        width, height = validate(data)
    except ValueError as exc:
        print(f"bundled image fails the gate: {exc}", file=sys.stderr)
        return 1

    dest = output_path()
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    # Write via a sibling temp file, then replace, so a reader never
    # sees a half-written entry. The bytes are the bundled image's own,
    # unchanged, which keeps every run byte-identical.
    tmp = dest + ".tmp"
    with open(tmp, "wb") as fh:
        fh.write(data)
    os.replace(tmp, dest)
    print(f"wrote {dest} ({len(data)} bytes, {width}x{height})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
