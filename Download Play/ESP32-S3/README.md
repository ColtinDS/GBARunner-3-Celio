# ESP32-S3 Download Play

The 1.2.4 builder addresses a rare failure at 100% in HaxxStation. Extract `ESP32-S3 Download Play Builder.zip` and follow its included README. Install [Python 3.11.9 or newer](https://www.python.org/downloads/release/python-3119/) on your Windows PC. Supply your own 16 KiB GBA BIOS and legally dumped USA DS Download Station Volume 1. The builder creates `out/DSGBALink-Sender-ESP32-S3.bin`; no generated sender is included here.

Flash the generated `.bin` on the [ESP Web Tool flashing website](https://esptool.spacehuhn.com/) in desktop Chrome or Edge. Click **Connect** and select the ESP32-S3's USB serial **COM port**. If several ports appear, unplug and reconnect the board to identify its port. Select the `.bin`, enter `0x0` in the website's flash-address field, and click **Program**.

On a DS or DS Lite, open **DS Download Play**, select **HaxxStation**, then select **GBARunner3** from the Download Station menu and confirm the download. The builder puts your BIOS into the downloaded runner; a physical Slot 2 GBA cartridge supplies the game when no SD card is available. Power off the console before inserting the cartridge.

Restart the ESP32-S3 sender between Download Play attempts, whether the previous attempt succeeded or failed. In 1.2.4, it may take several attempts for GBARunner3 to launch. Restart the sender before each retry; reliability is still being fine-tuned for future hotfixes.

If the DS connection keeps dropping after flashing a board with two USB-C ports, reflash the same `.bin` through the other USB-C port—the one you did not use for the first flash. Once flashed, either USB-C port can power the board.

The owner confirmed the ESP32-S3 Download Play sender works on real hardware. For Celio after Download Play, use the separate [ESP32-S3 relay](../../Celio%20Relay/ESP32-S3/README.md).
