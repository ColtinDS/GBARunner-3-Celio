# GBARunner 3 Celio 1.2.0

## Runner and compatibility

- One `GBARunner 3 Celio 1.2.0.nds` boots physical Slot 2 cartridges on DS and DS Lite and loads ROMs from SD. Slot 2 boot was verified on **R4, DSpico, and DSTWO**.
- On DS Lite, open the same `.nds` through TWiLight Menu++ if the flashcart menu has trouble launching it. On DSi, 2DS, and 3DS, select a `.gba` in TWiLight and launch it with GBARunner3, or open the runner directly and use its game picker. **TWiLight Menu++ on 3DS was verified on hardware.**
- The game picker remembers the last ROM folder. ROM saves go in the `saves` folder beside the ROM. Physical cartridges use their own saves.
- Fixed startup handling for ROM paths passed by a launcher and added on-screen errors for missing ROMs, missing BIOS files, and unreadable SD cards.

## Wi-Fi and ESP32-S3

- **L + R + SELECT is more responsive.** Press it once in-game to turn Wi-Fi on and wait for **DS Wi-Fi round trip passed**. The power LED blinks while Wi-Fi is on. Press the shortcut again to turn Wi-Fi off and end any active link.
- The runner can start Wi-Fi in DSi mode, stays connected while you wait for a room, and retries the handshake if the connection stalls.
- The updated ESP32-S3 firmware keeps the active session during Wi-Fi checks so valid PC Bridge replies can get through. Use the included **1.2.0 relay firmware** with this runner.

## Windows PC Bridge

- The updated bridge uses Windows' certificate trust to verify the connection to Celio.
- **Open Celio Bridge.cmd** rebuilds the bridge's local Python environment if the bundled copy cannot run and reinstalls dependencies when the requirements change.

## Credits

- **Gericom** created GBARunner3, the foundation for this runner. [GBARunner3](https://github.com/Gericom/GBARunner3)
- **Celio-Link** created the Celio online linking platform and server infrastructure. [Celio-Link](https://github.com/Celio-Link)
- **Ashton** is working on direct GBA link hardware emulation.
- **Lithium** helped with general project testing.
- **Shinygati** is now a project collaborator and helped develop and test version 1.2.0.
