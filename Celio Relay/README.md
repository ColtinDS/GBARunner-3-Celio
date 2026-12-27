# Celio relay firmware

Choose the folder for your ESP32 model. Flash its firmware with the [ESP Web Tool](https://esptool.spacehuhn.com/) at address `0x0`.

| Model | Firmware |
| --- | --- |
| ESP32-S3 | [CELIO RELAY NDS 1.2.1 ESP32-S3.bin](ESP32-S3/CELIO%20RELAY%20NDS%201.2.1%20ESP32-S3.bin) |
| Original ESP32 / NodeMCU ESP-32S | [CELIO RELAY NDS 1.2.1 ESP-32S.bin](ESP-32S/CELIO%20RELAY%20NDS%201.2.1%20ESP-32S.bin) |
| ESP32-S2, native USB | [Celio-Relay-ESP32S2-USB-1.3.0.bin](ESP32-S2/Celio-Relay-ESP32S2-USB-1.3.0.bin) |
| ESP32-C3, USB-to-serial UART | [Celio-Relay-ESP32C3-UART-1.3.0.bin](ESP32-C3/Celio-Relay-ESP32C3-UART-1.3.0.bin) |
| ESP32-C5, native USB | [Celio-Relay-ESP32C5-USB-1.3.0.bin](ESP32-C5/Celio-Relay-ESP32C5-USB-1.3.0.bin) |
| ESP32-C6, native USB | [Celio-Relay-ESP32C6-USB-1.3.0.bin](ESP32-C6/Celio-Relay-ESP32C6-USB-1.3.0.bin) |

All six board models' Celio relays have been tested on real hardware. The ESP-32S and tested ESP32-C3 images use a USB-to-serial connection at 115200 baud. Use the native USB COM port for the new S2, C5, and C6 images.

The relay source is the [CelioRelay Arduino sketch](https://github.com/ColtinDS/GBARunner-3-Celio/blob/v1.3.0/Celio%20Relay/CelioRelay/CelioRelay.ino), with its protocol definitions in [RubyWire.h](https://github.com/ColtinDS/GBARunner-3-Celio/blob/v1.3.0/Celio%20Relay/CelioRelay/RubyWire.h). The 1.3.0 release carries forward the existing ESP32-S3 and original ESP32 images and adds the four tested images above. See the [build guide](https://github.com/ColtinDS/GBARunner-3-Celio/blob/v1.3.0/BUILD.md) for local developer build commands.

## Flash the relay

1. Close the PC Bridge and any serial monitor. Connect your board to the PC with a USB data cable.
2. Open [Spacehuhn ESP Web Tool](https://esptool.spacehuhn.com/) in desktop Chrome or Edge and connect to the board's COM port.
3. Select the `.bin` from the folder for your board, enter `0x0` as the flash address, and click **Program**.
4. Close the flasher tab and reset the board if it does not restart on its own. Then open the [PC Bridge](../PC%20Bridge/README.md).

The [Download Play sender](../Download%20Play/README.md) is separate firmware. Use a second board or reflash one board when switching modes.
