# Download Play source inventory

The user-supplied ZIP contributes these ten source and build files to `Download Play/`:

- `.gitignore`
- `Build-Windows.cmd`
- `build.py`
- `build_gui.py`
- `Tools/build_runners.sh`
- `Tools/make_game_settings.py`
- `runner/Celio/code/core/arm9/Makefile`
- `runner/Celio/code/core/arm9/source/Slot2Bios.s`
- `README.md`
- `BUILD.md`

The two Markdown files were rewritten to describe the supplied source accurately. Four supplied build files (`build.py`, `build_gui.py`, `Tools/build_runners.sh`, and `Tools/make_game_settings.py`) now check for missing source before building. The remaining four supplied files retain their original bytes. Several required paths are absent, so this is **not a reproducible Download Play build**. No sender, Download Play runner, or ESP32 firmware was compiled from these files for 1.2.2.

The standard runner source remains in the repository's `Source/Runner`; its existing rebuild instructions are in the [repository build notes](https://github.com/ColtinDS/GBARunner-3-Celio/blob/main/BUILD.md). That source builds an earlier 1.2.0 baseline and is not a source match for the published 1.2.1 binary. The main release package keeps that published binary unchanged.
