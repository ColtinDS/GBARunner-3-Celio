# GBARunner 3 Celio runner source

This folder contains the runner code, including Shinygati's 1.2.1 save fix and expanded game language and revision support. The 1.2.4 release carries forward the same ready-to-use runner `.nds` from 1.2.1.

On a DS or DS Lite, the runner can boot a GBA cartridge in Slot 2. It can also load a `.gba` file from an SD card. The ARM7, ARM9, bootstrap, and bundled libtwl code are all under `code`.

For a local developer build, use [rebuild.sh](../rebuild.sh) and the [build guide](../../BUILD.md). The script saves a separately named `GBARunner3-Celio-source-build.nds` in an isolated output folder.
