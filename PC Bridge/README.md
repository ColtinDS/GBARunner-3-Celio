# PC Bridge quick start

The bridge connects your ESP32-S3 to a Celio room from your Windows browser.

1. Extract the full handoff ZIP and keep the files in **PC Bridge** together. Install Python 3.10 or newer for Windows. See the [Windows setup guide](../README.md#3-start-the-windows-bridge).
2. Plug the ESP32-S3 into your PC with a USB data cable. If the board needs the relay firmware, follow the [ESP32-S3 flashing guide](../ESP32-S3/README.md).
3. Double-click **Open Celio Bridge.cmd**. The first launch uses the internet to install its Python libraries. Open the same file each time you play. Keep the command window open while using the browser.
4. In the browser, choose your board's **Serial port** and click **Open port**. If it is missing, click **Refresh**. If the port is busy, close any Arduino Serial Monitor or other app using it.
5. With the game running on the DS, hold **L + R + SELECT** and look for **DS Wi-Fi round trip passed** in the browser.
6. Create or join a room. Wait for **DS Wi-Fi round trip passed** and **partner present** before talking to the Cable Club attendant. Choose the same activity on both games to start the link automatically. When finished, exit the link in-game, click **Leave room**, and use **Quit bridge**.

If the browser does not open automatically, paste the local address from the command window into your browser. For the R4 folder layouts and the rest of setup, see the [main README](../README.md).

