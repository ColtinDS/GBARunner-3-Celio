# ESP32 firmware source and flashing

The 1.2.4 release ZIP has a **Celio Relay** folder with firmware for the ESP32-S3 and original ESP32 / NodeMCU ESP-32S. Select the image for your board from [Celio Relay](../Celio%20Relay/README.md). On the [ESP Web Tool flashing website](https://esptool.spacehuhn.com/), enter `0x0` in the flash-address field. Use a USB data cable and close the PC Bridge or serial monitor before flashing.

The ESP-32S relay uses the board's USB-to-serial port at 115200 baud. The repository's `ESP32/source/RubyCelioRelay` sketch also has build configurations for other ESP32 chips; those other models are not packaged as 1.2.4 images.

For DS Download Play, see the separate [Download Play builders](../Download%20Play/README.md). The Download Play sender and Celio relay are different firmware images.

To flash the firmware, open [Spacehuhn ESP Web Tool](https://esptool.spacehuhn.com/) in desktop Chrome or Edge, connect to the board's COM port, select the `.bin` for your model, enter `0x0` as the flash address, and click **Program**. Close the flasher tab and reset the board if needed. If the board does not connect, check the data cable and its port in Windows Device Manager.

If the DS Download Play connection keeps dropping after flashing an ESP32-S3 board with two USB-C ports, reflash the same `.bin` through the other USB-C port—the one you did not use for the first flash. Once flashed, either USB-C port can power the board.

For either Download Play sender, restart the ESP32 between attempts, whether the previous attempt succeeded or failed. In 1.2.4, GBARunner3 may take several attempts to launch. Restart the sender before each retry; reliability is still being fine-tuned for future hotfixes.
