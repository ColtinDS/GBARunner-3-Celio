# GBARunner 3 Celio

Play **Pokémon Ruby, Sapphire, Emerald, FireRed and LeafGreen** on a Nintendo DS, DS Lite, DSi, 2DS or 3DS. Play solo, or join a **2–4 player** Celio room for trades, battles and Record Mixing. The runner supports all 47 original retail language and revision combinations across the five games.

**[Download GBARunner 3 Celio 1.4.0 (final) · ZIP](https://github.com/ColtinDS/GBARunner-3-Celio/releases/download/v1.4.0/GBARunner3.Celio1.4.0.zip)** · [Release notes](https://github.com/ColtinDS/GBARunner-3-Celio/releases/tag/v1.4.0) · [Changelog](CHANGES.md)

![The DS connects to the ESP32 relay over Wi-Fi. The relay connects over USB to the Windows PC Bridge, which connects to a Celio room over the internet.](docs/celio-link.svg)

> [!IMPORTANT]
> **Upgrading from 1.3.0?** Quit the old bridge and extract the new ZIP to a fresh folder. Open `PC Bridge/Open Celio Bridge.cmd` from that folder. The page should show **PC Bridge 1.4.0**. Keep your existing SD card, saves and ESP32 firmware. No reflashing is needed.

## Choose your setup

| I want to… | Start here |
| --- | --- |
| Play from a flashcart or TWiLight Menu++ | [Set up the SD card](#1-set-up-the-sd-card) and launch the included `.nds`. |
| Play from a physical GBA cartridge | Follow the [DS and DS Lite instructions](#ds-and-ds-lite-with-a-slot-2-cartridge). |
| Start the runner over DS Download Play | Choose a [sender builder](<Download Play/README.md>) for your ESP32. |
| Trade, battle or mix records online | [Set up a relay](<Celio Relay/README.md>), then open the [PC Bridge](<PC Bridge/README.md>). |
| Troubleshoot a connection | [Check the serial port and DS Wi-Fi first](#if-you-get-stuck), then check the room. |

**New in 1.4.0** — The bridge checks Celio’s US and Asia servers when you host and tries the faster region first. Entering a four-digit code automatically selects the correct server when you join. The port list now helps you choose between COM/UART and native USB.

## Before you start

- To launch the ready-to-use `.nds`, use a compatible DS flashcart or TWiLight Menu++. On a DS or DS Lite, optional DS Download Play can launch the runner without either; a physical GBA cartridge in Slot 2 supplies the game when no SD card is available.
- For Celio, you need an internet-connected Windows PC, a [supported ESP32 board](<Celio Relay/README.md>), and a USB data cable. Choose the relay image for your board.
- For a link session, each player needs a Celio-capable setup. For Multi Battle, use four players on the same supported Pokémon title, with Celio clients or adapters that support four seats.
- The optional Download Play builders need your own 16 KiB GBA BIOS, a legally dumped USA DS Download Station Volume 1 and Python for Windows. If needed, get [Python 3.11.9 or newer](https://www.python.org/downloads/release/python-3119/) and choose the **Windows installer (64-bit)**. Then open your model's `Build with my files.cmd` and select your files; you do not need to open Python yourself. The release includes the ready-to-use runner and relay firmware.

In Windows, right-click the ZIP, select **Extract All**, and open the extracted folder. Keep the files inside **PC Bridge** together.

### What's in the ZIP

| Item | What it is | Where it goes |
| --- | --- | --- |
| `GBARunner 3 Celio 1.2.1.nds` | The ready-to-use Nintendo DS runner | Anywhere on the SD card you can launch homebrew from |
| `_gba\` | Per-game settings (`configs`) | Root of the SD card, merged with any `_gba` folder already there |
| `_nds\TWiLightMenu\emulators\GBARunner3.nds` | The same runner under the name TWiLight Menu++ looks for | Root of the SD card, **only if you use TWiLight Menu++** |
| `Celio Relay\` | Relay images in six board-specific folders | Stays on your PC; flash the image for your board in step 2 |
| `PC Bridge\` | The Windows bridge | Stays on your PC; run it in step 3 |
| `Download Play\` | Local sender builders in six board-specific folders | Keep it on your PC; see its README before using it |

**Why do some files have older version numbers?** Version 1.4.0 updates the Windows bridge. It keeps the tested 1.2.1 runner, 1.3.0 Download Play builders and existing 1.2.1 and 1.3.0 relay images. The DS menu, startup screen and error screens can still show **1.2.0**.

## 1. Set up the SD card

**Supply your own 16 KiB GBA BIOS dump from your hardware. Name it `bios.bin` and put it in the `_gba` folder on the SD card as `_gba/bios.bin`.** The release does not include a BIOS.

1. Copy the ZIP's `_gba` folder to the root of the SD card. If the card already has a `_gba` folder, merge them and keep your `bios.bin`.
2. Copy `GBARunner 3 Celio 1.2.1.nds` to a visible folder on the card, such as your flashcart's homebrew folder or TWiLight Menu++'s `roms/nds` folder.
3. **TWiLight Menu++ only:** also copy the ZIP's `_nds` folder to the root of the SD card and merge it with the existing `_nds` folder. This puts the runner at `_nds/TWiLightMenu/emulators/GBARunner3.nds`, so `.gba` files open straight into it. Skip this on a flashcart without TWiLight Menu++, because nothing else reads that folder.
4. If you are playing from ROM files, put them in a folder such as `roms/gba`.
5. SD saves go in a `saves` folder beside the ROM. For example, `roms/gba/Pokemon Emerald.gba` uses `roms/gba/saves/Pokemon Emerald.sav`. The runner creates the save folder and a new save when needed. To continue an existing game, copy its `.sav` there with the same base name as the ROM.

   In DS mode, a ROM can use an inserted cartridge's save if their game codes match. To use the `.sav` on the SD card, power off the console and remove the cartridge before launching the ROM.

The `_gba/configs` folder holds the Emerald settings for each language (`BPEE00` English, `BPEF00` French, `BPED00` German, `BPEI00` Italian, `BPES00` Spanish, `BPEJ00` Japanese). Emerald needs its file to boot. If you already have a custom file with one of these names, keep your settings and set `runSettings.enableJit` to `false`.

```text
SD card
  GBARunner 3 Celio 1.2.1.nds  (or in your flashcart's homebrew folder)
  _gba\
    bios.bin                  (your own BIOS dump)
    configs\
      BPEE00.json ... BPEJ00.json
    lastrom.txt               (made by the runner: the last ROM you picked)
  _nds\                       (TWiLight Menu++ only)
    TWiLightMenu\
      emulators\
        GBARunner3.nds
  roms\gba\
    Pokemon Emerald.gba
    saves\
      Pokemon Emerald.sav
```

### DS and DS Lite with a Slot 2 cartridge

Insert the GBA cartridge with the console powered off, then open the `.nds` from your flashcart menu. You can also launch the runner through **DS Download Play** using the [ESP32 sender builder](<Download Play/README.md>). The runner boots the cartridge and uses its save. If the flashcart menu has trouble launching it on DS Lite, open the same `.nds` through **TWiLight Menu++** with the cartridge inserted.

Hold **SELECT** while the runner starts to open the game picker with a cartridge inserted. The cartridge appears as the first entry.

### DSi, 2DS, and 3DS with TWiLight Menu++

These systems load games from the SD card. Leave the runner in DSi mode for access to the console's SD card.

- **Launch the game from TWiLight Menu++.** Copy the ZIP's `_nds` folder to the SD card root (step 3 above). Keep the file name exactly `GBARunner3.nds`, with no spaces, or TWiLight Menu++ falls back to its own GBARunner2. Select the game's `.gba` in TWiLight Menu++ and launch it with GBARunner3. TWiLight passes the selected ROM to the runner, so the game opens directly. [TWiLight Menu++ GBARunner3 setup](https://github.com/DS-Homebrew/TWiLightMenu/releases/tag/v27.5.0)
- **Open the runner itself.** Launch the `.nds` from a visible folder in TWiLight Menu++, then choose a game in the runner's built-in picker.

### Using the game picker

The picker appears on direct launch without a cartridge. Use the **D-Pad** to move, **A** to open a folder or start a ROM, **B** to go up a folder, and **L/R** to page. The picker shows `.gba` and `.agb` files and remembers the folder of the last game you played.

### Optional DS Download Play

Open `Download Play` in the release ZIP and extract the builder ZIP for your board. Follow the [Download Play guide](<Download Play/README.md>) to build a sender using your own GBA BIOS and legally dumped USA DS Download Station Volume 1. Flash the generated `.bin` with the [ESP Web Tool](https://esptool.spacehuhn.com/) at `0x0`. Celio multiplayer needs a separate relay. Use a second board or reflash the sender after the download.

**Protect your original files.** Save the sender under a new filename in a separate folder. If Windows asks to replace a file, cancel and pick a new name. Selecting your BIOS or Station dump as the output can overwrite it.

On a DS or DS Lite, open **DS Download Play**, select **HaxxStation**, then select **GBARunner3** from the Download Station menu and confirm the download. The builder puts your BIOS into this downloaded runner. If using a physical GBA cartridge, power off the console before inserting it. The SD-card setup in step 1 is for launching the ready-to-use `.nds` from a flashcart or TWiLight Menu++.

Restart the Download Play sender before starting another Download Play session.

If an ESP32-S3 board has two USB-C ports, use the port labeled **COM** when flashing the sender `.bin`. After flashing, either USB-C port can power the board.

## 2. Flash the Celio relay

If your board already runs the correct relay from 1.3.0, skip to [the Windows bridge](#3-start-the-windows-bridge). For a first installation, choose the [relay image for your board](<Celio Relay/README.md>).

| ESP32 model | Socket for Celio Relay | Bridge port label |
| --- | --- | --- |
| Original ESP32 / NodeMCU ESP-32S, ESP32-S3, ESP32-C3 | **COM / UART** | USB to UART |
| ESP32-S2, ESP32-C5, ESP32-C6 | **Native USB** | ESP32 native USB |

On an S3 with two USB sockets, use **COM/UART** for the relay even if both sockets show a COM number in Windows. The other socket can power a Download Play sender, but it won’t carry serial data for the supplied S3 relay.

1. Close any Celio bridge or serial monitor that is open. Plug the board into your PC with a USB data cable.
2. Open [Spacehuhn ESP Web Tool](https://esptool.spacehuhn.com/) in desktop Chrome or Edge. Click **Connect** and select the board's USB serial **COM port**. If several ports appear, unplug and reconnect the board to identify its port.
3. Choose the `.bin` for your board from the **Celio Relay** folder. Set the address to `0x0`. If the page already shows `0x` beside the address box, type `0`. Click **Program** and wait for it to finish.
4. Close the flasher tab so the PC Bridge can use the port. If the board has not restarted, press **RESET** once.

If the board does not appear or connect, see the [Celio relay flashing guide](<Celio Relay/README.md>).

## 3. Start the Windows bridge

Keep the **PC Bridge** folder together. Run the Windows launcher from the extracted folder. It creates a local Python environment on first use and checks Celio’s certificate against the Windows certificate store.

1. Install Python 3.10 or newer for Windows. [Python for Windows](https://www.python.org/downloads/windows/)
2. Open the extracted **PC Bridge** folder and double-click **Open Celio Bridge.cmd**. Let the first-run setup finish downloading the Python libraries. Use the same launcher each time you play.
3. Keep the command window open. The bridge should open in your browser. If it doesn't, paste the local address from the command window into your browser.
4. Select the ESP32's **Serial port** and click **Open port**. If the port is missing, click **Refresh**. To find the board's port, check which entry appears in **Device Manager → Ports (COM & LPT)** when you plug it in.

The page shows **PC Bridge 1.4.0** and **Regional servers**. The [bridge guide](<PC Bridge/README.md>) explains the messages in **Activity**.

## 4. Connect and play

1. With the game running, press **L + R + SELECT** once to turn Wi-Fi on. On DS Lite, the power LED blinks while Wi-Fi is on. Press the same buttons again to turn Wi-Fi off and end any active link.

   > **Known Wi-Fi quirk**
   >
   > Occasionally, it takes a few tries to connect the DS to the PC Bridge. Watch the **Activity** box for the ping and pong messages (`DS-HELLO`, `PONG`, then `DS-PONG-OK`). If the connection doesn’t complete, press **L + R + SELECT** once to turn Wi-Fi off, then press **L + R + SELECT** again to turn it back on. Repeat until the bridge shows **DS Wi-Fi round trip passed**.

2. The host selects the room size and clicks **Create room**. Everyone else enters the four-digit code, including any leading zeroes, and clicks **Join**. Use the updated bridge or a compatible regional Celio client on each PC. Use **2 players** for a one-on-one battle or trade, **4 players** for Multi Battle, and **2, 3, or 4 players** for Record Mixing.
3. Wait for **DS Wi-Fi round trip passed** and **all players present** in the browser. At the upstairs Cable Club, have everyone choose the same activity. The in-game host confirms once the expected player count appears.
4. When finished, exit the in-game link, then click **Leave room** in the browser. Use **Quit bridge** to close the bridge. If the relay stops mid-session, start again in a fresh room.

For Emerald **Record Mixing**, use a fresh room and choose **RECORD CORNER** at the same Cable Club counter. The option opens after you reach the Mauville City Pokémon Center. Accept the save prompt, confirm the player count, and have everyone take a separate seat inside. Wait for **Record mixing completed** on each game before leaving.

## If you get stuck

| What you see | What to check |
| --- | --- |
| **GBA BIOS NOT FOUND** | Check that `_gba/bios.bin` is exactly 16 KiB and is on the card the runner is using. |
| A `.gba` opens in GBARunner2 from TWiLight Menu++ | Check that the file is at `_nds/TWiLightMenu/emulators/GBARunner3.nds`, spelled exactly that way. |
| Emerald stays on a white screen | Check that `_gba/configs` on the card has the file for your game's language. |
| **COULD NOT READ THE SD CARD** | Check the card and its flashcart or TWiLight Menu++ setup. If the flashcart menu fails to launch the runner on DS Lite, try opening the `.nds` through TWiLight Menu++. |
| The ROM list appears with a cartridge inserted | Power off, reseat the cartridge, then open the runner without holding SELECT. |
| No COM port appears or the port won't open | Try a USB data cable, click **Refresh**, and close any Arduino Serial Monitor or other window using that port. |
| **No serial data** | Check the socket in the [relay table](<Celio Relay/README.md>). With the UART port open, press RESET on the relay once and look for `Ruby Celio USB relay ready`. |
| **Relay ready** without `DS-HELLO` | Confirm the game is running. Use **L + R + SELECT** to switch Wi-Fi on. If it’s already on, toggle it off and on again. |
| `PONG` appears without `DS-PONG-OK` | Look for `SENT_TO_DS PONG`. Turn DS Wi-Fi off and on again. Wait for **DS Wi-Fi round trip passed**. |
| Wi-Fi passes but the room fails | Confirm all players use the updated bridge or a compatible Celio client. Create a fresh room and enter all four digits. Check the PC’s internet connection if the error continues. |
| A certificate error appears | Launch the extracted bridge using **Open Celio Bridge.cmd**. Check Windows date and time. Include the **Activity** error when reporting a problem. |
| The room is waiting for players | Check that everyone joined the same four-digit room and that the host selected the intended room size. |

## How the Celio link works

The ARM9 runs the GBA game. At launch, the runner checks the game's link code against a known signature and uses the ROM revision where the hook requires it. On a match, it patches the wired Cable Club routines in memory for that session.

The ARM7 sends the multiplayer commands over DS Wi-Fi to the ESP32, which relays them over USB to the Windows PC Bridge. This local exchange works before you create a room. The bridge then connects over the internet to Celio. Codes **0000–4999** identify US rooms and **5000–9999** identify Asia rooms. Players in different regions can join the same room by entering the same code.

## Hardware compatibility

**PC Bridge 1.4.0 passed DS connection tests on all six supported ESP32 relay models.** Each test checked the connection from a Nintendo DS through the relay to the Windows bridge.

| Relay models | USB socket | DS connection |
| --- | --- | --- |
| Original ESP32 / ESP-32S, ESP32-S3, ESP32-C3 | COM / UART | Passed on all three |
| ESP32-S2, ESP32-C5, ESP32-C6 | Native USB | Passed on all three |

### Earlier hardware results

The included runner was verified on real **DSi and 3DS** hardware. A DS flashcart and TWiLight Menu++ both worked on each console. Hardware tests covered Download Play and Celio Relay on all six supported ESP32 models.

For **1.2.0**, we tested Slot 2 on a DS Lite with **R4, DSpico, and DSTWO**. We also tested **TWiLight Menu++ on 3DS**. Other flashcarts may work if they can launch homebrew and provide an ARM7-compatible DLDI driver.

Hardware tests of the build included in 1.1.0 passed for **2-player battles**, **4-player Multi Battle**, and **2-, 3-, and 4-player Record Mixing**. In the 3- and 4-player Record Mixing tests, everyone finished saving and a partner's Secret Base was visible after reloading.

The table shows the supported English retail revisions. Version 1.2.1 extended support to all 47 retail language and revision combinations.

| Game | Supported English GBA retail revisions |
| --- | --- |
| Ruby | Rev 0, Rev 1, Rev 2 |
| Sapphire | Rev 0, Rev 1, Rev 2 |
| Emerald | Rev 0 |
| FireRed | Rev 0, Rev 1 |
| LeafGreen | Rev 0, Rev 1 |

Hardware tests covered revisions 0, 1 and 2 of Ruby and Sapphire, FireRed revision 0 and LeafGreen revision 1. FireRed and LeafGreen passed Single Battles, Double Battles and trades on a DS Lite with both the Slot 1 and Slot 2 builds.

## Source and development

The [build guide](https://github.com/ColtinDS/GBARunner-3-Celio/blob/v1.4.0/BUILD.md) covers the runner, relay firmware, Download Play builders and the Windows bridge. For the packaged runner and Windows bridge, use the [release ZIP](https://github.com/ColtinDS/GBARunner-3-Celio/releases/download/v1.4.0/GBARunner3.Celio1.4.0.zip).

## AI assistance

AI assisted with development, testing and documentation. Hardware results above come from hands-on tests.

## Credits

- **Gericom** created GBARunner3, the GBA hypervisor used as the foundation for this runner. [GBARunner3](https://github.com/Gericom/GBARunner3)
- **Wokann** developed the Slot-2 save integration, cartridge game-code matching, and physical cartridge RTC passthrough with ROM-cache mirroring used in this runner. [Slot-2 Save source](https://github.com/Wokann/GBARunner3/tree/cache-hicode/slot2save)
- **chr5122** contributed the G1S PCM DMA wrap, HBlank timing correction, and local RFU/LinkWifi transport work carried into this runner. [Slot-2 Online](https://github.com/chr5122/GBARunner3-Slot2-Online) · [review branch](https://github.com/chr5122/GBARunner3/tree/review/slot2save-local-rfu)
- **Gericom**, **shutterbug2000**, and **Apache Thunder** developed HaxxStation, used for DS Download Play.
- **FIX94** wrote [Wii DS ROM Sender](https://github.com/FIX94/wii-ds-rom-sender), a reference for the ESP32 sender’s packet format and timing.
- **Celio-Link** created the Celio online linking platform and server infrastructure. [Celio-Link](https://github.com/Celio-Link)
- **Ashton** worked on direct GBA link hardware emulation.
- **Lithium** helped with general project testing.
- **Shinygati** collaborated on development and testing of 1.2.0/1.2.1 and developed the ESP32 sender firmware used by the Download Play builders.
- **Penguin** tested the original ESP-32S Download Play sender and Celio relay on real hardware for 1.2.3.

See the [runner component credits and license notices](THIRD-PARTY-NOTICES.txt) for the libraries used by GBARunner3 Celio.
