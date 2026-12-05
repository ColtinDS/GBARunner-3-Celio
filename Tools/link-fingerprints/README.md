# Link-cable fingerprints

How the runner's link-hook fingerprints (`Rfu.cpp`, `kRsLink` / `kEmFrlgLink`) were made and checked.

1. Put your own ROM dumps in folders like `Ruby/ENG_1.2_Ruby.gba`, `FireRed/ENG_1.0_FireRed.gba`, `Emerald/ENG_1.0_Emerald.gba` (the scripts use English Ruby 1.2, German Ruby 1.1, English FireRed 1.0 and 1.1 and English Emerald as references; addresses come from pret's `symbols` branches).
2. Set `GBA_DUMPS` to that folder (or name it `dumps` next to these scripts).
3. `python3 link_scan.py` lists where each link function is in every ROM.
   `python3 derive.py` adds gLink, gWirelessCommType, Rfu_GetMultiplayerId and the LinkMain2 patch point (writes hooks.json).
   `python3 gen_sigs.py` builds the fingerprints and simulates the runner's search on every ROM; it must print `ALL ... ROMS: runner search matches the analysis`.

No ROM data is stored here or in the runner: only first words, sizes, masked ranges and hashes.
