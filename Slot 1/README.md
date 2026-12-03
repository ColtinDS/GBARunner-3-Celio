# Slot 1 setup

Use this runner to play a game file from the R4 microSD card.

1. Copy `GBARunner 3 Celio 1.0.0 Slot 1.nds` to the first level of the R4 microSD card, next to the R4's existing files.
2. Copy your game file beside it and name it `rom.gba`. To continue an existing game, copy that game's matching save beside it as `rom.sav`. The runner creates a save file for a fresh game.
3. Supply your own 16 KiB GBA BIOS dump from your hardware and put it in the card's `_gba` folder as `bios.bin`.

If the card shows up as `F:` in Windows, it should look like this. The drive letter may be different on your PC.

```text
F:\
  GBARunner 3 Celio 1.0.0 Slot 1.nds
  rom.gba
  rom.sav                 (if you have an existing save)
  _gba\
    bios.bin
    configs\
      BPEE00.json         (English Emerald rev 0 only)
```

Keep separate copies of each game's save when switching games. If you are playing English Emerald rev 0, copy the included `BPEE00.json` as shown above. Then return to the [shared setup guide](../README.md#2-flash-the-esp32-s3) to connect to Celio.
