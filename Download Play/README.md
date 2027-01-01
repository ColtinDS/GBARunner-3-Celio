# DS Download Play builders

GBARunner 3 Celio 1.4.0 includes the same six hardware-tested 1.3.0 builders. Choose the one for your board. Keep your current sender if it already works. The regional server update only requires the new [PC Bridge](<../PC Bridge/README.md>).

| Board | Builder | Output |
| --- | --- | --- |
| ESP32-S3 | [ESP-32S3 1.3.0 Builder.zip](ESP-32S3/ESP-32S3%201.3.0%20Builder.zip) | `ESP-32S3-1.3.0.bin` |
| Original ESP32 / ESP-32S | [ESP-32 1.3.0 Builder.zip](ESP-32/ESP-32%201.3.0%20Builder.zip) | `ESP-32-1.3.0.bin` |
| ESP32-S2 | [ESP32-S2 1.3.0 Builder.zip](ESP32-S2/ESP32-S2%201.3.0%20Builder.zip) | `DSGBALink-Sender-ESP32S2-1.3.0.bin` |
| ESP32-C3 | [ESP32-C3 1.3.0 Builder.zip](ESP32-C3/ESP32-C3%201.3.0%20Builder.zip) | `DSGBALink-Sender-ESP32C3-1.3.0.bin` |
| ESP32-C5 | [ESP32-C5 1.3.0 Builder.zip](ESP32-C5/ESP32-C5%201.3.0%20Builder.zip) | `DSGBALink-Sender-ESP32C5-1.3.0.bin` |
| ESP32-C6 | [ESP32-C6 1.3.0 Builder.zip](ESP32-C6/ESP32-C6%201.3.0%20Builder.zip) | `DSGBALink-Sender-ESP32C6-1.3.0.bin` |

All six builders need Python installed on your Windows PC. If needed, get [Python 3.11.9 or newer](https://www.python.org/downloads/release/python-3119/) and choose the **Windows installer (64-bit)**. Include Tcl/Tk and make the `python` command available on PATH. Extract the builder for your board and open `Build with my files.cmd`. The launcher opens Python for you. Each builder uses a BIOS-free runner template and a sanitized firmware base.

Select your own 16 KiB GBA BIOS dump and legally dumped USA DS Download Station Volume 1. The first build needs an internet connection to fetch the HaxxStation source. Your two files stay on your PC.

**Protect your original files.** Save the sender under a new filename in a separate folder. If Windows asks to replace a file, cancel and pick a new name. Selecting your BIOS or Station dump as the output can overwrite it. In the **Save** dialog, keep the suggested board-specific name. The command-line builder uses `out` by default.

After building, open the [ESP Web Tool](https://esptool.spacehuhn.com/) in desktop Chrome or Edge. Click **Connect**, select the USB serial **COM port** that appears when you plug in your board, choose the generated `.bin`, enter `0x0` in the flash-address field and click **Program**.

The original ESP32 sender can print `ESP32-S3` at startup. Choose the builder by the chip on your board. An original ESP32 or NodeMCU ESP-32S uses the `ESP-32` folder.

On a DS or DS Lite, open **DS Download Play**, select **HaxxStation**, then select **GBARunner3** from the Download Station menu and confirm the download. The builder puts your BIOS into the downloaded runner; a physical Slot 2 GBA cartridge supplies the game when no SD card is available. Power off the console before inserting the cartridge.

Restart the ESP32 sender before starting another Download Play session. The downloaded runner can show **1.2.0** at startup or on an error screen in this package.

If an ESP32-S3 board has two USB-C ports, use the port labeled **COM** when flashing the sender `.bin`. After flashing, either USB-C port can power the board.

Hardware testing covered all six sender models. The standard flashcart or TWiLight Menu++ runner remains available independently of Download Play.

After downloading the runner, Celio connectivity requires a board running the separate [Celio relay firmware](../Celio%20Relay/README.md). A single ESP32 board must be reflashed between sender and relay modes, or use a second board.

The model ZIPs contain the current sender source and the local builder. The repository also retains older creator source for development. Use the model ZIPs above to reproduce the included sender versions. See [BUILD.md](BUILD.md) for the source layout.

## Credits

- **Gericom** created GBARunner3, the foundation of the downloaded runner.
- **Wokann** developed the Slot-2 save, cartridge game-code matching, and physical RTC passthrough with ROM-cache mirroring carried in the downloaded runner. [Slot-2 Save source](https://github.com/Wokann/GBARunner3/tree/cache-hicode/slot2save)
- **chr5122** contributed the G1S PCM DMA wrap, HBlank timing correction, and local RFU/LinkWifi transport work carried in the downloaded runner. [Slot-2 Online](https://github.com/chr5122/GBARunner3-Slot2-Online) · [review branch](https://github.com/chr5122/GBARunner3/tree/review/slot2save-local-rfu)
- **Gericom**, **shutterbug2000**, and **Apache Thunder** developed HaxxStation, used for DS Download Play.
- **FIX94** wrote [Wii DS ROM Sender](https://github.com/FIX94/wii-ds-rom-sender), a reference for the ESP32 sender’s packet format and timing.
- **Shinygati** developed the ESP32 sender firmware used as a base.

See the [runner component credits and license notices](../THIRD-PARTY-NOTICES.txt).
