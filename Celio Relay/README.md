# Celio relay firmware

Choose the folder for your ESP32 model. Both files are merged firmware images to flash at `0x0`.

| Model | Firmware |
| --- | --- |
| ESP32-S3 | [CELIO RELAY NDS 1.2.1 ESP32-S3.bin](ESP32-S3/CELIO%20RELAY%20NDS%201.2.1%20ESP32-S3.bin) |
| Original ESP32 / NodeMCU ESP-32S | [CELIO RELAY NDS 1.2.1 ESP-32S.bin](ESP-32S/CELIO%20RELAY%20NDS%201.2.1%20ESP-32S.bin) |

The ESP32-S3 image is unchanged from 1.2.1. The ESP-32S image uses the board's USB-to-serial connection at 115200 baud. Penguin tested the ESP-32S Celio relay on real hardware and verified it worked.

See the [flashing guide](../ESP32/README.md) and [PC Bridge quick start](../PC%20Bridge/README.md). The [Download Play sender](../Download%20Play/README.md) is a separate firmware image.
