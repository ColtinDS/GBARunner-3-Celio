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

The two Markdown files were rewritten for this release to describe the source snapshot accurately. The other eight files retain the supplied content. Several paths required by the scripts are absent, so this is **not a reproducible Download Play build**. No sender, Download Play runner, or ESP32 firmware was compiled from these files for 1.2.2.

The standard runner source remains in `../Source/Runner`; its existing rebuild instructions are in the repository's [BUILD.md](../BUILD.md). The main release package keeps the published 1.2.1 runner binary unchanged.
