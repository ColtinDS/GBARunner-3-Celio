# ESP32-S3 relay setup

If the ESP32-S3 already runs the Celio relay, continue with the [Windows bridge setup](../README.md#3-start-the-windows-bridge). Flashing replaces the firmware currently on the board.

1. Close the Celio bridge and any serial monitor. Plug the ESP32-S3 into your PC with a USB data cable. If the board has a port labeled **UART**, use it for this relay.
2. Open Spacehuhn ESP Web Tool in desktop Chrome or Edge. Click **Connect**, select your ESP32-S3's USB serial port, and confirm the connection. [Spacehuhn ESP Web Tool](https://esptool.spacehuhn.com/)
3. In the firmware row, choose `CELIO RELAY NDS.bin` from the handoff's **ESP32-S3** folder. Set the flash address to **`0x0`**. If the site already shows the `0x` prefix beside the field, enter `0` in the field. The file is a merged image and uses one row.
4. Click **Program** and wait for the tool to report completion. Close the flasher tab to release the port. If the board has not restarted, press **RESET** once. Then continue with the [Windows bridge setup](../README.md#3-start-the-windows-bridge).

If the board does not appear in the connection list, check the USB data cable and look in **Device Manager → Ports (COM & LPT)** to identify it. If the board appears but will not connect, hold **BOOT**, tap **RESET**, release **BOOT**, and try **Connect** again. [Espressif ESP32-S3 serial setup guide](https://docs.espressif.com/projects/esp-idf/en/stable/esp32s3/get-started/establish-serial-connection.html)
