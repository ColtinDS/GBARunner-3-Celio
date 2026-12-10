# Original ESP-32S Download Play

Extract `ESP-32S Download Play Builder.zip` and follow its included README. Supply your own 16 KiB GBA BIOS and legally dumped USA DS Download Station Volume 1. The builder makes `ESP-32S.bin`, sender firmware to flash at address `0x0`; no generated sender is included here.

Flash the generated `ESP-32S.bin` with the [ESP Web Tool](https://esptool.spacehuhn.com/). Select the board's serial port, enter `0x0` as the address, and click **Program**.

The ESP-32S Download Play sender has been tested on real hardware. For Celio after Download Play, use the separate [ESP-32S relay](../../Celio%20Relay/ESP-32S/README.md). Reflash one board between modes or use a second board.
