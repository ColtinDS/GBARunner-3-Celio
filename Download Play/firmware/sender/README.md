# ESP32-S3 sender source

`main/main.c` handles radio setup, raw TX/RX and TX completion. `main/download_play.c/.h` implement the DS Download Play and HaxxStation menu/game transfers, including reply matching and station backpressure. `prepare_driver.py` adapts the ESP-IDF 5.5.6 Wi-Fi driver for DS frame types. The S3-only duration override is conditional and is not linked for the original ESP32.

The public package omits `main/assets.bin` because it would contain the user's GBA BIOS and Download Station payload. The root `build_bin.py` creates a flashable firmware from the user's local inputs without a C compilation. For a full source build, extract the [ESP32-S3 builder](../../ESP-32S3/ESP-32S3%201.2.5%20Builder.zip) and follow its README. That ZIP includes the build script. See the [sender license](LICENSE) and [FIX94 notice](LICENSE-FIX94.txt).
