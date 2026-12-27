# ESP-32S3 Download Play

Extract [ESP-32S3 1.3.0 Builder.zip](ESP-32S3%201.3.0%20Builder.zip) and follow its README. Select your own 16 KiB GBA BIOS and legally dumped USA DS Download Station Volume 1. The builder creates `ESP-32S3-1.3.0.bin` for an ESP32-S3; flash it at address `0x0`. No BIOS, Station dump, or generated sender is included. Its generated image is byte-identical to the tested 1.2.5 version.

**Protect your original files.** Save the sender under a new filename in a separate folder. If Windows asks to replace a file, cancel and pick a new name. Selecting your BIOS or Station dump as the output can overwrite it.

Use the [ESP Web Tool](https://esptool.spacehuhn.com/) in desktop Chrome or Edge. If the PCB has two USB-C ports, use the port labeled **COM** for flashing. Choose that port in the browser, select the generated `.bin`, enter `0x0` as the address, and click **Program**.

On a DS or DS Lite, open **DS Download Play**, select **HaxxStation**, then select **GBARunner3** from the Download Station menu. Power off the console before inserting a Slot 2 GBA cartridge.

Hardware testing confirmed a GBARunner3 launch on the ESP32-S3. For Celio after Download Play, use the separate [ESP32-S3 relay](../../Celio%20Relay/ESP32-S3/README.md).
