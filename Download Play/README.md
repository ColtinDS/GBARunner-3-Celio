# Optional DS Download Play Creator

This folder contains the source and Windows builder for two **optional** DS Download Play senders. The standard 1.2.1 runner, PC Bridge, ESP32-S3 relay firmware, and game settings in the 1.2.2 release are separate.

The builder creates:

- `out/GBARunner3-Celio-Sender.nds` for a second DS with a flashcart.
- `out/DSGBALink-Sender-ESP32-S3.bin` for an ESP32-S3 Download Play host.

Neither sender is included prebuilt.

## Prerequisites

- Install devkitPro with the Nintendo DS development tools. The Windows builder looks for it at `C:\devkitPro`. [devkitPro Windows installer](https://github.com/devkitPro/installer/releases)
- The creator needs your own 16 KiB GBA BIOS and legally dumped **DS Download Station Volume 1 (USA)**. Keep those two inputs on your PC; the release does not include them. The included ESP32-S3 firmware base has its embedded assets removed, so it contains neither input.

## Build on Windows

1. Extract the full release ZIP. Keep the `Download Play` folder together.
2. Double-click `Build-Windows.cmd` and choose your BIOS and Download Station files.
3. Leave **Both senders** selected, or choose **Flashcart sender only**, then click **Build**.
4. Find the result in `Download Play/out`.

The builder uses Python and the existing `C:\devkitPro` installation. It compiles the runner locally, fills its BIOS slot, and creates the flashcart sender from your Download Station dump. The ESP32-S3 option fills the empty asset block in the included firmware base and checks the resulting image checksum and hash. It does not need ESP-IDF. On first use, the HaxxStation patcher retrieves a pinned copy of Gericom's published source and checks its SHA-1 before using it; the build itself stays on your PC.

If you prefer the command line, run `create_senders.py --bios PATH --station PATH --target both` from this folder. Use `--target nds` for the flashcart sender alone.

## Test status

Both senders built from a clean local copy, and the ESP32-S3 image passed structural validation. The user confirmed that an earlier candidate from this source appeared in DS Download Play. Newly generated outputs have not been hardware tested. Download Play transfer, runner boot, and save behavior remain unverified. The runner source starts from an earlier 1.2.0 baseline and is not proven to reproduce the published 1.2.1 runner.

Generated sender files contain or derive from your BIOS and Download Station dump. Keep `out` private. See [BUILD.md](BUILD.md) for the source layout and build details.

## Credits

- **Gericom** created GBARunner3 and HaxxStation, used by the Download Play sender.
- **shutterbug2000** and **Apache Thunder** contributed to HaxxStation.
- **Shinygati** developed the ESP32 sender firmware used as the base for the 1.2.2 Download Play work.

See the [main credits](../README.md#credits) for the rest of the project.
