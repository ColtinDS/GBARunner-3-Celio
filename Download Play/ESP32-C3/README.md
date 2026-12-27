# ESP32-C3 Download Play

Extract [ESP32-C3 1.3.0 Builder.zip](ESP32-C3%201.3.0%20Builder.zip) and follow its README. Select your own 16 KiB GBA BIOS and legally dumped USA DS Download Station Volume 1. The builder creates `DSGBALink-Sender-ESP32C3-1.3.0.bin`; flash it at address `0x0`. No BIOS, Station dump, or generated sender is included.

The owner tested this sender on hardware. For Celio after Download Play, use the separate [ESP32-C3 relay](../../Celio%20Relay/ESP32-C3/README.md). The tested C3 relay image uses the board's USB-to-serial UART port. Reflash one board between modes or use a second board.
