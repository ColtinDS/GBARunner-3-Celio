#!/usr/bin/env python3
"""Build DSGBALink on Windows or Linux.

    python build.py --bios gba_bios.bin --station "DS Download Station - Volume 1.nds"

Steps:
  1. check your GBA BIOS and Download Station dump against their known SHA-1;
  2. compile a runner with the game configs and a reserved BIOS slot;
  3. fill the BIOS slot with your verified file;
  4. generate the selected sender output locally.

Everything goes to the out folder. Tools:
  Windows  the bundled toolchains folder (Tools/bundle_windows_tools.py), or
           devkitPro in C:/devkitPro and ESP-IDF in C:/Espressif.
  Linux    devkitPro (DEVKITPRO, default /opt/devkitpro) and an ESP-IDF 5.5.6
           shell (". $IDF_PATH/export.sh"), with esp-clang installed.
"""
import argparse
import hashlib
import json
import os
import platform
import shlex
import shutil
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "out"
BUILD = ROOT / "build"
WINDOWS = platform.system() == "Windows"

# The only files the build accepts: the official GBA BIOS and a verified
# USA or EUR "DS Download Station - Volume 1" dump.
BIOS_SHA1 = "300c20df6731a33952ded8c436f7f186d25d3492"
STATION_SHA1 = "f18b55f3e1259c03e10d0ecb549693b42905ceb5"
STATION_SHA1_EUR = "b734ae62dccfbf61dc98fa4793239419fada57f7"
STATION_HASHES = {STATION_SHA1: "USA", STATION_SHA1_EUR: "EUR"}

RUNNERS = ("GBARunner3-Celio-Slot1.nds", "GBARunner3-Celio-Slot2.nds")
DOWNLOAD_PLAY_TEMPLATE = "GBARunner3-Celio-DownloadPlay-template.nds"
BIOS_SIZE = 16 * 1024
BIOS_PLACEHOLDER = b"DSGBALink BIOS placeholder v1".ljust(BIOS_SIZE, b"\0")
SENDER = "GBARunner3-Celio-Sender.nds"
SENDER_EUR = "GBARunner3-Celio-Sender-EUR.nds"
FIRMWARE = {"sender": "DSGBALink-Sender.bin", "relay": "DSGBALink-Relay.bin"}
SENDER_FIRMWARE_EUR = "DSGBALink-Sender-EUR.bin"

BUNDLED = ROOT / "toolchains"
IDF_VERSION_DIR = "esp-idf-v5.5.6"


def missing_source_paths(target="all", skip_firmware=False):
    """Report source dependencies absent from this optional snapshot."""
    required = [
        "runner/libnds-1.8.3/Makefile",
        "runner/Celio/code/bootstrap/Makefile",
        "runner/Celio/configs",
        "Tools/make_embedded_settings.py",
        "Tools/make_sender.py",
    ]
    if target == "all":
        required.extend(("runner/Slot1/code/bootstrap/Makefile",
                         "runner/Slot2/code/bootstrap/Makefile",
                         "runner/Slot2/configs"))
    if target != "nds" and not skip_firmware:
        required.append("firmware/sender/CMakeLists.txt")
        if target == "all":
            required.append("firmware/relay/CMakeLists.txt")
    return [name for name in required if not (ROOT / name).exists()]


def run(command, cwd=ROOT, env=None):
    print(">", " ".join(str(part) for part in command), flush=True)
    subprocess.run([str(part) for part in command], cwd=cwd, env=env, check=True)


def sha1(path):
    return hashlib.sha1(Path(path).read_bytes()).hexdigest()


def check_inputs(bios, station):
    bios_data = bios.read_bytes()
    if len(bios_data) != BIOS_SIZE or hashlib.sha1(bios_data).hexdigest() != BIOS_SHA1:
        raise ValueError(f"{bios.name} is not the GBA BIOS (expected SHA-1 {BIOS_SHA1}).")
    region = STATION_HASHES.get(sha1(station))
    if region is None:
        raise ValueError(f"{station.name} is not a supported DS Download Station - Volume 1 "
                         f"(USA SHA-1 {STATION_SHA1}; EUR SHA-1 {STATION_SHA1_EUR}).")
    return bios_data, region


# ---- GBARunner3 runners (devkitARM) ------------------------------------------

