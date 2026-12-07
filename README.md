# GBARunner 3 Celio

**[Download GBARunner 3 Celio 1.2.2 (ZIP)](https://github.com/ColtinDS/GBARunner-3-Celio/releases/download/v1.2.2/GBARunner3.Celio1.2.2.zip)**

Play Pokémon solo or use Celio for **2–4 player** link sessions on a Nintendo DS, DS Lite, DSi, 2DS, or 3DS. GBARunner 3 Celio supports all original retail revisions of Pokémon Ruby, Sapphire, Emerald, FireRed, and LeafGreen.

Version **1.2.2** carries forward the published 1.2.1 runner, Windows PC Bridge, ESP32-S3 relay firmware, and game settings unchanged. It adds a **separate, optional DS Download Play Creator**. The release contains no prebuilt Download Play sender or bootable Download Play runner. The standard runner continues to launch from a flashcart or TWiLight Menu++.

The optional builder is in [Download Play](<Download Play/README.md>). A local build requires your own GBA BIOS and your own legally dumped **DS Download Station Volume 1 (USA)**. The included ESP32-S3 firmware base has its embedded assets removed; the builder fills them from your local inputs. See its [build guide](<Download Play/BUILD.md>) for the source layout.

## Before you start

- You need a console that can launch homebrew from a compatible DS flashcart or TWiLight Menu++. A DS or DS Lite can also boot a physical GBA cartridge in Slot 2.
- For Celio with the included firmware image, you need an internet-connected Windows PC, an ESP32-S3 board, and a USB cable that carries data. The repository has relay source for other Wi-Fi-capable ESP32 chips, but this ZIP includes only the ESP32-S3 image.
- For a link session, each player needs a Celio-capable setup. For Multi Battle, use four players on the same supported Pokémon title, with Celio clients or adapters that support four seats.
- To compile the runner from source or use the optional Download Play Creator, install devkitPro with the Nintendo DS development tools. [devkitPro Windows installer](https://github.com/devkitPro/installer/releases)

In Windows, right-click the ZIP, select **Extract All**, and open the extracted folder. Keep the files inside **PC Bridge** together.

### What's in the ZIP

| Item | What it is | Where it goes |
| --- | --- | --- |
| `GBARunner 3 Celio 1.2.1.nds` | The unchanged, published 1.2.1 runner | Anywhere on the SD card you can launch homebrew from |
| `_gba\` | Per-game settings (`configs`) | Root of the SD card, merged with any `_gba` folder already there |
| `_nds\TWiLightMenu\emulators\GBARunner3.nds` | The same runner under the name TWiLight Menu++ looks for | Root of the SD card, **only if you use TWiLight Menu++** |
| `ESP32-S3 Firmware\` | The unchanged 1.2.1 ESP32-S3 relay image | Stays on your PC; flash it in step 2 |
| `PC Bridge\` | The Windows bridge | Stays on your PC; run it in step 3 |
| `Download Play\` | Optional Download Play Creator source and Windows builder | Keep it on your PC; see its README before using it |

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

Insert the GBA cartridge with the console powered off, then open the `.nds` from your flashcart menu. The runner boots the cartridge and uses its save. If the flashcart menu has trouble launching it on DS Lite, open the same `.nds` through **TWiLight Menu++** with the cartridge inserted.

Hold **SELECT** while the runner starts to open the game picker with a cartridge inserted. The cartridge appears as the first entry.

### DSi, 2DS, and 3DS with TWiLight Menu++

These systems load games from the SD card. Leave the runner in DSi mode for access to the console's SD card.

- **Launch the game from TWiLight Menu++.** Copy the ZIP's `_nds` folder to the SD card root (step 3 above). Keep the file name exactly `GBARunner3.nds`, with no spaces, or TWiLight Menu++ falls back to its own GBARunner2. Select the game's `.gba` in TWiLight Menu++ and launch it with GBARunner3. TWiLight passes the selected ROM to the runner, so the game opens directly. [TWiLight Menu++ GBARunner3 setup](https://github.com/DS-Homebrew/TWiLightMenu/releases/tag/v27.5.0)
- **Open the runner itself.** Launch the `.nds` from a visible folder in TWiLight Menu++, then choose a game in the runner's built-in picker.

### Using the game picker

The picker appears on direct launch without a cartridge. Use the **D-Pad** to move, **A** to open a folder or start a ROM, **B** to go up a folder, and **L/R** to page. The picker shows `.gba` and `.agb` files and remembers the folder of the last game you played.

### Optional DS Download Play Creator

The `Download Play` folder contains the optional creator source, Windows builder, and a firmware base with its embedded assets removed. It contains no prebuilt sender or bootable Download Play runner. A local build requires your own GBA BIOS and a legally dumped DS Download Station Volume 1 (USA). See the [Download Play Creator guide](<Download Play/README.md>); the standard setup above does not need a Download Station dump.

## 2. Flash the ESP32-S3

Use the unchanged **1.2.1 ESP32-S3 relay firmware** in `ESP32-S3 Firmware/CELIO RELAY NDS 1.2.1.bin`. Reflash the board if it runs an older relay. Use the same board port for flashing and the PC Bridge. The separate Download Play Creator does not replace this relay firmware and includes no prebuilt sender image.

1. Close any Celio bridge or serial monitor that is open. Plug the board into your PC with a USB data cable, using the same ESP32-S3 port for flashing and for the bridge.
2. Open Spacehuhn ESP Web Tool in desktop Chrome or Edge. Click **Connect** and select the board's USB serial port. [Spacehuhn ESP Web Tool](https://esptool.spacehuhn.com/)
3. Choose `CELIO RELAY NDS 1.2.1.bin` from the ZIP's **ESP32-S3 Firmware** folder. Set the address to `0x0`. If the page already shows `0x` beside the address box, type `0`. Click **Program** and wait for it to finish.
4. Close the flasher tab so the PC bridge can use the port. If the board has not restarted, press **RESET** once.

If the board does not appear or connect, see the [ESP32 setup guide in the repository](https://github.com/ColtinDS/GBARunner-3-Celio/blob/main/ESP32/README.md).

## 3. Start the Windows bridge

The 1.2.1 PC Bridge uses the Windows certificate store to verify its connection to Celio. The launcher creates a local Python environment on first run, recreates it if its Python can no longer start, and reinstalls dependencies when the requirements change.

1. Install Python 3.10 or newer. If the installer offers **Add Python to PATH**, enable it. [Python for Windows](https://www.python.org/downloads/windows/)
2. Open the extracted **PC Bridge** folder and double-click **Open Celio Bridge.cmd**. Let the first-run setup finish downloading the Python libraries. Use the same launcher each time you play.
3. Keep the command window open. The bridge should open in your browser. If it doesn't, paste the local address from the command window into your browser.
4. Select the ESP32's **Serial port** and click **Open port**. If the port is missing, click **Refresh**. To find the board's port, check which entry appears in **Device Manager → Ports (COM & LPT)** when you plug it in.

## 4. Connect and play

1. With the game running, press **L + R + SELECT** once to turn Wi-Fi on. The shortcut is more responsive in 1.2.0. On DS Lite, the power LED blinks while Wi-Fi is on. Press the same buttons again to turn Wi-Fi off and end any active link.
2. The host selects the room size and clicks **Create room**. Everyone else joins with the four-digit code. Use **2 players** for a one-on-one battle or trade, **4 players** for Multi Battle, and **2, 3, or 4 players** for Record Mixing.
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
| The Wi-Fi check does not pass | **DS Wi-Fi round trip passed** confirms the local connection between the DS and the PC Bridge. Check that the board is running the 1.2.1 relay firmware and that the bridge has opened the correct COM port. |
| **Room request failed** or a certificate error appears | Creating or joining a room checks the Windows PC's connection to Celio. Open the 1.2.1 bridge with **Open Celio Bridge.cmd** and let setup finish. If the room still fails, include the full **Activity** message when reporting it. |
| The room is waiting for players | Check that everyone joined the same four-digit room and that the host selected the intended room size. |

## How the Celio link works

The ARM9 runs the GBA game. At launch, the runner checks the game's link code against a known signature and uses the ROM revision where the hook requires it. On a match, it patches the wired Cable Club routines in memory for that session.

The ARM7 sends the multiplayer commands over DS Wi-Fi to the ESP32, which relays them over USB to the Windows PC Bridge. The bridge connects to Celio. The same path works for cartridges and ROM files.

## Compatibility and test status

The unchanged **1.2.1 runner** was verified on real **DSi and 3DS** hardware. A DS flashcart and TWiLight Menu++ both worked on each console. The optional Download Play Creator includes no prebuilt output. An earlier locally built ESP32-S3 candidate appeared in DS Download Play; transfer and runner boot remain unverified.

For **1.2.0**, we tested Slot 2 on a DS Lite with **R4, DSpico, and DSTWO**. We also tested **TWiLight Menu++ on 3DS**. Other flashcarts may work if they can launch homebrew and provide an ARM7-compatible DLDI driver.

Hardware tests of the build included in 1.1.0 passed for **2-player battles**, **4-player Multi Battle**, and **2-, 3-, and 4-player Record Mixing**. In the 3- and 4-player Record Mixing tests, everyone finished saving and a partner's Secret Base was visible after reloading.

The 1.1.0 runners also passed local loopback tests with all four seats on both Slot 1 and Slot 2. The tests covered command exchange, dropped packets, and reopening the link in the same room. The table records earlier English retail revision coverage; 1.2.1 extended support to all 47 retail language and revision combinations.

| Game | Supported English GBA retail revisions |
| --- | --- |
| Ruby | Rev 0, Rev 1, Rev 2 |
| Sapphire | Rev 0, Rev 1, Rev 2 |
| Emerald | Rev 0 |
| FireRed | Rev 0, Rev 1 |
| LeafGreen | Rev 0, Rev 1 |

In earlier builds, Ruby and Sapphire rev 0, rev 1, and rev 2 passed hardware revision checks. Local boot, save-path, and relay checks also passed for Ruby rev 2, Sapphire rev 2, and Emerald rev 0. FireRed and LeafGreen passed Single Battles, Double Battles, and trades on a DS Lite with both the Slot 1 and Slot 2 builds.

LeafGreen rev 1 was explicitly confirmed on hardware. FireRed rev 0 was explicitly confirmed on hardware.
Local tests confirmed that Celio hooks install on both 1.0.0 runners for retail English FireRed rev 0 and rev 1, and LeafGreen rev 0 and rev 1.

The earlier browser bridge passed local tests with a simulated COM port and Celio reference server. These covered a Wi-Fi check, room controls, automatic seat requests, and the linked command exchange for both Slot 1 and Slot 2.

## Source and build status

In the repository, `Source/Runner` is the earlier 1.2.0 source baseline. Its rebuild script still identifies its output as 1.2.0; it does not reproduce the unchanged 1.2.1 binary in this release. The separate `Download Play` folder contains the optional creator source and Windows builder. It compiles a local sender from the user's own inputs; the release includes no prebuilt Download Play output. See the [repository build notes](https://github.com/ColtinDS/GBARunner-3-Celio/blob/main/BUILD.md) and the [Download Play build guide](<Download Play/BUILD.md>).

## AI assistance

The Celio integration used AI assistance during development and documentation. The hardware results reported in this guide come from hands-on testing.

## Credits

- **Gericom** created GBARunner3, the GBA hypervisor used as the foundation for this runner. [GBARunner3](https://github.com/Gericom/GBARunner3)
- **Gericom** also helped develop HaxxStation, which was used during development of the optional DS Download Play feature.
- **Celio-Link** created the Celio online linking platform and server infrastructure. [Celio-Link](https://github.com/Celio-Link)
- **Ashton** is working on direct GBA link hardware emulation.
- **Lithium** helped with general project testing.
- **Shinygati** collaborated on development and testing of 1.2.0/1.2.1 and developed the ESP32 sender firmware for the 1.2.2 Download Play work. The included firmware base has its embedded assets removed.
