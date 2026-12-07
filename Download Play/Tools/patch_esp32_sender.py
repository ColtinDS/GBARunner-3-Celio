"""Replace the packed Download Play files in a known local ESP32-S3 image.

The base image remains on the user's PC. This only changes its embedded
asset block and the ESP image checksum and hash.
"""

import argparse
import hashlib
import struct
from pathlib import Path


BASE_SHA256 = "e308a72d2a53a6f16e3047baf758c31acdb5e22d309d20f42b15e0ed5b93faeb"
APP_OFFSET = 0x10000
ASSET_MAGIC = b"DSGBA001"


def image_layout(image):
    if image[APP_OFFSET] != 0xE9 or image[APP_OFFSET + 23] != 1:
        raise ValueError("Expected an ESP32-S3 app with an appended SHA-256")
    segments = []
    cursor = APP_OFFSET + 24
    for _ in range(image[APP_OFFSET + 1]):
        _, length = struct.unpack_from("<II", image, cursor)
        cursor += 8
        segments.append((cursor, cursor + length))
        cursor += length
    checksum_offset = ((cursor + 15) // 16) * 16 - 1
    if checksum_offset + 33 != len(image):
        raise ValueError("Unexpected ESP app image length")
    checksum = 0xEF
    for start, end in segments:
        for byte in image[start:end]:
            checksum ^= byte
    if image[checksum_offset] != checksum:
        raise ValueError("Base ESP app checksum is invalid")
    expected = hashlib.sha256(image[APP_OFFSET:checksum_offset + 1]).digest()
    if image[checksum_offset + 1:] != expected:
        raise ValueError("Base ESP app hash is invalid")
    return segments, checksum_offset


def asset_end(image, offset):
    if image[offset:offset + 8] != ASSET_MAGIC:
        raise ValueError("Download Play asset header is missing")
    ranges = [struct.unpack_from("<II", image, offset + 8 + index * 8)
              for index in range(5)]
    if any(start < 48 or length < 1 for start, length in ranges):
        raise ValueError("Invalid Download Play asset entry")
    return max(start + length for start, length in ranges)


def patch(base_path, assets_path, output_path):
    original = base_path.read_bytes()
    if hashlib.sha256(original).hexdigest() != BASE_SHA256:
        raise ValueError("Base firmware differs from the sanitized sender image")
    segments, checksum_offset = image_layout(original)
    candidates = []
    cursor = 0
    while (cursor := original.find(ASSET_MAGIC, cursor)) >= 0:
        try:
            end = asset_end(original, cursor)
        except (ValueError, struct.error):
            cursor += len(ASSET_MAGIC)
            continue
        if any(start <= cursor and cursor + end <= stop for start, stop in segments):
            candidates.append((cursor, end))
        cursor += len(ASSET_MAGIC)
    if len(candidates) != 1:
        raise ValueError("Expected one embedded Download Play asset block")

    offset, capacity = candidates[0]
    assets = assets_path.read_bytes()
    if asset_end(assets, 0) != len(assets) or len(assets) > capacity:
        raise ValueError("New Download Play assets do not fit the base firmware")
    image = bytearray(original)
    image[offset:offset + capacity] = assets.ljust(capacity, b"\0")
    checksum = 0xEF
    for start, end in segments:
        for byte in image[start:end]:
            checksum ^= byte
    image[checksum_offset] = checksum
    image[checksum_offset + 1:] = hashlib.sha256(
        image[APP_OFFSET:checksum_offset + 1]).digest()
    image_layout(image)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_bytes(image)
    print(f"Created {output_path} ({len(image)} bytes)")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--base", required=True, type=Path)
    parser.add_argument("--assets", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    patch(args.base, args.assets, args.output)
