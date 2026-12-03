# GBARunner 3 Celio

Play two-player Pokémon battles and trades over Celio from a Nintendo DS Lite. Slot 1 and Slot 2 support all original English retail revisions of Pokémon Ruby, Sapphire, Emerald, FireRed, and LeafGreen.

**[Download 1.0.0](https://github.com/ColtinDS/GBARunner-3-Celio-1.0.0/releases/tag/v1.0.0)**

## Before you start

The first session takes the most setup. Prepare the flashcart's microSD card, flash the ESP32-S3 once, and set up the Windows bridge. After that, open the bridge, run the Wi-Fi check, and join your partner's room before talking to the Cable Club attendant.

- You need a DS Lite, an R4 with a working microSD card, and your game. Use a game file for Slot 1 or a GBA cartridge for Slot 2.
- You need an internet-connected Windows PC, an ESP32-S3 running the included relay firmware, and a USB cable that carries data.
- You need a second player in the same Celio room. The tested partner setup used a GBA with a GB-Link adapter and its Celio app.

In Windows, right-click the handoff ZIP, select **Extract All**, and open the extracted folder. Keep **PC Bridge** together.

## 1. Set up your R4 microSD card

**Supply your own 16 KiB GBA BIOS dump from your hardware. Name it `bios.bin` and copy it to `_gba/bios.bin` on your R4 microSD card.** Create the `_gba` folder if needed.

Choose the guide for how you want to load your game. The filename includes **Slot 1** or **Slot 2** so you can identify the runner when you copy it to the card.

The DS Lite is hardware-tested. DSi, 2DS, and 3DS are untested with this release. To try one, use a compatible Slot 1 flashcart and launch `GBARunner 3 Celio 1.0.0 Slot 1.nds` with `rom.gba` beside it on the flashcart's microSD card. The Slot 2 runner requires a DS Lite with a GBA cartridge.

| Choose | If you want to play from |
| --- | --- |
| [Slot 1 setup](Slot%201/README.md) | Your game file `rom.gba` on the R4 microSD card |
| [Slot 2 setup](Slot%202/README.md) | A GBA cartridge inserted into the DS Lite |

For English Emerald rev 0, also copy the included `_gba/configs/BPEE00.json` to that same path on the card. If you already have a custom file there, keep your settings and set `runSettings.enableJit` to `false`.

Open the runner from your R4 menu. It may appear as **FRLG Rev 1 Slot 1** or **FRLG Rev 1 Slot 2**. If you have an existing game, use **Continue** and check that it loads the save you expect.

## 2. Flash the ESP32-S3

If your board already runs the Celio relay, go to [Start the Windows bridge](#3-start-the-windows-bridge).

1. Close any Celio bridge or serial monitor that is open. Plug the ESP32-S3 into your PC with a USB data cable. Use the port labeled **UART** if your board has one.
2. Open Spacehuhn ESP Web Tool in desktop Chrome or Edge. Click **Connect** and select the board's USB serial port. [Spacehuhn ESP Web Tool](https://esptool.spacehuhn.com/)
3. Choose `CELIO RELAY NDS.bin` from the extracted **ESP32-S3** folder. Set the address to `0x0`. If the page already shows `0x` beside the address box, type `0`. Click **Program** and wait for it to finish.
4. Close the flasher tab so the PC bridge can use the port. If the board has not restarted, press **RESET** once.

If the board does not appear or connect, see the [ESP32-S3 README](ESP32-S3/README.md) beside the firmware.

## 3. Start the Windows bridge

1. Install [Python 3.10 or newer for Windows](https://www.python.org/downloads/windows/). If the installer offers **Add Python to PATH**, enable it.
2. Open **PC Bridge** and double-click **Open Celio Bridge.cmd**. The first launch downloads the Python libraries. Use the same file each time you play.
3. Keep the command window open. The bridge should open in your browser. If it doesn't, paste the local address from the command window into your browser.
4. Select the ESP32-S3's **Serial port** and click **Open port**. If the port is missing, click **Refresh**. To find the board's port, check which entry appears in **Device Manager → Ports (COM & LPT)** when you plug it in.

## 4. Connect and play

1. With the game running on the DS Lite, hold **L + R + SELECT** together. Look for **DS Wi-Fi round trip passed** in the browser. The runner connects to the board when you run this check. Keep the Windows PC on its normal internet connection.
2. Click **Create room** and share the four-digit code with your partner, or enter the code they give you and click **Join**.
3. Wait for **DS Wi-Fi round trip passed** and **partner present** in the browser. Then talk to the upstairs Cable Club attendant in a Pokémon Center on both games. Choose the same activity, such as Single Battle or Trade, and confirm the prompts to start the link automatically.
4. When finished, exit the in-game link, then click **Leave room** in the browser. Use **Quit bridge** to close the bridge. If the relay stops mid-session, start again in a fresh room.

## If you get stuck

| What you see | What to check |
| --- | --- |
| The runner does not boot | Check the exact runner and `_gba/bios.bin` paths. For Slot 1, check the spelling of `rom.gba`. For Slot 2, power off the DS Lite and check that the cartridge is fully seated. |
| No COM port appears or the port won't open | Try a USB data cable, click **Refresh**, and close any Arduino Serial Monitor or other window using that port. |
| The Wi-Fi check does not pass | Confirm the board is flashed, the correct COM port is open, and the game is running before pressing **L + R + SELECT**. |
| The room is waiting for a partner | Check that both players joined the same four-digit room. Then select a matching activity at the Cable Club once the partner appears. |

## How the Celio link works

In DS mode, the ARM9 runs the GBA game. At launch, it identifies the title and checks that the link code matches a known signature. It uses the ROM revision where the hook requires it. On a match, GBARunner3 patches its in-memory view of the game to intercept selected wired-link routines. The hook definitions are part of the runner. The changes live in DS memory for that session and are applied again the next time a matching game starts.

The ARM7 handles audio and the Wi-Fi connection to the ESP32-S3. Both the Slot 1 and Slot 2 runners work this way.

When you use the Cable Club, the hooks exchange multiplayer commands over DS Wi-Fi with the ESP32-S3. The ESP32-S3 passes them over USB to the PC bridge, which connects to Celio. This approach implements the link at the game-routine level. Ashton is working on a separate approach aimed at emulating the GBA link hardware directly.

The runner checks the game's link code before enabling Celio. See the compatibility table below for the supported retail revisions.

## Tested compatibility

Four-player Multi Battles are untested. The 1.0.0 relay provides two player seats per room.

| Game | Supported English GBA retail revisions |
| --- | --- |
| Ruby | Rev 0, Rev 1, Rev 2 |
| Sapphire | Rev 0, Rev 1, Rev 2 |
| Emerald | Rev 0 |
| FireRed | Rev 0, Rev 1 |
| LeafGreen | Rev 0, Rev 1 |

Ruby and Sapphire rev 0, rev 1, and rev 2 passed hardware revision checks. Local boot, save-path, and relay checks also passed for Ruby rev 2, Sapphire rev 2, and Emerald rev 0. FireRed and LeafGreen passed Single Battles, Double Battles, and trades on a DS Lite with both runner files. 

LeafGreen rev 1 was explicitly confirmed on hardware. FireRed rev 0 was explicitly confirmed on hardware.
Local tests confirmed that Celio hooks install on both 1.0.0 runners for retail English FireRed rev 0 and rev 1, and LeafGreen rev 0 and rev 1.

The browser bridge passed local tests with a simulated COM port and Celio reference server. These covered a Wi-Fi check, room controls, automatic seat requests, and the linked command exchange for both runners.

## AI assistance

The Celio integration used AI assistance during development and documentation. The DS Lite results reported in this guide come from hands-on testing.
