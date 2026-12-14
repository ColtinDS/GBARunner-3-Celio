"""Build a DS Download Play sender locally from the user's Station and BIOS."""

import argparse
import hashlib
import json
import struct
from pathlib import Path

from Tools.make_sender import STATION_SHA1, build_sender
from Tools.prepare_assets import extract_files


ROOT = Path(__file__).resolve().parent
CONFIG = json.loads((ROOT / "config.json").read_text(encoding="utf-8"))
BASE = ROOT / "firmware" / "base" / "sanitized-base.bin"
GAME_TEMPLATE = ROOT / "runner" / "game-template.nds"
BIOS_SHA1 = "300c20df6731a33952ded8c436f7f186d25d3492"
BIOS_LENGTH = 16384
BIOS_OFFSET = 133976
APP_OFFSET = 0x10000
MAGIC = b"DSGBA001"
PATHS = ("mb/ds_demo_client.srl", "ds_demo/demomenu",
         "ds_demo/rom0000d", "mb/icon.nbfc", "mb/icon.nbfp")
EXPECTED_FILES = (
    "deaec313106e34d8290b4c9c6e3405b8bb2eaec1db6c2cad38ee2771aef1ca2b",
    "9884c1bb8e131bee67fe25070a5af0c18f8fc5f745cfad8d265a3369bba1941b",
    None,
    "0103dbfbe11566dbfd8b9bd4a29f370e59b5bec310b8775728499c73838e6daf",
    "e03e688c288d1de8a5481561ea4a09b685c8d286ba95843fee04d0c9f30b2736",
)


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def image_layout(image):
    if image[APP_OFFSET] != 0xE9 or image[APP_OFFSET + 23] != 1:
        raise ValueError("Invalid ESP32 application header")
    segments = []
    cursor = APP_OFFSET + 24
    for _ in range(image[APP_OFFSET + 1]):
        _, size = struct.unpack_from("<II", image, cursor)
        cursor += 8
        segments.append((cursor, cursor + size))
        cursor += size
    checksum_offset = (cursor // 16 + 1) * 16 - 1
    if checksum_offset + 33 != len(image):
        raise ValueError("Unexpected ESP32 image length")
    checksum = 0xEF
    for start, end in segments:
        for value in image[start:end]:
            checksum ^= value
    if image[checksum_offset] != checksum:
        raise ValueError("ESP32 image checksum mismatch")
    if image[checksum_offset + 1:] != hashlib.sha256(
            image[APP_OFFSET:checksum_offset + 1]).digest():
        raise ValueError("ESP32 image validation hash mismatch")
    return segments, checksum_offset


def asset_size(image, offset):
    if image[offset:offset + 8] != MAGIC:
        raise ValueError("Asset header missing")
    entries = [struct.unpack_from("<II", image, offset + 8 + i * 8)
               for i in range(5)]
    if entries[0][0] != 48 or any(start < 48 or size < 1 for start, size in entries):
        raise ValueError("Invalid asset header")
    return max(start + size for start, size in entries)


def pack_assets(blobs):
    packed = bytearray(MAGIC + bytes(40))
    for i, blob in enumerate(blobs):
        while len(packed) % 4:
            packed.append(0)
        struct.pack_into("<II", packed, 8 + i * 8, len(packed), len(blob))
        packed.extend(blob)
    if len(packed) != CONFIG["asset_size"]:
        raise ValueError("Generated assets have an unexpected size")
    return bytes(packed)


def make_assets(station_path, bios_path):
    station = station_path.read_bytes()
    if hashlib.sha1(station).hexdigest() != STATION_SHA1:
        raise ValueError(f"Expected DS Download Station Volume 1 (USA), SHA-1 {STATION_SHA1}")
    bios = bios_path.read_bytes()
    if len(bios) != BIOS_LENGTH or hashlib.sha1(bios).hexdigest() != BIOS_SHA1:
        raise ValueError(f"Expected 16 KiB retail GBA BIOS, SHA-1 {BIOS_SHA1}")
    template = GAME_TEMPLATE.read_bytes()
    if sha256(template) != CONFIG["template_sha256"]:
        raise ValueError("Runner template hash mismatch")
    if template[BIOS_OFFSET:BIOS_OFFSET + BIOS_LENGTH] != bytes(BIOS_LENGTH):
        raise ValueError("Runner template BIOS slot is not empty")
    game = (template[:BIOS_OFFSET] + bios +
            template[BIOS_OFFSET + BIOS_LENGTH:])
    if sha256(game) != CONFIG["game_sha256"]:
        raise ValueError("Runner assembled from the selected BIOS differs from the verified payload")
    sender = build_sender(station, game)
    files = extract_files(sender)
    blobs = [files[path] if i != 2 else game for i, path in enumerate(PATHS)]
    for i, expected in enumerate(EXPECTED_FILES):
        if expected and sha256(blobs[i]) != expected:
            raise ValueError(f"Generated {PATHS[i]} differs from the verified asset")
    return pack_assets(blobs)


def patch(base, assets):
    if sha256(base) != CONFIG["sanitized_base_sha256"]:
        raise ValueError("Sanitized firmware base hash mismatch")
    segments, checksum_offset = image_layout(base)
    matches = []
    cursor = 0
    while (cursor := base.find(MAGIC, cursor)) >= 0:
        try:
            size = asset_size(base, cursor)
        except (ValueError, struct.error):
            cursor += len(MAGIC)
            continue
        if size == len(assets) and any(
                start <= cursor and cursor + size <= end for start, end in segments):
            matches.append(cursor)
        cursor += len(MAGIC)
    if len(matches) != 1:
        raise ValueError("Expected one embedded asset slot")
    image = bytearray(base)
    offset = matches[0]
    if image[offset + 48:offset + len(assets)] != bytes(len(assets) - 48):
        raise ValueError("Firmware base contains nonempty asset data")
    image[offset:offset + len(assets)] = assets
    checksum = 0xEF
    for start, end in segments:
        for value in image[start:end]:
            checksum ^= value
    image[checksum_offset] = checksum
    image[checksum_offset + 1:] = hashlib.sha256(
        image[APP_OFFSET:checksum_offset + 1]).digest()
    image_layout(image)
    return bytes(image)


def build(station_path, bios_path, output_path, assets_output=None):
    assets = make_assets(station_path, bios_path)
    image = patch(BASE.read_bytes(), assets)
    if sha256(image) != CONFIG["expected_image_sha256"]:
        raise ValueError("Generated image differs from the verified reference")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_bytes(image)
    if assets_output is not None:
        assets_output.parent.mkdir(parents=True, exist_ok=True)
        assets_output.write_bytes(assets)
    return output_path, len(image), sha256(image)


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--station", required=True, type=Path,
                        help="your DS Download Station Volume 1 (USA) dump")
    parser.add_argument("--bios", required=True, type=Path,
                        help="your 16 KiB retail GBA BIOS")
    parser.add_argument("--output", type=Path,
                        default=ROOT / "out" / CONFIG["output_name"])
    parser.add_argument("--assets-output", type=Path,
                        help="optional private assets.bin for a C source rebuild; do not upload it")
    args = parser.parse_args()
    destination, size, digest = build(
        args.station, args.bios, args.output, args.assets_output)
    print(f"Created {destination} ({size} bytes), SHA-256 {digest}")


if __name__ == "__main__":
    main()
