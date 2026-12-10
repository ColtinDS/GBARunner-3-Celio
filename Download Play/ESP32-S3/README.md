# ESP32-S3 Download Play

Extract `ESP32-S3 Download Play Builder.zip` and follow its included README. Install [Python](https://www.python.org/downloads/release/python-3119/) and [devkitPro with Nintendo DS development tools](https://github.com/devkitPro/installer/releases) on your Windows PC; the builder uses them for you. Supply your own 16 KiB GBA BIOS and legally dumped USA DS Download Station Volume 1. The builder creates `out/DSGBALink-Sender-ESP32-S3.bin` to flash at address `0x0`, plus `out/GBARunner3-Celio-Sender.nds` for a second DS with a flashcart. Neither generated sender is included here.

Flash the generated `.bin` with the [ESP Web Tool](https://esptool.spacehuhn.com/). Select the board's serial port, enter `0x0` as the address, and click **Program**.

The owner confirmed the ESP32-S3 Download Play sender works on real hardware. For Celio after Download Play, use the separate [ESP32-S3 relay](../../Celio%20Relay/ESP32-S3/README.md).
