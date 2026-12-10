# Download Play build and source layout

For most users, extract the [builder ZIP for your ESP32 model](README.md), then run its `Build-Windows.cmd`. The source files below explain how the builder works; you do not need to edit them to create firmware.

| File | Role |
| --- | --- |
| `Build-Windows.cmd` | Starts the Windows builder |
| `build_gui.py` | Lets you choose the two local input files and shows validation results |
| `create_senders.py` | Fills the S3 runner template, makes temporary assets, and saves only the S3 `.bin` |
| `runner/template/GBARunner3-Celio-DownloadPlay-template.nds` | BIOS-free S3 Download Play runner template |
| `build.py` and `Tools/build_runners.sh` | Optional developer source rebuild; the normal S3 builder does not call these compile steps |
| `Tools/make_sender.py` | Creates the Download Play sender from the selected Download Station dump |
| `Tools/patch_esp32_sender.py` | Places the sender assets in the ESP32-S3 firmware base and checks the result |

`Build-Windows.cmd` opens the local builder. `build_gui.py` checks the selected inputs, and `create_senders.py` fills the template with the selected BIOS. `Tools/make_sender.py` uses the user's Download Station dump to create a temporary sender. `firmware/sender/prepare_assets.py` packs its Download Play files, and `Tools/patch_esp32_sender.py` places them into the included sanitized ESP32-S3 firmware base. Only `DSGBALink-Sender-ESP32-S3.bin` is saved in `out`. The original runner source remains in `runner/Celio` for reference; the Windows builder does not compile it.

The builder does not contain a BIOS, Download Station dump, or compiled sender. `firmware/base/Sanitized-DSGBALink-Sender-Base.bin` retains the verified firmware program but has its embedded asset payload cleared. The patcher checks its hash before use. With the same generated assets, this clean base produces a byte-identical `.bin` to the original verified base. The `firmware/sender` tree also contains the sender firmware source, but this builder patches the included base rather than compiling that source with ESP-IDF.

The revised ESP32-S3 builder produced only a `.bin` using Python. The owner built and used that image on real hardware. Its temporary Download Play runner is separate from the ready-to-use standard `.nds` in the release ZIP.

For 1.2.3, model-specific ZIPs in `ESP32-S3` and `ESP-32S` provide standalone local builders. Extract the one for your board and follow its own README and BUILD.md. Neither ZIP distributes a BIOS, Download Station dump, or generated sender. After building, flash the generated `.bin` with the [ESP Web Tool](https://esptool.spacehuhn.com/) at address `0x0`.
