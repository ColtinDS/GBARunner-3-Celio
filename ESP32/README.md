# ESP32 relay setup

Use the 1.2.1 relay with the unchanged 1.2.1 runner and PC bridge in the 1.2.2 release. The published ZIP includes one merged image: **`ESP32-S3 Firmware/CELIO RELAY NDS 1.2.1.bin`**. It is the same image distributed in 1.2.1. The optional Download Play source contains no sender firmware image.

The repository contains relay sketch source for other Wi-Fi-capable ESP32 chips. Their compiled images are not in this release ZIP; see [BUILD.md](../BUILD.md#rebuild-the-esp32-sketch) if you build one locally.

Use the same ESP32-S3 port for flashing and for the bridge. Reflash boards that run older relay firmware: it could drop valid replies after a Wi-Fi check.

1. Close the Celio bridge and any serial monitor. Plug the board into your PC with a USB data cable, using the same ESP32-S3 port for flashing and for the bridge.
2. Open Spacehuhn ESP Web Tool in desktop Chrome or Edge. Click **Connect**, select your board's USB serial port, and confirm the connection. [Spacehuhn ESP Web Tool](https://esptool.spacehuhn.com/)
3. In the firmware row, choose **`CELIO RELAY NDS 1.2.1.bin`** from **ESP32-S3 Firmware**. Set the flash address to **`0x0`**. If the site already shows the `0x` prefix beside the field, enter `0` in the field. The file is a merged image and uses one row.
4. Click **Program** and wait for the tool to report completion. Close the flasher tab to release the port. If the board has not restarted, press **RESET** once. Then continue with the [Windows bridge setup](../README.md#3-start-the-windows-bridge).

If the board does not appear in the connection list, check the USB data cable and look in **Device Manager → Ports (COM & LPT)** to identify it. If the board appears but will not connect, hold **BOOT**, tap **RESET**, release **BOOT**, and try **Connect** again. [Espressif ESP32-S3 serial setup guide](https://docs.espressif.com/projects/esp-idf/en/stable/esp32s3/get-started/establish-serial-connection.html)
