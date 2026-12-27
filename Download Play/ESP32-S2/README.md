# ESP32-S2 Download Play

Extract [ESP32-S2 1.3.0 Builder.zip](ESP32-S2%201.3.0%20Builder.zip) and follow its README. Select your own 16 KiB GBA BIOS and legally dumped USA DS Download Station Volume 1. The builder creates `DSGBALink-Sender-ESP32S2-1.3.0.bin`; flash it at address `0x0`. No BIOS, Station dump, or generated sender is included.

**Protect your original files.** Save the sender under a new filename in a separate folder. If Windows asks to replace a file, cancel and pick a new name. Selecting your BIOS or Station dump as the output can overwrite it.

Hardware testing confirmed a GBARunner3 launch on the ESP32-S2. For Celio after Download Play, use the separate [ESP32-S2 relay](../../Celio%20Relay/ESP32-S2/README.md). Reflash one board between modes or use a second board.
