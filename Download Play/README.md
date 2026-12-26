# DS Download Play builders

Version 1.2.5 updates both Download Play senders with a major transfer reliability hotfix. Choose the builder for your board:

| Board | Builder | Output |
| --- | --- | --- |
| ESP-32S3 | [ESP-32S3 1.2.5 Builder.zip](ESP-32S3/ESP-32S3%201.2.5%20Builder.zip) | `ESP-32S3-1.2.5.bin` |
| Original ESP-32 | [ESP-32 1.2.5 Builder.zip](ESP-32/ESP-32%201.2.5%20Builder.zip) | `ESP-32-1.2.5.bin` |

Both builders need Python installed on your Windows PC. If needed, get [Python 3.11.9 or newer](https://www.python.org/downloads/release/python-3119/) and choose the **Windows installer (64-bit)**. Extract the builder for your board and open `Build with my files.cmd`; you do not need to open Python yourself. Each builder uses a BIOS-free runner template and a sanitized firmware base.

Select your own 16 KiB GBA BIOS dump and legally dumped USA DS Download Station Volume 1. The first build needs an internet connection to fetch the HaxxStation source. Your two files stay on your PC.

In the **Save** dialog, choose where to save the firmware `.bin`. If you run `build_bin.py` from the command line, the default location is the `out` folder.

After building, open the [ESP Web Tool flashing website](https://esptool.spacehuhn.com/) in desktop Chrome or Edge. Click **Connect** and select the board's USB serial **COM port**; for ESP32-S3, make sure it is the port that appears when you plug in that board. Select the generated `.bin`, enter `0x0` in the website's flash-address field, and click **Program**.

On a DS or DS Lite, open **DS Download Play**, select **HaxxStation**, then select **GBARunner3** from the Download Station menu and confirm the download. The builder puts your BIOS into the downloaded runner; a physical Slot 2 GBA cartridge supplies the game when no SD card is available. Power off the console before inserting the cartridge.

Restart the ESP32 sender before starting another Download Play session.

If an ESP32-S3 board has two USB-C ports, use the port labeled **COM** when flashing the sender `.bin`. After flashing, either USB-C port can power the board.

Both board models' Download Play senders have been tested on real hardware. The standard flashcart or TWiLight Menu++ runner remains available independently of Download Play.

After downloading the runner, Celio connectivity requires a board running the separate [Celio relay firmware](../Celio%20Relay/README.md). A single ESP32 board must be reflashed between sender and relay modes, or use a second board.

The model ZIPs contain the current sender source and the local builder. The repository also retains the older creator source for development; use the model ZIPs above for 1.2.5. See [BUILD.md](BUILD.md) for the source layout.

## Credits

- **Gericom** created GBARunner3, the foundation of the downloaded runner.
- **Wokann** developed the Slot-2 save, cartridge game-code matching, and physical RTC passthrough with ROM-cache mirroring carried in the downloaded runner. [Slot-2 Save source](https://github.com/Wokann/GBARunner3/tree/cache-hicode/slot2save)
- **chr5122** contributed the G1S PCM DMA wrap, HBlank timing correction, and local RFU/LinkWifi transport work carried in the downloaded runner. [Slot-2 Online](https://github.com/chr5122/GBARunner3-Slot2-Online) · [review branch](https://github.com/chr5122/GBARunner3/tree/review/slot2save-local-rfu)
- **Gericom**, **shutterbug2000**, and **Apache Thunder** developed HaxxStation, used for DS Download Play.
- **FIX94** wrote [Wii DS ROM Sender](https://github.com/FIX94/wii-ds-rom-sender), a reference for the ESP32 sender’s packet format and timing.
- **Shinygati** developed the ESP32 sender firmware used as a base.

See the [runner component credits and license notices](../THIRD-PARTY-NOTICES.txt).
