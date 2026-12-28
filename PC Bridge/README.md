# PC Bridge quick start

The bridge connects your ESP32 relay to a Celio room from your Windows browser.

1. Keep the files in **PC Bridge** together. Install Python 3.10 or newer for Windows. See the [Windows setup guide](../README.md#3-start-the-windows-bridge).
2. Plug the ESP32 into your PC with a USB data cable. Flash the file for your board from the ZIP's **Celio Relay** folder using the [flashing guide](../Celio%20Relay/README.md).
3. Double-click **Open Celio Bridge.cmd**. The first launch uses the internet to install its Python libraries. Open the same file each time you play. Keep the command window open while using the browser.
4. In the browser, choose your board's **Serial port** and click **Open port**. If it is missing, click **Refresh**. If the port is busy, close any Arduino Serial Monitor or other app using it.
5. With the game running on the DS, press **L + R + SELECT** once to switch Wi-Fi on. On DS Lite, the power LED starts blinking.

   > **Known Wi-Fi quirk**
   >
   > Occasionally, it takes a few tries to connect the DS to the PC Bridge. Watch the **Activity** box for the ping and pong messages (`DS-HELLO`, `PONG`, then `DS-PONG-OK`). If the connection doesn’t complete, press **L + R + SELECT** once to turn Wi-Fi off, then press **L + R + SELECT** again to turn it back on. Repeat until the serial port status reads **DS Wi-Fi round trip passed**.

6. To host, choose the player count and create a room. Everyone else joins with the four-digit code. Wait for **DS Wi-Fi round trip passed** and **all players present** before choosing the same Cable Club activity in each game. Use four players for a **Multi Battle**. When finished, exit the link in-game, click **Leave room**, and use **Quit bridge**.

The PC Bridge may call the relay **ESP32-S3** in a prompt or status message. Select the COM port for the relay you actually connected, regardless of that label. Use the USB-to-serial **COM/UART** port for the original ESP32 / ESP-32S, S3 and C3. Use **native USB** for S2, C5 and C6.

If the browser does not open automatically, paste the local address from the command window into your browser. For the SD card layout and the rest of setup, see the [main README](../README.md).
