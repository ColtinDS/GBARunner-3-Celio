# Download Play build and source layout

Install [Python 3.11.9 or newer](https://www.python.org/downloads/release/python-3119/) on your Windows PC and select **Add Python to PATH** during installation. Then extract the [builder ZIP for your board](README.md) and open its `Build-Windows.cmd`. The builder uses Python for you; you do not need to edit source files or open a command prompt.

| ESP32-S3 source | Role |
| --- | --- |
| `Build-Windows.cmd` and `build_gui.py` | Open the Windows builder and check your BIOS and Download Station files |
| `create_senders.py` | Fill the included runner template, create temporary sender assets, and save only the ESP32-S3 `.bin` |
| `runner/template/GBARunner3-Celio-DownloadPlay-template.nds` | BIOS-free Download Play runner template checked before each build |
| `Tools/make_sender.py` | Create the temporary sender from your Download Station dump |
| `firmware/sender/prepare_assets.py` | Pack the files served over Download Play |
| `Tools/patch_esp32_sender.py` | Fill the sanitized ESP32-S3 firmware base and check its image checksum and hash |

The ESP32-S3 builder does not compile its runner or the ESP32 firmware during the normal Windows build. The retained runner and firmware source trees are for developers inspecting the project. The original ESP-32S builder also uses an included runner template and saves one `.bin`.

Neither builder ZIP contains your BIOS, Download Station dump, or a generated sender. Keep the generated `out` file private. To flash the ESP32-S3 `.bin`, open the [ESP Web Tool flashing website](https://esptool.spacehuhn.com/), click **Connect**, choose the ESP32-S3's USB serial **COM port**, enter `0x0` in the website's flash-address field, and click **Program**.
