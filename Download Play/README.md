# DS Download Play builders

The 1.2.3 release includes local Download Play builders for two board models:

| Board | Builder | Output |
| --- | --- | --- |
| ESP32-S3 | [ESP32-S3 Download Play Builder.zip](ESP32-S3/ESP32-S3%20Download%20Play%20Builder.zip) | `DSGBALink-Sender-ESP32-S3.bin` |
| Original ESP32 / NodeMCU ESP-32S | [ESP-32S Download Play Builder.zip](ESP-32S/ESP-32S%20Download%20Play%20Builder.zip) | `ESP-32S.bin` |

Extract the builder for your board and follow its included README. Each builder needs your own 16 KiB GBA BIOS dump and legally dumped USA DS Download Station Volume 1. Neither input nor a generated sender is distributed. The ESP32-S3 builder uses a local Windows devkitPro installation; the ESP-32S builder uses its included BIOS-free runner template. Both produce firmware to flash at address `0x0`.

After building, open the [ESP Web Tool](https://esptool.spacehuhn.com/) in desktop Chrome or Edge, connect your board, select the generated `.bin`, set the address to `0x0`, and click **Program**.

Both board models' Download Play senders have been tested on real hardware. The standard flashcart or TWiLight Menu++ runner remains available independently of Download Play.

After downloading the runner, Celio connectivity requires a board running the separate [Celio relay firmware](../Celio%20Relay/README.md). A single ESP32 board must be reflashed between sender and relay modes, or use a second board.

The GitHub repository also retains the full ESP32-S3 creator source in its `Download Play` folder. Its Windows entry point is `Build-Windows.cmd`; its source layout is described in [BUILD.md](BUILD.md). The model ZIPs above package standalone copies for the release.

## Credits

- **Gericom** created GBARunner3 and HaxxStation, used by the Download Play senders.
- **shutterbug2000** and **Apache Thunder** contributed to HaxxStation.
- **Shinygati** developed the ESP32 sender firmware used as a base.
