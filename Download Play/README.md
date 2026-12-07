# Optional DS Download Play source

This folder contains the ten files supplied in **GBARunner 3 Celio 1.2.2 Download Play.zip**. It is a separate, uncompiled source snapshot for a possible way to send a Slot 2 runner to a Nintendo DS or DS Lite through DS Download Play. The standard 1.2.1 runner, Windows bridge, ESP32-S3 relay, and game settings are included unchanged in the 1.2.2 release ZIP.

**There is no Download Play `.nds` or ESP32 sender firmware in this release.** This source snapshot has not been built or tested as part of 1.2.2. It does not by itself add a Download Play choice to the standard runner.

## Inputs for a future local build

The sender design requires your own **16 KiB GBA BIOS dump** and your own **legally dumped DS Download Station Volume 1** (USA or EUR). Neither file is provided, and you should keep both local. The scripts check their SHA-1 hashes before using them. They do not download, create, or supply either file.

The supplied scripts also refer to files that were not in the ZIP, including the full `runner/Celio` tree, a project-local `libnds-1.8.3`, `Tools/make_embedded_settings.py`, `Tools/make_sender.py`, and `firmware/sender`. As supplied, **Build-Windows.cmd and build.py cannot produce a sender**. The two files under `runner/Celio` are an ARM9 Makefile and a BIOS placeholder assembly file, not a complete runner. `Tools/make_game_settings.py` generates settings from a full source tree that is also absent. The build scripts now check for those missing paths first; the Windows build window disables Build and lists what is missing.

This folder is kept separate so the released Celio runner and its rebuild path do not depend on an incomplete Download Play implementation. See [BUILD.md](BUILD.md) for the source inventory. The standard runner source in `../Source/Runner` is an earlier 1.2.0 baseline; it is not the source of the unchanged 1.2.1 release binary.

## Credits

**Shinygati** developed the ESP32 sender firmware for the 1.2.2 Download Play work. The firmware source and compiled sender image are not included in the supplied ZIP, so this release does not distribute them. See the main [credits](../README.md#credits) for the existing Celio project contributors.
