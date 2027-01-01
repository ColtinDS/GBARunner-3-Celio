# Build notes for GBARunner 3 Celio 1.4.0 (final)

The 1.4.0 release ZIP includes the ready-to-use runner, Windows bridge, six Celio relay firmware choices, and six Download Play sender builders. Each sender builder uses an included BIOS-free template, needs your local BIOS and Download Station dump, and saves one board-specific `.bin`. See [Download Play/BUILD.md](<Download Play/BUILD.md>). The runner source includes Shinygati's 1.2.1 changes.

The runner code is in `Runner/GBARunner3`. It includes the ARM7, ARM9, bootstrap, and bundled libtwl components. The developer build uses the project-local libnds 1.8.3 in `Runner/libnds-1.8.3`.

## Find the right source

| What you want to inspect | Start here |
| --- | --- |
| Standard DS runner | `Runner/GBARunner3` (includes Shinygati's 1.2.1 changes) |
| ESP32-S3 Download Play builder | `Download Play/ESP-32S3/ESP-32S3 1.3.0 Builder.zip` or the root `Download Play/Build-Windows.cmd` |
| Original ESP-32 Download Play builder | `Download Play/ESP-32/ESP-32 1.3.0 Builder.zip` |
| ESP32-S2 / C3 / C5 / C6 builders | Matching ZIP under `Download Play/ESP32-S2`, `ESP32-C3`, `ESP32-C5`, or `ESP32-C6` |
| Celio relay firmware | `Celio Relay/CelioRelay/CelioRelay.ino` |
| Windows bridge | `PC Bridge/bridge.py` and `PC Bridge/README.md` |

The 1.4.0 update changes the Windows bridge. All six Download Play builder ZIPs retain their 1.3.0 names and contain their own README and sender source. Start with the guide in the matching ZIP. `Celio Relay` contains the firmware files to flash and the shared relay sketch.

## Nintendo DS runner source

The release ZIP already includes the ready-to-use `.nds`. `Runner/GBARunner3` contains its 1.2.1 source changes. For a separate local developer build, run `bash Runner/rebuild.sh /c/nds-build` from devkitPro MSYS2 Bash. The script creates `GBARunner3-Celio-source-build.nds` in a new output folder.

## ESP32 firmware

To install the included firmware images, follow the [Celio relay guide](<Celio Relay/README.md>).

### Download Play sender

For local builds, see the [builder inputs and Windows ESP-IDF layout](<Download Play/BUILD.md>). The standard sender builders need Python and the two private inputs. Only a fresh C compile uses the ESP-IDF toolchain.

### Rebuild the ESP32 sketch

The sketch is in `Celio Relay/CelioRelay`. The board settings below cover the listed ESP32 models. Use Arduino CLI with Espressif ESP32 core 3.3.12 from the repository root, and pick the board line for your chip:

    arduino-cli compile --fqbn <board> --output-dir .\esp32-build ".\Celio Relay\CelioRelay"

| Target and serial interface | `<board>` |
| --- | --- |
| ESP32 UART | `esp32:esp32:esp32:FlashMode=dio,FlashSize=4M` |
| ESP32-S2 UART / USB | `esp32:esp32:esp32s2:FlashMode=dio,FlashSize=4M,CDCOnBoot=default` / `...,CDCOnBoot=cdc` |
| ESP32-S3 UART / USB | `esp32:esp32:esp32s3:FlashMode=dio,FlashSize=4M,CDCOnBoot=default` / `...,USBMode=hwcdc,CDCOnBoot=cdc` |
| ESP32-C3 UART / USB | `esp32:esp32:esp32c3:FlashMode=dio,FlashSize=4M,CDCOnBoot=default` / `...,CDCOnBoot=cdc` |
| ESP32-C5 UART / USB | `esp32:esp32:esp32c5:FlashMode=dio,FlashSize=4M,CDCOnBoot=default` / `...,CDCOnBoot=cdc` |
| ESP32-C6 UART / USB | `esp32:esp32:esp32c6:FlashMode=dio,FlashSize=4M,CDCOnBoot=default` / `...,CDCOnBoot=cdc` |

The packaged relay choices use UART for the original ESP32, S3 and C3 and native USB for S2, C5 and C6. In the table, `...` stands for the same board prefix through `FlashSize=4M`. Each row gives separate alternatives for local compilation.

UART builds talk on the chip's serial pins, which a USB-to-serial chip carries to the PC. USB builds talk on the chip's own USB port. The merged flash image is `CelioRelay.ino.merged.bin` in the build output; flash it with the [ESP Web Tool](https://esptool.spacehuhn.com/) at address `0x0`.

## Windows browser bridge

The 1.4.0 ZIP includes the same [bridge.py](<PC Bridge/bridge.py>) as this source tree. When the bridge opens an Espressif native USB port (vendor ID `0x303A`), it raises DTR so the relay can send data. On USB-to-UART adapters it leaves DTR and RTS low.

The Windows entry point is `PC Bridge/Open Celio Bridge.cmd`. On first run, it uses the installed Python 3.10+ to create an isolated `.venv` and install `requirements.txt`. It then launches `bridge.py` each time you open it. The server listens on a loopback address and opens `index.html` in the default browser. Opening the HTML directly shows the start instructions.

To start from source manually in PowerShell, open the **PC Bridge** folder and run

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -B bridge.py
```

Use `--no-browser` to start the service and print its URL for manual opening. Use `--server` to target a local Celio reference server during development.

### Regional routing

The [official Celio client configuration](https://github.com/Celio-Link/Celio-Client/blob/616e330007a5801647d0daf939703f0faf7897f1/src/environments/environment.prod.ts) defines the two regions. Hosting compares HTTPS `/ping` times. Joining uses the room code range directly. The Socket.IO WebSocket handshake includes a client ID and `protocolVersion` set to `1`. Both the current player-state reply and the earlier `full` field are supported. An explicit `--server URL` bypasses regional selection, which is useful for a local server.

### Offline bridge checks

After installing the bridge dependencies above, run this from the **PC Bridge** folder in the source checkout.

```powershell
.\.venv\Scripts\python.exe -B -m unittest discover -s ..\tests -p "test_pc_bridge.py" -v
```

The [test suite](tests/test_pc_bridge.py) uses simulated serial and Socket.IO connections. It checks port behavior, missing messages, regional routing, room replies and retries. It does not open a COM port or create a live room.

### Check the DS connection

In the PC Bridge, select the relay’s COM port and click **Open port**. With the game running on the DS, press **L + R + SELECT** to turn Wi-Fi on. Watch **Activity** for `DS-HELLO`, `PONG`, then `DS-PONG-OK`. The serial port status reads **DS Wi-Fi round trip passed** when the DS connects.

**Known Wi-Fi quirk** — The first attempt occasionally fails. If the check doesn’t finish, press **L + R + SELECT** once to turn Wi-Fi off, then press it again to turn Wi-Fi back on. Repeat until you see **DS Wi-Fi round trip passed**.
