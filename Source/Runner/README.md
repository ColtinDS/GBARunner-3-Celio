# Runner source

This folder contains the earlier 1.2.0 source baseline for the GBARunner 3 Celio runner. It boots a GBA cartridge in Slot 2 when one is inserted, or lets you choose a `.gba` file from the SD card. Its version string and rebuild output still say 1.2.0.

The 1.2.3 release carries the published 1.2.1 runner binary. Rebuilding this source produces a separate 1.2.0 build; it does not reproduce that release binary. For a local rebuild, follow the [Nintendo DS build instructions](../../BUILD.md#nintendo-ds-runner) and use `Source/rebuild.sh`.
