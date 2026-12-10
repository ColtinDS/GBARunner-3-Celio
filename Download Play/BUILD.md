# Download Play build and source layout

For the 1.2.3 setup, install [Python](https://www.python.org/downloads/release/python-3119/) and [devkitPro with Nintendo DS development tools](https://github.com/devkitPro/installer/releases) on your Windows PC. Extract the [builder ZIP for your board](README.md), then run its `Build-Windows.cmd`. The installed tools run through the builder; you do not need to open them yourself.

The ESP32-S3 package restores the 1.2.2 devkitPro workflow. The original ESP-32S package is unchanged and uses an included runner template.

| ESP32-S3 source | Role |
| --- | --- |
| `Build-Windows.cmd` and `build_gui.py` | Open the Windows builder and check your two selected files |
| `create_senders.py` | Run the complete sender build |
| `build.py` and `Tools/build_runners.sh` | Compile the Download Play runner with devkitPro and insert your BIOS |
| `Tools/make_sender.py` | Create the sender from your Download Station dump and compiled runner |
| `firmware/sender/prepare_assets.py` | Pack the files served over Download Play |
| `Tools/patch_esp32_sender.py` | Fill the sanitized ESP32-S3 firmware base and check its image checksum and hash |

The default ESP32-S3 build saves `DSGBALink-Sender-ESP32-S3.bin` and `GBARunner3-Celio-Sender.nds` in `out`. Flash the `.bin` to the ESP32-S3; the `.nds` is for a second DS with a flashcart. The ESP-32S builder saves `ESP-32S.bin` in its own `out` folder.

Neither builder ZIP contains your BIOS, Download Station dump, or a generated sender. Keep the generated files private. The ESP32-S3 builder patches its included sanitized firmware base; it does not compile ESP32 firmware with ESP-IDF. Flash the generated `.bin` with the [ESP Web Tool](https://esptool.spacehuhn.com/) at address `0x0`.
