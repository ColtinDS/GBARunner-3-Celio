# GBARunner 3 Celio runner source

This folder contains the runner code, including Shinygati's 1.2.1 save fix and expanded game language and revision support. The 1.3.0 release carries forward the same ready-to-use runner `.nds` from 1.2.1.

On a DS or DS Lite, the runner can boot a GBA cartridge in Slot 2. It can also load a `.gba` file from an SD card. The ARM7, ARM9, bootstrap, and bundled libtwl code are all under `code`.

For a local developer build, use [rebuild.sh](../rebuild.sh) and the [build guide](../../BUILD.md). The script saves a separately named `GBARunner3-Celio-source-build.nds` in an isolated output folder.

## Credits

- **Gericom** created GBARunner3, the foundation of this runner. [GBARunner3](https://github.com/Gericom/GBARunner3)
- **Wokann** developed the Slot-2 save integration, cartridge game-code matching, and physical cartridge RTC passthrough with ROM-cache mirroring used here. [Slot-2 Save source](https://github.com/Wokann/GBARunner3/tree/cache-hicode/slot2save)
- **chr5122** contributed the G1S PCM DMA wrap, HBlank timing correction, and local RFU/LinkWifi transport work carried into this source. [Slot-2 Online](https://github.com/chr5122/GBARunner3-Slot2-Online) · [review branch](https://github.com/chr5122/GBARunner3/tree/review/slot2save-local-rfu)
