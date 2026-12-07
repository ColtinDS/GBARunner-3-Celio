# Optional DS Download Play source

This folder contains the files supplied in **GBARunner 3 Celio 1.2.2 Download Play.zip**. It is a separate, uncompiled source for a possible way to send a Slot 2 runner to a Nintendo DS or DS Lite through DS Download Play. The standard 1.2.1 runner, Windows bridge, ESP32-S3 relay, and game settings are included unchanged in the 1.2.2 release ZIP.

**There is no Download Play `.nds` or ESP32 sender firmware in this release.** This source has not been built or tested as part of 1.2.2. It does not by itself add a Download Play choice to the standard runner.

## Inputs for a local build

The sender design requires your own **16 KiB GBA BIOS dump** and your own **legally dumped DS Download Station Volume 1** (USA or EUR). Neither file is provided, and you should keep both local. The scripts check their SHA-1 hashes before using them. They do not download, create, or supply either file.

Download Play is included as optional source only. This release has no compiled Download Play sender or runner, and the included files are not sufficient to build one.

This folder is kept separate so the released Celio runner and its rebuild path do not depend on Download Play implementation. See [BUILD.md](BUILD.md) for the source inventory. The standard runner source in `../Source/Runner` is an earlier 1.2.0 baseline; it is not the source of the unchanged 1.2.1 release binary.

## Credits

**Gericom** created GBARunner3, the GBA hypervisor used as the foundation for this runner. [GBARunner3](https://github.com/Gericom/GBARunner3)

**Gericom** also helped develop HaxxStation, which was used during development of the optional DS Download Play feature.

**Shinygati** developed the ESP32 sender firmware for the 1.2.2 Download Play work. The firmware source and compiled sender image are not included in the supplied ZIP, so this release does not distribute them. See the main [credits](../README.md#credits) for the existing Celio project contributors.
