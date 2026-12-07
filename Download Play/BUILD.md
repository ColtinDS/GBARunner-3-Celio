# Download Play source inventory

The supplied folder contains these ten files:

- .gitignore
- Build-Windows.cmd
- build.py
- build_gui.py
- Tools/build_runners.sh
- Tools/make_game_settings.py
- runner/Celio/code/core/arm9/Makefile
- runner/Celio/code/core/arm9/source/Slot2Bios.s
- README.md
- BUILD.md

The supplied scripts refer to absent files, including most of the runner, local libnds, sender firmware source, Tools/make_embedded_settings.py, and Tools/make_sender.py. Build-Windows.cmd and build.py cannot create a sender from these files alone. No Download Play sender, runner, or ESP32 sender image was compiled for 1.2.2.

The packaged 1.2.1 runner and Celio components are unchanged. The repository's Source/Runner is a 1.2.0 baseline. See the [main guide](../README.md) and the [repository build notes](https://github.com/ColtinDS/GBARunner-3-Celio/blob/main/BUILD.md).
