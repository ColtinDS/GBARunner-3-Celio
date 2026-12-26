# Build notes for GBARunner 3 Celio 1.2.5

The 1.2.5 release ZIP includes the ready-to-use runner, Windows bridge, Celio relay firmware and updated Download Play builders for the ESP32-S3 and original ESP-32. Both builders use an included BIOS-free template, need your local BIOS and Download Station dump, and save one ESP32 `.bin`. See [Download Play/BUILD.md](<Download Play/BUILD.md>). The runner source includes Shinygati's 1.2.1 changes.

The runner code is in `Runner/GBARunner3`. It includes the ARM7, ARM9, bootstrap, and bundled libtwl components. The developer build uses the project-local libnds 1.8.3 in `Runner/libnds-1.8.3`.

## Find the right source

| What you want to inspect | Start here |
| --- | --- |
| Standard DS runner | `Runner/GBARunner3` (includes Shinygati's 1.2.1 changes) |
| ESP32-S3 Download Play builder | `Download Play/ESP-32S3/ESP-32S3 1.2.5 Builder.zip` or the root `Download Play/Build-Windows.cmd` |
| Original ESP-32 Download Play builder | `Download Play/ESP-32/ESP-32 1.2.5 Builder.zip` |
| Celio relay firmware | `Celio Relay/CelioRelay/CelioRelay.ino` |
| Windows bridge | `PC Bridge/bridge.py` and `PC Bridge/README.md` |

The two Download Play builder ZIPs contain their own README. Start with those guides when building a sender. `Celio Relay` contains both the firmware files to flash and the relay sketch.

## Nintendo DS runner source

The release ZIP already includes the ready-to-use `.nds`. `Runner/GBARunner3` contains its 1.2.1 source changes. For a separate local developer build, run `bash Runner/rebuild.sh /c/nds-build` from devkitPro MSYS2 Bash. The script creates `GBARunner3-Celio-source-build.nds` in a new output folder.

## ESP32 firmware

To install the included firmware images, follow the [Celio relay guide](<Celio Relay/README.md>).

### Rebuild the ESP32 sketch

The sketch is in `Celio Relay/CelioRelay`. The board settings below cover the listed ESP32 models. Use Arduino CLI with Espressif ESP32 core 3.3.12 from the repository root, and pick the board line for your chip:

    arduino-cli compile --fqbn <board> --output-dir .\esp32-build ".\Celio Relay\CelioRelay"

| Firmware file | `<board>` |
| --- | --- |
| ESP32 UART | `esp32:esp32:esp32:FlashMode=dio,FlashSize=4M` |
| ESP32-S2 UART / USB | `esp32:esp32:esp32s2:FlashMode=dio,FlashSize=4M,CDCOnBoot=default` / `...,CDCOnBoot=cdc` |
| ESP32-S3 UART / USB | `esp32:esp32:esp32s3:FlashMode=dio,FlashSize=4M,CDCOnBoot=default` / `...,USBMode=hwcdc,CDCOnBoot=cdc` |
| ESP32-C3 UART / USB | `esp32:esp32:esp32c3:FlashMode=dio,FlashSize=4M,CDCOnBoot=default` / `...,CDCOnBoot=cdc` |
| ESP32-C5 UART / USB | `esp32:esp32:esp32c5:FlashMode=dio,FlashSize=4M,CDCOnBoot=default` / `...,CDCOnBoot=cdc` |
| ESP32-C6 UART / USB | `esp32:esp32:esp32c6:FlashMode=dio,FlashSize=4M,CDCOnBoot=default` / `...,CDCOnBoot=cdc` |

UART builds talk on the chip's serial pins, which a USB-to-serial chip carries to the PC. USB builds talk on the chip's own USB port. The merged flash image is `CelioRelay.ino.merged.bin` in the build output; flash it with the [ESP Web Tool](https://esptool.spacehuhn.com/) at address `0x0`.

## Windows browser bridge

The updated 1.2.5 ZIP includes the same [bridge.py](<PC Bridge/bridge.py>) as this source tree. When the bridge opens an Espressif native USB port (vendor ID `0x303A`), it raises DTR so the relay can send data. On USB-to-UART adapters it leaves DTR and RTS low.

The Windows entry point is `PC Bridge/Open Celio Bridge.cmd`. On first run, it uses the installed Python 3.10+ to create an isolated `.venv` and install `requirements.txt`. It then launches `bridge.py` each time you open it. The server listens on a loopback address and opens `index.html` in the default browser. Opening the HTML directly shows the start instructions.

To start from source manually in PowerShell, open the **PC Bridge** folder and run

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -B bridge.py
```

Use `--no-browser` to start the service and print its URL for manual opening. Use `--server` to target a local Celio reference server during development.
