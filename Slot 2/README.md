# Slot 2 setup

Use this runner to play the GBA cartridge inserted into your DS Lite. The game loads and saves directly on that cartridge.

1. Copy `GBARunner 3 Celio 1.0.0 Slot 2.nds` to the first level of the R4 microSD card, next to the R4's existing files.
2. Supply your own 16 KiB GBA BIOS dump from your hardware and put it in the card's `_gba` folder as `bios.bin`.
3. Power off the DS Lite, insert the GBA cartridge into Slot 2, and turn the DS Lite on. Choose the Slot 2 runner in the R4 menu. If your cartridge has a saved game, check it with **Continue**.

If the card shows up as `F:` in Windows, it should look like this. The drive letter may be different on your PC.

```text
F:\
  GBARunner 3 Celio 1.0.0 Slot 2.nds
  _gba\
    bios.bin
    configs\
      BPEE00.json         (English Emerald rev 0 only)
```

The cartridge supplies both the game and the save. If you are playing English Emerald rev 0, copy the included `BPEE00.json` as shown above. Then return to the [shared setup guide](../README.md#2-flash-the-esp32-s3) to connect to Celio.
