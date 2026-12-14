# ESP32-S3 sender source

`main/main.c` handles radio setup, raw TX/RX and TX completion. `main/download_play.c/.h` implement the DS Download Play and HaxxStation menu/game transfers, including reply matching and station backpressure. `prepare_driver.py` adapts the ESP-IDF 5.5.6 Wi-Fi driver for DS frame types. The S3-only duration override is conditional and is not linked for the original ESP32.

The public package omits `main/assets.bin` because it would contain the user's GBA BIOS and Download Station payload. The root `build_bin.py` creates a flashable firmware from the user's local inputs without a C compilation. See the root README for the optional full source-build procedure and licensing notes.
