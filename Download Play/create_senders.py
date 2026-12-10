"""Build Download Play senders from a local BIOS and Download Station dump.

Use --target nds for a sender launched from another DS, or leave the
default (both) to also create the ESP32-S3 firmware. Neither input is
downloaded or included with this project.
"""

import argparse
import subprocess
import sys
from pathlib import Path

import build


ROOT = Path(__file__).resolve().parent
BASE_FIRMWARE = ROOT / "firmware/base/Sanitized-DSGBALink-Sender-Base.bin"
SENDER = ROOT / "out/GBARunner3-Celio-Sender.nds"
ASSETS = ROOT / "firmware/sender/main/assets.bin"
ESP_SENDER = ROOT / "out/DSGBALink-Sender-ESP32-S3.bin"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bios", required=True, type=Path,
                        help="your 16 KiB GBA BIOS dump")
    parser.add_argument("--station", required=True, type=Path,
                        help="your USA DS Download Station Volume 1 dump")
    parser.add_argument("--target", choices=("nds", "both"), default="both",
                        help="build only the DS sender or both DS and ESP32-S3 senders")
    args = parser.parse_args()

    if build.sha1(args.station) != build.STATION_SHA1:
        parser.error("This creator currently supports the USA Download Station Volume 1 dump")

    # Build the DS sender first; the ESP32-S3 image embeds that result.
    build.build(args.bios, args.station, target="nds")
    if args.target == "both":
        subprocess.run([sys.executable, ROOT / "firmware/sender/prepare_assets.py",
                        SENDER, "--output", ASSETS], check=True)
        subprocess.run([sys.executable, ROOT / "Tools/patch_esp32_sender.py",
                        "--base", BASE_FIRMWARE, "--assets", ASSETS,
                        "--output", ESP_SENDER], check=True)
    print(f"Local output: {ROOT / 'out'}")


if __name__ == "__main__":
    main()
