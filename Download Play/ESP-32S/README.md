# Original ESP-32S Download Play

Extract `ESP-32S Download Play Builder.zip` and follow its included README. Supply your own 16 KiB GBA BIOS and legally dumped USA DS Download Station Volume 1. The builder makes `ESP-32S.bin`, sender firmware to flash at address `0x0`; no generated sender is included here.

The ESP-32S Download Play sender has been tested on real hardware. For Celio after Download Play, use the separate [ESP-32S relay](../../Celio%20Relay/ESP-32S/README.md). Reflash one board between modes or use a second board.

The updated builder includes the local DS libraries needed to reproduce the tested image. It verifies the completed firmware hash and reports an error if the output differs.
