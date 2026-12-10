# Build notes for GBARunner 3 Celio 1.2.3

The 1.2.3 release ZIP keeps the published 1.2.1 NDS, bridge, and settings unchanged. It packages ESP32-S3 and original ESP-32S Download Play builders under `Download Play`, and relay firmware under `Celio Relay`. Each builder has its own build instructions and needs the user's local BIOS and Download Station dump. The runner source includes changes committed for 1.2.1, but a fresh build does not reproduce the published 1.2.1 binary. See [Download Play/BUILD.md](<Download Play/BUILD.md>).

The single runner source is in `Source/Runner`. It includes the ARM7, ARM9, bootstrap, and bundled libtwl components. The build uses the project-local libnds 1.8.3 in `Source/libnds-1.8.3`.

## Find the right source

| What you want to inspect | Start here |
| --- | --- |
| Standard DS runner | `Source/Runner` (includes 1.2.1 changes; rebuild is not verified to match the release) |
| ESP32-S3 Download Play builder | `Download Play/Build-Windows.cmd`, then `build_gui.py` and `create_senders.py` |
| Original ESP-32S Download Play builder | `Download Play/ESP-32S/ESP-32S Download Play Builder.zip` |
| Celio relay firmware | `ESP32/source/RubyCelioRelay/RubyCelioRelay.ino` |
| Windows bridge | `PC Bridge/bridge.py` and `PC Bridge/README.md` |

The two Download Play builder ZIPs contain their own README and BUILD.md. Start with those guides when building a sender. `Celio Relay` contains the firmware files to flash; `ESP32/source` contains the relay sketch.

## Nintendo DS runner

From this folder in devkitPro MSYS2 Bash, run the script and pass an absolute build output path without spaces. It creates a fresh subdirectory, saves `GBARunner 3 Celio 1.2.0.nds` there, and prints its SHA-256 hash.

    bash Source/rebuild.sh /c/nds-build

The script defaults to C:\devkitPro. Set DEVKITPRO and DEVKITARM to the MSYS2 paths for a different installation. It links against the bundled project-local libraries, so the installed SDK keeps its existing libraries.

## ESP32 firmware

To install the included firmware images, follow the [ESP32 setup guide](ESP32/README.md).

### Rebuild the ESP32 sketch

The sketch is in ESP32/source/RubyCelioRelay and builds for every ESP32 chip with Wi-Fi. Use Arduino CLI with Espressif ESP32 core 3.3.12, run from the repository root, and pick the board line for your chip:

    arduino-cli compile --fqbn <board> --output-dir .\esp32-build .\ESP32\source\RubyCelioRelay

| Firmware file | `<board>` |
| --- | --- |
| ESP32 UART | `esp32:esp32:esp32:FlashMode=dio,FlashSize=4M` |
| ESP32-S2 UART / USB | `esp32:esp32:esp32s2:FlashMode=dio,FlashSize=4M,CDCOnBoot=default` / `...,CDCOnBoot=cdc` |
| ESP32-S3 UART / USB | `esp32:esp32:esp32s3:FlashMode=dio,FlashSize=4M,CDCOnBoot=default` / `...,USBMode=hwcdc,CDCOnBoot=cdc` |
| ESP32-C3 UART / USB | `esp32:esp32:esp32c3:FlashMode=dio,FlashSize=4M,CDCOnBoot=default` / `...,CDCOnBoot=cdc` |
| ESP32-C5 UART / USB | `esp32:esp32:esp32c5:FlashMode=dio,FlashSize=4M,CDCOnBoot=default` / `...,CDCOnBoot=cdc` |
| ESP32-C6 UART / USB | `esp32:esp32:esp32c6:FlashMode=dio,FlashSize=4M,CDCOnBoot=default` / `...,CDCOnBoot=cdc` |

UART builds talk on the chip's serial pins, which a USB-to-serial chip carries to the PC. USB builds talk on the chip's own USB port. The merged flash image is RubyCelioRelay.ino.merged.bin in the build output; rename it to match the table and flash it with the [ESP Web Tool](https://esptool.spacehuhn.com/) at address `0x0`.

## Windows browser bridge

The Windows entry point is `PC Bridge/Open Celio Bridge.cmd`. On first run, it uses the installed Python 3.10+ to create an isolated `.venv` and install `requirements.txt`. It then launches `bridge.py` each time you open it. The server listens on a loopback address and opens `index.html` in the default browser. Opening the HTML directly shows the start instructions.

To start from source manually in PowerShell, open the **PC Bridge** folder and run

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -B bridge.py
```

Use `--no-browser` to start the service and print its URL for manual opening. Use `--server` to target a local Celio reference server during development.
