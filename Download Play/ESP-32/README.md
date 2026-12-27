# ESP-32 Download Play

Extract [ESP-32 1.3.0 Builder.zip](ESP-32%201.3.0%20Builder.zip) and follow its README. Select your own 16 KiB GBA BIOS and legally dumped USA DS Download Station Volume 1. The builder creates `ESP-32-1.3.0.bin` for the original ESP32 / NodeMCU ESP-32S chip; flash it at address `0x0`. No BIOS, Station dump, or generated sender is included. Its generated image is byte-identical to the tested 1.2.5 version.

Use the [ESP Web Tool](https://esptool.spacehuhn.com/) in desktop Chrome or Edge. Choose the board's serial COM port, select the generated `.bin`, enter `0x0` as the address, and click **Program**.

The sender has been tested on physical ESP-32 hardware. For Celio after Download Play, use the separate [ESP-32S relay](../../Celio%20Relay/ESP-32S/README.md). Reflash one board between modes or use a second board.
