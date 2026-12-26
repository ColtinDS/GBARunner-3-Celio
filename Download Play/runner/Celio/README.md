# Runner source

This folder contains runner source retained for inspection. The Windows Download Play builder uses its included runner template and does not compile this folder. See the [Download Play source layout](../../BUILD.md) for the files used by the builder.

## Credits

- **Gericom** created GBARunner3, the foundation of this runner. [GBARunner3](https://github.com/Gericom/GBARunner3)
- **Wokann** developed the Slot-2 save integration, cartridge game-code matching, and physical cartridge RTC passthrough with ROM-cache mirroring used here. [Slot-2 Save source](https://github.com/Wokann/GBARunner3/tree/cache-hicode/slot2save)
- **chr5122** contributed the G1S PCM DMA wrap, HBlank timing correction, and local RFU/LinkWifi transport work carried into this source. [Slot-2 Online](https://github.com/chr5122/GBARunner3-Slot2-Online) · [review branch](https://github.com/chr5122/GBARunner3/tree/review/slot2save-local-rfu)