def msys_path(path):
    """C:\\a\\b -> /c/a/b, for devkitPro's MSYS2 bash."""
    path = Path(path).resolve()
    return "/" + path.drive[0].lower() + path.as_posix()[2:]


def build_runners(folder, include_standalone):
    tools = ROOT / "Tools"
    if include_standalone:
        run([sys.executable, tools / "make_game_settings.py",
             "--target", folder / "Slot2-EmbeddedGameSettings.h"])
    run([sys.executable, tools / "make_embedded_settings.py",
         "--configs", ROOT / "runner" / "Celio" / "configs",
         "--target", folder / "Celio-EmbeddedGameSettings.h"])

    script = tools / "build_runners.sh"
    mode = "all" if include_standalone else "sender"
    if not WINDOWS:
        run(["bash", script, folder, mode])
        return
    devkitpro = BUNDLED / "devkitPro"
    if not devkitpro.is_dir():
        devkitpro = Path("C:/devkitPro")
    bash = devkitpro / "msys2" / "usr" / "bin" / "bash.exe"
    if not bash.is_file():
        raise FileNotFoundError("devkitPro was not found. Install it to C:/devkitPro or bundle it "
                                "with Tools/bundle_windows_tools.py.")
    env = dict(os.environ, DEVKITPRO=msys_path(devkitpro),
               DEVKITARM=msys_path(devkitpro / "devkitARM"))
    command = shlex.join([msys_path(script), msys_path(folder), mode])
    run([bash, "-lc", command], env=env)


# ---- ESP32-S3 firmware (ESP-IDF) ---------------------------------------------

def esp_idf():
    """(environment, python, command prefix for idf.py) for ESP-IDF 5.5.6."""
    env = dict(os.environ, IDF_TOOLCHAIN="clang")
    if not WINDOWS:
        if "IDF_PATH" not in env or not shutil.which("idf.py"):
            raise EnvironmentError("Run this from an ESP-IDF 5.5.6 shell: . $IDF_PATH/export.sh")
        return env, "python", ["idf.py"]

    espressif = BUNDLED / "Espressif"
    if not espressif.is_dir():
        espressif = Path("C:/Espressif")
    idf = espressif / "frameworks" / IDF_VERSION_DIR
    venv = espressif / "python_env" / "idf5.5_py3.11_env"
    python = venv / "Scripts" / "python.exe"
    if not idf.is_dir() or not python.is_file():
        raise FileNotFoundError(f"ESP-IDF 5.5.6 was not found in {espressif}.")
    # A bundled copy of the Python environment must point at the bundled Python.
    base = espressif / "tools" / "idf-python" / "3.11.2"
    if (base / "python.exe").is_file():
        config = (
            f"home = {base}\ninclude-system-site-packages = false\nversion = 3.11.2\n"
            f"executable = {base / 'python.exe'}\n")
        if (venv / "pyvenv.cfg").read_text() != config:
            (venv / "pyvenv.cfg").write_text(config)
    tools = espressif / "tools"
    paths = [venv / "Scripts", tools / "esp-clang/esp-19.1.2_20250312/esp-clang/bin",
             tools / "cmake/3.30.2/bin", tools / "ninja/1.12.1"]
    git = BUNDLED / "devkitPro/msys2/usr/bin"
    if git.is_dir():
        paths.append(git)  # ESP-IDF asks git for version strings
    env.update(IDF_PATH=str(idf), IDF_TOOLS_PATH=str(espressif), IDF_PYTHON_ENV_PATH=str(venv),
               PATH=os.pathsep.join(map(str, paths)) + os.pathsep + env.get("PATH", ""))
    rom_elfs = sorted((tools / "esp-rom-elfs").glob("*/"))
    if rom_elfs:
        env["ESP_ROM_ELF_DIR"] = str(rom_elfs[-1]) + os.sep  # for the debugger setup files

    return env, python, [python, idf / "tools" / "idf.py"]


