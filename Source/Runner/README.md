# Runner source

This folder contains GBARunner 3 Celio runner source, including changes committed for 1.2.1. It boots a GBA cartridge in Slot 2 when one is inserted, or lets you choose a `.gba` file from the SD card. Its rebuild script still labels the output 1.2.0.

The 1.2.3 release carries the published, hardware-tested 1.2.1 runner binary. A fresh build of this source has different ARM9 and ARM7 program code, so it is not a verified copy of that binary. The cause has not yet been established. For a local rebuild, follow the [Nintendo DS build instructions](../../BUILD.md#nintendo-ds-runner) and use `Source/rebuild.sh`.
