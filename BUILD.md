# Rebuild GBARunner 3 Celio 1.1.0

The two runner source trees are in Source. Each contains the ARM7, ARM9, bootstrap, and bundled libtwl components. They share the bundled libnds 1.8.3 prefix. The verified builds use devkitARM GCC 16.1.0 and ndstool 2.3.1.

## Nintendo DS runners

From this folder in devkitPro MSYS2 Bash, select the script for the runner you want. Pass an absolute build output path without spaces. Each script creates its own fresh subdirectory, saves `GBARunner 3 Celio 1.1.0 Slot 1.nds` or `GBARunner 3 Celio 1.1.0 Slot 2.nds` there, and prints its SHA-256 hash.

    bash Source/rebuild-slot1.sh /c/nds-build
    bash Source/rebuild-slot2.sh /c/nds-build

The scripts default to C:\devkitPro. Set DEVKITPRO and DEVKITARM to the MSYS2 paths for a different installation. The scripts link against the bundled project-local libraries, so the installed SDK keeps its existing libraries.

## ESP32-S3 firmware

To install the included firmware image, follow the [ESP32-S3 setup guide](ESP32-S3/README.md).

### Rebuild the ESP32-S3 sketch


The sketch is in ESP32-S3/source/RubyCelioRelay. To compile with Arduino CLI and Espressif ESP32 core 3.3.12, run this from the handoff root.

    arduino-cli compile --fqbn esp32:esp32:esp32s3:FlashMode=dio,FlashSize=4M,CDCOnBoot=default --output-dir .\esp32-build .\ESP32-S3\source\RubyCelioRelay

The verified settings were ESP32-S3 Dev Module, 4 MB flash, DIO, 80 MHz and USB CDC On Boot disabled. The merged flash image is named RubyCelioRelay.ino.merged.bin in the build output.

## Windows browser bridge

The Windows entry point is `PC Bridge/Open Celio Bridge.cmd`. On first run, it uses the installed Python 3.10+ to create an isolated `.venv` and install `requirements.txt`. It then launches `bridge.py` each time you open it. The server listens on a loopback address and opens `index.html` in the default browser. Opening the HTML directly shows the start instructions.

To start from source manually in PowerShell, open the **PC Bridge** folder and run

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -B bridge.py
```

Use `--no-browser` to start the service and print its URL for manual opening. Use `--server` to target a local Celio reference server during development.
