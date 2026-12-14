# GBARunner 3 Celio 1.2.5

- Major hotfix for the ESP-32 and ESP32-S3 Download Play senders. Both sender builders now use the updated transfer handling to send GBARunner3 Celio much more reliably. ColtinDS reports successful launches on every recent hardware test.
- Updated both local builders to create the 1.2.5 sender from the user's own GBA BIOS and USA DS Download Station Volume 1 dump. The original ESP32 Download Play model is now labeled **ESP-32** in the builder and instructions.
- The ready-to-use runner, Celio relay images, PC bridge, and game settings are unchanged from 1.2.4.

To get started, download the ZIP below and follow its [Download Play guide](https://github.com/ColtinDS/GBARunner-3-Celio/blob/main/Download%20Play/README.md). The builder needs Python on your Windows PC. Flash the generated sender with the [ESP Web Tool](https://esptool.spacehuhn.com/) using your board's COM port at address `0x0`.

## Planned 1.3.0

ESP32-S2, ESP32-C3, ESP32-C5, and ESP32-C6 support is planned for 1.3.0, expected by **January 15, 2027**. No further major updates or additions are planned after 1.3.0.

# GBARunner 3 Celio 1.2.4

- Fixed a rare ESP32-S3 DS Download Play failure at 100% in HaxxStation. The updated S3 builder uses your own GBA BIOS and USA DS Download Station Volume 1 dump.
- This hotfix updates the ESP32-S3 Download Play builder. The ESP-32S builder and Celio relay images are unchanged.

# GBARunner 3 Celio 1.2.3

- Added a local Download Play builder for the original ESP32 / NodeMCU ESP-32S alongside the ESP32-S3 builder. Each model has its own folder under `Download Play`. The builders require the user's own GBA BIOS and legally dumped USA DS Download Station Volume 1; no generated sender or private input is distributed.
- Both Download Play builders use Python and create one ESP32 `.bin` when you run `Build-Windows.cmd`. devkitPro is no longer required to use either builder in 1.2.3; supply your own GBA BIOS and USA DS Download Station Volume 1 dump.
- Added Celio Relay support for the original ESP-32S. Select its firmware from `Celio Relay/ESP-32S`. Flash it to your ESP-32 with the [ESP Web Tool](https://esptool.spacehuhn.com/).
- Both board models' Download Play senders and Celio relays were tested on real hardware. Penguin verified both ESP-32S modes. Thank you, Penguin, for the hardware testing.
- Clarified the source map and Windows builder steps, including the instructions inside both Download Play builder ZIPs.

# GBARunner 3 Celio 1.2.2

- Carried forward every file in the published 1.2.1 ZIP unchanged, including the runner, Windows PC Bridge, ESP32-S3 relay firmware, and Emerald settings. The runner file keeps its 1.2.1 name because it is the same binary.
- Added the supplied DS Download Play source in a separate optional folder. No Download Play sender, bootable Download Play runner, or ESP32 sender firmware was compiled or hardware-tested for this release. The supplied source lacks files required by its build scripts.
- A local build requires the user's own GBA BIOS and legally dumped DS Download Station Volume 1 (USA or EUR). Neither is distributed.
- Credited Shinygati for developing the ESP32 sender firmware for the Download Play work.
- Updated the optional build scripts to list missing source paths before accepting a build. Documented that the repository's standard runner source remains a 1.2.0 baseline, while the release carries the published 1.2.1 binary.

# GBARunner 3 Celio 1.2.1

- Fixed a rare save related bug when leaving the game too quickly.
- Added support to all 47 languages/revisions.
- Verified on real **DSi and 3DS** hardware. A DS flashcart and TWiLight Menu++ both worked on each console.

# GBARunner 3 Celio 1.2.0

## Runner and compatibility

- One `GBARunner 3 Celio 1.2.0.nds` boots physical Slot 2 cartridges on DS and DS Lite and loads ROMs from SD. Slot 2 boot was verified on **R4, DSpico, and DSTWO**.
- On DS Lite, open the same `.nds` through TWiLight Menu++ if the flashcart menu has trouble launching it. On DSi, 2DS, and 3DS, select a `.gba` in TWiLight and launch it with GBARunner3, or open the runner directly and use its game picker. **TWiLight Menu++ on 3DS was verified on hardware.**
- The game picker remembers the last ROM folder. SD saves go in the `saves` folder beside the ROM. In DS mode, a ROM can use an inserted cartridge's save if their game codes match. Booting a cartridge directly uses its own save.
- Fixed startup handling for ROM paths passed by a launcher and added on-screen errors for missing ROMs, missing BIOS files, and unreadable SD cards.

## Every ESP32 with Wi-Fi

- The relay firmware now ships for **ESP32, ESP32-S2, ESP32-S3, ESP32-C3, ESP32-C5 and ESP32-C6**. Each chip except the original ESP32 has a **UART** build for boards with a USB-to-serial chip or a UART port, and a **USB** build for the chip's own USB port (boards such as the ESP32-C3 SuperMini and S2 Mini).
- On the dual-band ESP32-C5, the relay keeps its access point on 2.4 GHz, the only band the DS uses.
- The PC Bridge raises DTR on the ESP32's own USB port so the S2's USB serial can send. Boards on a USB-to-serial chip are opened exactly as before.
- The `ESP32-S3` folder is now `ESP32`, and the release folder is **ESP32 Firmware**.

## Every language and revision

- Celio linking now works with **every language and revision** of Ruby, Sapphire, Emerald, FireRed, and LeafGreen: English, Japanese, French, German, Italian, and Spanish. Before, only the English games linked.
- The runner now finds the game's link code by fingerprint instead of a list of fixed addresses. It was checked against all 47 retail versions, and ROM hacks that leave the link code alone are covered too.
- For Emerald in any language, copy the matching file from `_gba/configs` to your SD card (for example `BPEI00.json` for Italian).

## Saves

- **Fixed lost saves.** The end of a Gen 3 save could stay in memory instead of reaching the SD card, so turning the console off made the game load its older save. This could also undo an online trade.
- Saves now reach the SD card about a second after the game finishes saving, without slowing the game down. Wait 2 seconds after saving before you turn the console off.
- Saves are now also written in the background on DSi, 2DS, and 3DS, and the power button saves before switching off.

## Wi-Fi and ESP32-S3

- **L + R + SELECT is more responsive.** Press it once in-game to turn Wi-Fi on and wait for **DS Wi-Fi round trip passed** in the PC Bridge. On DS Lite, the power LED blinks while Wi-Fi is on. Press the shortcut again to turn Wi-Fi off and end any active link.
- The runner can start Wi-Fi in DSi mode, stays connected while you wait for a room, and retries the handshake if the connection stalls.
- The updated ESP32-S3 firmware keeps the active session during Wi-Fi checks so valid PC Bridge replies can get through. Use the included **1.2.0 relay firmware** with this runner.

## Windows PC Bridge

- The updated bridge uses the Windows certificate store to verify the connection to Celio.
- **Open Celio Bridge.cmd** creates a local Python environment on first run, recreates it if its Python can no longer start, and reinstalls dependencies when the requirements change.

## Credits

- **Gericom** created GBARunner3, the foundation for this runner. [GBARunner3](https://github.com/Gericom/GBARunner3)
- **Celio-Link** created the Celio online linking platform and server infrastructure. [Celio-Link](https://github.com/Celio-Link)
- **Ashton** is working on direct GBA link hardware emulation.
- **Lithium** helped with general project testing.
- **Shinygati** is now a project collaborator and helped develop and test version 1.2.0.
