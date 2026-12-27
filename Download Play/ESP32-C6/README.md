# ESP32-C6 Download Play

Extract [ESP32-C6 1.3.0 Builder.zip](ESP32-C6%201.3.0%20Builder.zip) and follow its README. Select your own 16 KiB GBA BIOS and legally dumped USA DS Download Station Volume 1. The builder creates `DSGBALink-Sender-ESP32C6-1.3.0.bin`; flash it at address `0x0`. No BIOS, Station dump, or generated sender is included.

This builder contains the hardware-tested C6 transmit-profile fix. For Celio after Download Play, use the separate [ESP32-C6 relay](../../Celio%20Relay/ESP32-C6/README.md). Reflash one board between modes or use a second board.
