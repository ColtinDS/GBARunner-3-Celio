"""Create local DS Download Play senders from the user's own dumps."""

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
    parser.add_argument("--bios", required=True, type=Path)
    parser.add_argument("--station", required=True, type=Path)
    parser.add_argument("--target", choices=("nds", "both"), default="both")
    args = parser.parse_args()

    if build.sha1(args.station) != build.STATION_SHA1:
        parser.error("This creator currently supports the USA Download Station Volume 1 dump")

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
