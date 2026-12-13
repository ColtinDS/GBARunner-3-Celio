# DS Download Play builders

The 1.2.4 release includes local Download Play builders for two board models. The ESP32-S3 builder addresses a rare failure at 100% in HaxxStation:

| Board | Builder | Output |
| --- | --- | --- |
| ESP32-S3 | [ESP32-S3 Download Play Builder.zip](ESP32-S3/ESP32-S3%20Download%20Play%20Builder.zip) | `DSGBALink-Sender-ESP32-S3.bin` |
| Original ESP32 / NodeMCU ESP-32S | [ESP-32S Download Play Builder.zip](ESP-32S/ESP-32S%20Download%20Play%20Builder.zip) | `ESP-32S.bin` |

Both builders need Python installed on your Windows PC. If needed, get [Python 3.11.9 or newer](https://www.python.org/downloads/release/python-3119/) and choose the **Windows installer (64-bit)**. Extract the builder for your board and open its `Build-Windows.cmd`; you do not need to open Python yourself. Each builder uses an included runner template.

Each builder needs your own 16 KiB GBA BIOS dump and legally dumped USA DS Download Station Volume 1. Neither input nor a generated sender is distributed. Each builder saves one firmware `.bin` in `out`. Follow the included README for your model.

After building, open the [ESP Web Tool flashing website](https://esptool.spacehuhn.com/) in desktop Chrome or Edge. Click **Connect** and select the board's USB serial **COM port**; for ESP32-S3, make sure it is the port that appears when you plug in that board. Select the generated `.bin`, enter `0x0` in the website's flash-address field, and click **Program**.

On a DS or DS Lite, open **DS Download Play**, select **HaxxStation**, then select **GBARunner3** from the Download Station menu and confirm the download. The builder puts your BIOS into the downloaded runner; a physical Slot 2 GBA cartridge supplies the game when no SD card is available. Power off the console before inserting the cartridge.

Restart the ESP32 sender between Download Play attempts, whether the previous attempt succeeded or failed. In 1.2.4, it may take several attempts for GBARunner3 to launch. Restart the sender before each retry; reliability is still being fine-tuned for future hotfixes.

If the DS connection keeps dropping after flashing an ESP32-S3 board with two USB-C ports, reflash the same `.bin` through the other USB-C port—the one you did not use for the first flash. Once flashed, either USB-C port can power the board.

Both board models' Download Play senders have been tested on real hardware. The standard flashcart or TWiLight Menu++ runner remains available independently of Download Play.

After downloading the runner, Celio connectivity requires a board running the separate [Celio relay firmware](../Celio%20Relay/README.md). A single ESP32 board must be reflashed between sender and relay modes, or use a second board.

The GitHub repository also retains the full ESP32-S3 creator source in its `Download Play` folder. Its Windows entry point is `Build-Windows.cmd`; its source layout is described in [BUILD.md](BUILD.md). The model ZIPs above package standalone copies for the release.

## Credits

- **Gericom** created GBARunner3 and HaxxStation, used by the Download Play senders.
- **shutterbug2000** and **Apache Thunder** contributed to HaxxStation.
- **Shinygati** developed the ESP32 sender firmware used as a base.
