# ESP32 relay setup

Use the 1.2.1 relay with the 1.2.1 runner and PC bridge. The firmware files are in the release ZIP's **ESP32 Firmware** folder (to rebuild them, see [BUILD.md](../BUILD.md#rebuild-the-esp32-sketch)).

| Your board's chip | USB port you plug in | File to flash |
| --- | --- | --- |
| ESP32 (original) | Its only USB port | `CELIO RELAY NDS 1.2.1 ESP32 UART.bin` |
| ESP32-S2, S3, C3, C5 or C6 | A port labelled **UART** or **COM**, or the only port on a board with a USB-to-serial chip (CP2102, CH340, CH343 and similar) | `CELIO RELAY NDS 1.2.1 <chip> UART.bin` |
| ESP32-S2, S3, C3, C5 or C6 | A port labelled **USB**, or the only port on a board without a USB-to-serial chip (for example ESP32-C3 SuperMini or S2 Mini) | `CELIO RELAY NDS 1.2.1 <chip> USB.bin` |

Use the same port for flashing and for the bridge. The chip name is printed on the metal shield or in the board's listing; if you are unsure, the Spacehuhn tool shows it after **Connect**. ESP32-H2 and ESP32-P4 have no built-in Wi-Fi and cannot run the relay. Boards from the original ESP32-S3 release keep using `ESP32-S3 UART` on the UART port. Reflash boards that run older relay firmware: it could drop valid replies after a Wi-Fi check.

1. Close the Celio bridge and any serial monitor. Plug the board into your PC with a USB data cable, using the port from the table above.
2. Open Spacehuhn ESP Web Tool in desktop Chrome or Edge. Click **Connect**, select your board's USB serial port, and confirm the connection. [Spacehuhn ESP Web Tool](https://esptool.spacehuhn.com/)
3. In the firmware row, choose your file from the **ESP32 Firmware** folder. Set the flash address to **`0x0`**. If the site already shows the `0x` prefix beside the field, enter `0` in the field. The file is a merged image and uses one row.
4. Click **Program** and wait for the tool to report completion. Close the flasher tab to release the port. If the board has not restarted, press **RESET** once. Then continue with the [Windows bridge setup](../README.md#3-start-the-windows-bridge).

If the board does not appear in the connection list, check the USB data cable and look in **Device Manager → Ports (COM & LPT)** to identify it. If the board appears but will not connect, hold **BOOT**, tap **RESET**, release **BOOT**, and try **Connect** again. [Espressif ESP32-S3 serial setup guide](https://docs.espressif.com/projects/esp-idf/en/stable/esp32s3/get-started/establish-serial-connection.html)
