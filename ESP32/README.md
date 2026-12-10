# ESP32 firmware source and flashing

The 1.2.3 release ZIP has a **Celio Relay** folder with firmware for the ESP32-S3 and original ESP32 / NodeMCU ESP-32S. Select the image for your board from [Celio Relay](../Celio%20Relay/README.md). On the [ESP Web Tool flashing website](https://esptool.spacehuhn.com/), enter `0x0` in the flash-address field. Use a USB data cable and close the PC Bridge or serial monitor before flashing.

The ESP-32S relay uses the board's USB-to-serial port at 115200 baud. The repository's `ESP32/source/RubyCelioRelay` sketch also has build configurations for other ESP32 chips; those other models are not packaged as 1.2.3 images.

For DS Download Play, see the separate [Download Play builders](../Download%20Play/README.md). The Download Play sender and Celio relay are different firmware images.

To flash the firmware, open [Spacehuhn ESP Web Tool](https://esptool.spacehuhn.com/) in desktop Chrome or Edge, connect to the board's COM port, select the `.bin` for your model, enter `0x0` as the flash address, and click **Program**. Close the flasher tab and reset the board if needed. If the board does not connect, check the data cable and its port in Windows Device Manager.

For an ESP32-S3 with two USB-C connectors, data transmission errors after flashing are a reason to check which connector and COM port you selected. Try reflashing through the connector and COM port that work for your board.
