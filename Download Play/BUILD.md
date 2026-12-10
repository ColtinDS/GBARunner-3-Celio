# Download Play build and source layout

For most users, extract the [builder ZIP for your ESP32 model](README.md), then run its `Build-Windows.cmd`. The source files below explain how the builder works; you do not need to edit them to create firmware.

| File | Role |
| --- | --- |
| `Build-Windows.cmd` | Starts the Windows builder |
| `build_gui.py` | Lets you choose the two local input files and shows validation results |
| `create_senders.py` | Runs the build and selects the requested output |
| `build.py` | Compiles the DS runner and fills its BIOS slot |
| `Tools/make_sender.py` | Creates the Download Play sender from the selected Download Station dump |
| `Tools/patch_esp32_sender.py` | Places the sender assets in the ESP32-S3 firmware base and checks the result |

`Build-Windows.cmd` opens the local builder. `build_gui.py` checks the selected inputs, and `create_senders.py` builds the two outputs. `build.py` and `Tools/build_runners.sh` compile the runner with the project-local `runner/libnds-1.8.3` and settings from `runner/Celio/configs`. `Tools/make_sender.py` patches the user's Download Station dump with the built runner. `firmware/sender/prepare_assets.py` packs the sender's Download Play files, and `Tools/patch_esp32_sender.py` places them into the included sanitized ESP32-S3 firmware base.

The builder does not contain a BIOS, Download Station dump, or compiled sender. `firmware/base/Sanitized-DSGBALink-Sender-Base.bin` retains the verified firmware program but has its embedded asset payload cleared. The patcher checks its hash before use. With the same generated assets, this clean base produces a byte-identical `.bin` to the original verified base. The `firmware/sender` tree also contains the sender firmware source, but this builder patches the included base rather than compiling that source with ESP-IDF.

The clean local ESP32-S3 build produced an `.nds` and `.bin`. The owner has confirmed the ESP32-S3 Download Play sender works on real hardware. Its builder compiles a separate Download Play runner; this does not recreate the published standard 1.2.1 `.nds`.

The ESP-32S builder includes the project-local DS library archives used for the hardware-tested image. It checks the final firmware SHA-256 before copying it to `out/ESP-32S.bin`.

For 1.2.3, model-specific ZIPs in `ESP32-S3` and `ESP-32S` provide standalone local builders. Extract the one for your board and follow its own README and BUILD.md. Neither ZIP distributes a BIOS, Download Station dump, or generated sender.
