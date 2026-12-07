# Optional DS Download Play source

This folder contains source and build scripts for a proposed DS Download Play sender. It contains the files supplied in GBARunner 3 Celio Source DS Download. The 1.2.2 release has no compiled sender, bootable Download Play runner, or ESP32 sender firmware.

## Contents and build status

The folder has build scripts, an ARM9 Makefile, a BIOS placeholder assembly file, and documentation. See [BUILD.md](BUILD.md) for the file inventory.

The scripts refer to files absent from this folder, including most of the runner, local libnds, sender firmware source, Tools/make_embedded_settings.py, and Tools/make_sender.py. They cannot produce a sender or runner from this folder alone. The README previously mentioned a bridge page, flash.py, tests, and license documents, which are also absent.

A completed local build would require your own 16 KiB GBA BIOS dump and your own legally dumped DS Download Station Volume 1 (USA or EUR). Neither is included. Keep both files on your PC. The scripts contain SHA-1 checks for these inputs.

## Standard Celio release

The 1.2.2 release ZIP also includes the published 1.2.1 runner, Windows PC Bridge, ESP32-S3 relay image, and game settings. Use the [main guide](../README.md) for that setup. Source/Runner in the GitHub repository is an earlier 1.2.0 source baseline and does not reproduce the 1.2.1 runner binary.

## Credits

**Gericom** created GBARunner3, the GBA hypervisor used as the foundation for this runner. [GBARunner3](https://github.com/Gericom/GBARunner3)

**Gericom** also helped develop HaxxStation, which was used during development of the optional DS Download Play feature.

**Shinygati** developed the ESP32 sender firmware for the 1.2.2 Download Play work. The firmware source and compiled sender image are not included in this release. See the main [credits](../README.md#credits) for the existing Celio project contributors.
