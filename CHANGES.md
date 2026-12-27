# Changes

## 1.3.0 (final) — December 26, 2026

This is the final planned feature release of GBARunner 3 Celio.

- Added Download Play sender builders for ESP32-S2, ESP32-C3, ESP32-C5, and ESP32-C6. Each builder includes its board-specific sender source, sanitized linked firmware base, BIOS-free runner template, and local Windows builder. The builders require the user's own 16 KiB GBA BIOS and legally dumped USA DS Download Station Volume 1. No generated sender image or private input is distributed.
- Added ready-to-flash Celio relay images for those same four models. The tested C3 image uses the board's USB-to-serial UART port; the new S2, C5, and C6 images use native USB. The shared Arduino relay source and the original ESP32 / ESP-32S and ESP32-S3 relay images remain available.
- Fixed ESP32-C5 Download Play radio startup order and raw frame transmit profile. Fixed the ESP32-C6 raw frame transmit profile. These changes resolved the initial HaxxStation download stalls seen during testing. The C5 and C6 release builders generate the exact images used in the successful hardware tests.
- Kept the original ESP32 / ESP-32S and ESP32-S3 sender firmware bytes unchanged while giving their builders 1.3.0 package and output filenames. The existing runner, settings, and PC Bridge carry forward from the corrected 1.2.5 package.
- Updated the main guide, per-model sender and relay guides, build guide, and release layout for all six supported models.

The owner confirmed sender and relay hardware tests for all four added models and reports the current senders are reliable in use. Local builds of all six 1.3.0 sender builders reproduced their expected image hashes. The four new relay images match the hardware-tested local binaries byte for byte.

The release has one `GBARunner3.Celio1.3.0.zip`. Open `Download Play` for the matching sender builder ZIP or `Celio Relay` for the matching ready-to-flash relay image. Flash ESP32 images at address [`0x0` in the ESP Web Tool](https://esptool.spacehuhn.com/).

## 1.2.5 — December 2026

Major Download Play reliability hotfix for the original ESP32 / ESP-32S and ESP32-S3 sender builders. The updated 1.2.5 package also included the native USB PC Bridge handling and corrected runner and sender credits. See the [1.2.5 release](https://github.com/ColtinDS/GBARunner-3-Celio/releases/tag/v1.2.5) for its full notes.
