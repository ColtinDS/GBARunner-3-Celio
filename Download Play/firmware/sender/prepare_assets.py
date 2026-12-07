"""Pack the files the ESP32-S3 sender serves into main/assets.bin.

From the sender .nds (made by tools/make_sender.py) this takes the HaxxStation
client, the Download Station menu, the GBARunner3 runner and the icon. build.py
runs it; the output holds Nintendo and GBARunner3 binaries, so it is not
committed.
"""
from pathlib import Path
import argparse
import hashlib
import json
import struct


def extract_files(image):
    names, size = struct.unpack_from("<II", image, 0x40)
    allocation, allocation_size = struct.unpack_from("<II", image, 0x48)
    if names + size > len(image) or allocation + allocation_size > len(image):
        raise ValueError("NDS filesystem is outside the file")
    files = {}
    visited = set()

    def walk(directory, prefix):
        if directory in visited:
            raise ValueError("Cyclic NDS directory")
        visited.add(directory)
        entry = names + 8 * (directory & 0xFFF)
        offset, file_id, _ = struct.unpack_from("<IHH", image, entry)
        cursor = names + offset
        while cursor < names + size and image[cursor]:
            flags = image[cursor]
            cursor += 1
            count = flags & 127
            name = image[cursor:cursor + count].decode("ascii")
            cursor += count
            path = prefix + name
            if flags & 128:
                child = struct.unpack_from("<H", image, cursor)[0]
                cursor += 2
                walk(child, path + "/")
            else:
                start, end = struct.unpack_from("<II", image, allocation + file_id * 8)
                if start > end or end > len(image):
                    raise ValueError("Invalid NDS file allocation")
                files[path] = image[start:end]
                file_id += 1
    walk(0xF000, "")
    return files


def pack(sender, output):
    image = sender.read_bytes()
    files = extract_files(image)
    paths = ("mb/ds_demo_client.srl", "ds_demo/demomenu", "ds_demo/rom0000d",
             "mb/icon.nbfc", "mb/icon.nbfp")
    blobs = [files[path] for path in paths]
    station = blobs[0]
    end = struct.unpack_from("<I", station, 0x80)[0]
    if station[end:end + 4] != b"ac\x01\0" or end + 136 > len(station):
        raise ValueError("Download Station child is missing its signature")
    if len(blobs[3]) != 512 or len(blobs[4]) != 32:
        raise ValueError("Invalid Nintendo icon")
    packed = bytearray(b"DSGBA001" + bytes(40))
    for index, data in enumerate(blobs):
        while len(packed) % 4:
            packed.append(0)
        struct.pack_into("<II", packed, 8 + index * 8, len(packed), len(data))
        packed.extend(data)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_bytes(packed)
    output.with_suffix(".json").write_text(json.dumps({
        "sender_sha256": hashlib.sha256(image).hexdigest(),
        "assets_sha256": hashlib.sha256(packed).hexdigest(),
        "files": {path: len(blob) for path, blob in zip(paths, blobs)},
    }, indent=2) + "\n")
    print(f"Packed {len(packed)} bytes from {sender.name}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("sender", type=Path)
    parser.add_argument("--output", type=Path,
                        default=Path(__file__).resolve().parent / "main/assets.bin")
    args = parser.parse_args()
    pack(args.sender, args.output)
