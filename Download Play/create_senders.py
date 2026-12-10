"""Build ESP32-S3 Download Play firmware from the user's two local files.

The DS sender and packed assets are temporary. Only the finished ESP32-S3
firmware is copied to out after every build step succeeds.
"""

import argparse
import hashlib
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import build


ROOT = Path(__file__).resolve().parent
BASE = ROOT / "firmware/base/Sanitized-DSGBALink-Sender-Base.bin"
TEMPLATE = ROOT / "runner/template/GBARunner3-Celio-DownloadPlay-template.nds"
TEMPLATE_SHA256 = "94267b0609099d55dc4d9a9c19e371a98847f9a6152506296ea26e08d7661894"
OUTPUT = ROOT / "out/DSGBALink-Sender-ESP32-S3.bin"
REFERENCE_SHA256 = "025fb124eba4fd4fc25925caab3d74353480652e57b65bdaf52dfade110d38e8"


def create(bios: Path, station: Path) -> Path:
    bios = bios.resolve(strict=True)
    station = station.resolve(strict=True)
    bios_data, region = build.check_inputs(bios, station)
    if region != "USA":
        raise ValueError("This ESP32-S3 builder requires DS Download Station Vol. 1 (USA).")

    with tempfile.TemporaryDirectory(prefix="esp32s3-sender-") as directory:
        work = Path(directory)
        template = TEMPLATE.read_bytes()
        if hashlib.sha256(template).hexdigest() != TEMPLATE_SHA256:
            raise ValueError("The included Download Play runner template has changed.")
        runner = work / "GBARunner3-Celio-DownloadPlay.nds"
        runner.write_bytes(build.apply_bios(template, bios_data))
        sender = work / "GBARunner3-Celio-Sender.nds"
        assets = work / "assets.bin"
        staged = work / OUTPUT.name
        subprocess.run([sys.executable, ROOT / "Tools/make_sender.py",
                        station, runner, sender], check=True)
        subprocess.run([sys.executable, ROOT / "firmware/sender/prepare_assets.py",
                        sender, "--output", assets], check=True)
        subprocess.run([sys.executable, ROOT / "Tools/patch_esp32_sender.py",
                        "--base", BASE, "--assets", assets,
                        "--output", staged], check=True)
        digest = hashlib.sha256(staged.read_bytes()).hexdigest()
        if digest != REFERENCE_SHA256:
            raise RuntimeError(
                f"Output differs from the hardware-tested S3 image: {digest}. "
                "The previous out/DSGBALink-Sender-ESP32-S3.bin, if any, was not replaced.")
        # A failed build must not replace an earlier successful output.
        OUTPUT.parent.mkdir(parents=True, exist_ok=True)
        pending = OUTPUT.with_suffix(".new.bin")
        shutil.copy2(staged, pending)
        pending.replace(OUTPUT)
    print(f"Build complete: {OUTPUT} (verified SHA-256 {REFERENCE_SHA256})")
    return OUTPUT


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bios", type=Path, required=True, help="your 16 KiB GBA BIOS")
    parser.add_argument("--station", type=Path, required=True,
                        help="your DS Download Station Vol. 1 (USA) .nds")
    args = parser.parse_args()
    try:
        create(args.bios, args.station)
    except subprocess.CalledProcessError as error:
        parser.exit(1, f"Build failed in a required step (exit {error.returncode}). "
                       "See the message above.\n")
    except (OSError, ValueError, RuntimeError) as error:
        parser.exit(1, f"Build failed: {error}\n")


if __name__ == "__main__":
    main()
