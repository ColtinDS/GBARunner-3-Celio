# ESP32-C5 Download Play

Extract [ESP32-C5 1.3.0 Builder.zip](ESP32-C5%201.3.0%20Builder.zip) and follow its README. Select your own 16 KiB GBA BIOS and legally dumped USA DS Download Station Volume 1. The builder creates `DSGBALink-Sender-ESP32C5-1.3.0.bin`; flash it at address `0x0`. No BIOS, Station dump, or generated sender is included.

This builder contains the hardware-tested C5 radio startup and transmit-profile fixes. For Celio after Download Play, use the separate [ESP32-C5 relay](../../Celio%20Relay/ESP32-C5/README.md). Reflash one board between modes or use a second board.
