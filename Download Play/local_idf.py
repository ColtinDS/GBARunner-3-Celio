"""Locate the existing local ESP-IDF 5.5.6 toolchain for a C source rebuild.

The one-click asset builder does not import this module or need ESP-IDF.
"""

import os
from pathlib import Path


ROOT = Path(__file__).resolve().parent
choices = []
if os.environ.get("DSGBALINK_TOOLCHAINS"):
    choices.append(Path(os.environ["DSGBALINK_TOOLCHAINS"]))
choices.extend((
    ROOT / "toolchains",
    ROOT.parent / "download-play-esp32s-port" / "toolchains",
    Path.home() / "Documents" / "DS CELIO" / "download-play-esp32s-port" / "toolchains",
))
TOOLCHAINS = next((path for path in choices if
                   (path / "esp-idf-v5.5.6" / "tools" / "idf.py").is_file()), None)
BUNDLED = TOOLCHAINS


def esp_idf(toolchain="gcc"):
    if TOOLCHAINS is None:
        raise FileNotFoundError(
            "Local ESP-IDF 5.5.6 toolchain not found. Set DSGBALINK_TOOLCHAINS "
            "to the folder containing esp-idf-v5.5.6 and idf-tools.")
    idf = TOOLCHAINS / "esp-idf-v5.5.6"
    espressif = TOOLCHAINS / "idf-tools"
    venv = espressif / "python_env" / "idf5.5_py3.11_env"
    python = venv / "Scripts" / "python.exe"
    if not python.is_file():
        raise FileNotFoundError(f"Local ESP-IDF Python environment missing: {python}")
    tools = espressif / "tools"
    paths = [venv / "Scripts", tools / "cmake/3.30.2/bin",
             tools / "ninja/1.12.1"]
    if toolchain == "gcc":
        gcc_bins = sorted(tools.glob("xtensa-esp-elf/*/xtensa-esp-elf/bin"))
        if not gcc_bins:
            raise FileNotFoundError("Local ESP-IDF Xtensa GCC toolchain missing")
        paths.insert(1, gcc_bins[-1])
    else:
        raise ValueError(f"Unsupported toolchain: {toolchain}")
    env = dict(os.environ, IDF_TOOLCHAIN=toolchain, IDF_PATH=str(idf),
               IDF_TOOLS_PATH=str(espressif), IDF_PYTHON_ENV_PATH=str(venv))
    env["PATH"] = os.pathsep.join(map(str, paths)) + os.pathsep + env.get("PATH", "")
    rom_elfs = sorted((tools / "esp-rom-elfs").glob("*/"))
    if rom_elfs:
        env["ESP_ROM_ELF_DIR"] = str(rom_elfs[-1]) + os.sep
    return env, python, [python, idf / "tools" / "idf.py"]
