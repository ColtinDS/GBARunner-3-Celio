# GBARunner 3 Celio · PC Bridge 1.4.0 (final)

Use this Windows bridge for trades, battles and Record Mixing over Celio. It works with all six relay models included in GBARunner 3 Celio 1.4.0.

**Upgrading from 1.3.0** — Quit the old bridge. Extract the new ZIP into a fresh folder and open the new copy of `PC Bridge/Open Celio Bridge.cmd`. Leave the old folder in place as a backup. Keep your existing SD card and relay firmware.

The DS connection passed hardware testing on all six relay models listed below.

## Connect the DS

1. Connect the ESP32 running **Celio Relay** with a USB data cable. If you use Download Play, the sender and the relay are separate devices.

   | Relay model | Board socket | Typical Windows label |
   | --- | --- | --- |
   | ESP32-S3, original ESP32 / ESP-32S or C3 | **COM / UART** | USB to UART, CP210x or CH34x |
   | ESP32-S2, C5 or C6 | **Native USB** | ESP32 native USB |

   Both kinds of socket can appear as a COM number. The S3 release firmware sends serial messages over UART. Its native USB socket can still appear in Windows even when it carries no relay messages. Moving an already flashed S3 to the UART socket does not require reflashing.

2. Close the flasher and any serial monitor. Double-click **Open Celio Bridge.cmd**. The first launch uses Python 3.10+ and the internet to install the libraries. Keep the command window open. The page should show **PC Bridge 1.4.0 · Regional servers**.
3. Click **Refresh**, choose the relay port and click **Open port**. If you move the cable, close the old port first and refresh the list.
4. With the game running, press **L + R + SELECT** once to switch Wi-Fi on. On DS Lite the power light blinks while Wi-Fi is on. Look for a fresh `DS-HELLO`, `PONG` and `DS-PONG-OK` in **Activity**. **DS Wi-Fi round trip passed** confirms that exchange. The relay stays quiet during standby, so the last pass is not a continuous connection check.

### If the check stalls

- **No serial data** — Check the table above. On an S3 using UART, press RESET once on the relay with the port open. Look for `Ruby Celio USB relay ready`. If it stays silent, check the USB socket, COM selection and whether the board is running relay firmware.
- **Relay ready but no DS-HELLO** — Check that the game is running. If Wi-Fi is on, press **L + R + SELECT** to turn it off, release the buttons and press them again to retry. Keep only the intended Celio relay powered during this test.
- **PONG sent but no DS-PONG-OK** — Look for `SENT_TO_DS PONG`. If the exchange stalls, toggle DS Wi-Fi off and on. Wait for the confirmation before playing.
- **Room request failed** — This is separate from the USB and DS test. Confirm everyone uses the updated bridge or the current Celio client. Recreate the room and share the new four-digit code, including any leading zeroes.

### Retry the Wi-Fi check

Occasionally, the DS needs more than one attempt. If Wi-Fi is already on, press **L + R + SELECT** once to switch it off. Release the buttons, then press them again to turn it back on. Repeat until you see a fresh **DS Wi-Fi round trip passed**. A room is not required for this check.

## Play online

The host chooses 2–4 players and clicks **Create room**. Everyone else enters the four-digit code and clicks **Join**. The bridge checks US and Asia latency when hosting and routes joins by code. US rooms use 0000–4999. Asia rooms use 5000–9999. Both endpoints are from the [official client configuration](https://github.com/Celio-Link/Celio-Client/blob/616e330007a5801647d0daf939703f0faf7897f1/src/environments/environment.prod.ts).

Wait for **DS Wi-Fi round trip passed** and **all players present**. Choose the same Cable Club activity on each game. For a Multi Battle, choose four players. Finish the activity in-game before leaving the room. If you stop the bridge link, leave the room and create a new one. Use **Quit bridge** to exit.

For a local reference server the launcher still accepts `--server URL`, which overrides regional routing. TLS certificate verification remains enabled for secure connections.

See the [main guide](../README.md), [relay guide](<../Celio Relay/README.md>), [credits](../README.md#credits) and [third-party notices](../THIRD-PARTY-NOTICES.txt).