def build_firmware(name, project, work, env, python, idf_py, region):
    folder = work / f"firmware-{name}"
    run(idf_py + ["-C", project, "-B", folder, f"-DSDKCONFIG={folder / 'sdkconfig'}",
                  "-DIDF_TARGET=esp32s3", "-DIDF_TOOLCHAIN=clang", "build"], env=env)
    # One image with bootloader, partition table and app, flashed at 0x0.
    flasher = json.loads((folder / "flasher_args.json").read_text())
    settings = flasher["flash_settings"]
    parts = []
    for offset, file in sorted(flasher["flash_files"].items(), key=lambda item: int(item[0], 16)):
        parts += [offset, folder / file]
    filename = SENDER_FIRMWARE_EUR if name == "sender" and region == "EUR" else FIRMWARE[name]
    target = work / "esp32-s3" / filename
    target.parent.mkdir(parents=True, exist_ok=True)
    run([python, "-m", "esptool", "--chip", "esp32s3", "merge_bin", "-o", target,
         "--flash_mode", settings["flash_mode"], "--flash_freq", settings["flash_freq"],
         "--flash_size", settings["flash_size"]] + parts, env=env)
    return target


# ---- Patcher ------------------------------------------------------------------

def apply_bios(template, bios_data):
    if len(template) < 0x160 or len(bios_data) != BIOS_SIZE:
        raise ValueError("Expected an NDS runner template and a 16 KiB BIOS.")
    arm9_start = struct.unpack_from("<I", template, 0x20)[0]
    arm9_end = arm9_start + struct.unpack_from("<I", template, 0x2C)[0]
    offset = template.find(BIOS_PLACEHOLDER, arm9_start, arm9_end)
    if (arm9_start < 0x160 or arm9_end > len(template) or offset < 0
            or template.find(BIOS_PLACEHOLDER, offset + 1, arm9_end) >= 0):
        raise ValueError("The Download Play runner template must have exactly one BIOS slot.")
    # The fixed-size replacement leaves the segment offsets and header CRC intact.
    return template[:offset] + bios_data + template[offset + BIOS_SIZE:]


def build(bios, station, skip_firmware=False, target="all"):
    missing = missing_source_paths(target, skip_firmware)
    if missing:
        raise FileNotFoundError("Download Play source snapshot is incomplete; missing: "
                                + ", ".join(missing))
    bios, station = Path(bios).resolve(strict=True), Path(station).resolve(strict=True)
    bios_data, region = check_inputs(bios, station)
    include_standalone = target == "all"
    include_firmware = target != "nds" and not skip_firmware

    with tempfile.TemporaryDirectory(prefix="dsgbalink-") as directory:
        work = Path(directory)
        build_runners(work, include_standalone)
        runner = work / "GBARunner3-Celio-DownloadPlay.nds"
        runner.write_bytes(apply_bios((work / DOWNLOAD_PLAY_TEMPLATE).read_bytes(), bios_data))

        sender = work / (SENDER if region == "USA" else SENDER_EUR)
        run([sys.executable, ROOT / "Tools" / "make_sender.py", station, runner, sender])
        outputs = [sender] if target != "esp32" else []
        if include_standalone:
            outputs.extend(work / name for name in RUNNERS)
        if include_firmware:
            # Only the assets produced in this run may enter the firmware.
            project = work / "sender"
            shutil.copytree(ROOT / "firmware" / "sender", project,
                            ignore=shutil.ignore_patterns("assets.bin", "assets.json",
                                                         "__pycache__", "build", "sdkconfig",
                                                         "sdkconfig.old"))
            run([sys.executable, project / "prepare_assets.py", sender])
            env, python, idf_py = esp_idf()
            outputs.append(build_firmware("sender", project, work, env, python, idf_py, region))
            if include_standalone:
                outputs.append(build_firmware("relay", ROOT / "firmware" / "relay",
                                              work, env, python, idf_py, region))

        for artifact in outputs:
            destination = OUT / artifact.relative_to(work)
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(artifact, destination)
            print(f"Created {destination}")
    print(f"\nBuild complete. Files are in {OUT}")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--bios", required=True, help=f"your GBA BIOS (16 KiB, SHA-1 {BIOS_SHA1})")
    parser.add_argument("--station", required=True,
                        help=("your DS Download Station - Volume 1 (USA or EUR) .nds "
                              f"(SHA-1 {STATION_SHA1} or {STATION_SHA1_EUR})"))
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--target", choices=("nds", "esp32", "all"), default="all",
                      help="build only the flashcart sender, only the ESP32-S3 sender, or all outputs")
    mode.add_argument("--skip-firmware", action="store_true", help="build all the .nds outputs")
    args = parser.parse_args()
    try:
        build(args.bios, args.station, args.skip_firmware, args.target)
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        sys.exit(f"Build failed: {error}")


if __name__ == "__main__":
    main()
