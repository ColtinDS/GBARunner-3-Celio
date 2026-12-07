# DSGBALink

Play the Game Boy Advance Pokémon games on a Nintendo DS and link with other
players online through [Celio](https://celio-server.up.railway.app) (the room
service of GB-Link), with no link cable and no ROM patches.

- **GBARunner3 runners** for Slot-1 flashcarts, Slot-2 carts and DS Download
  Play, with an emulated GBA link port. The game runs its own, unmodified link
  code, so any game or ROM hack that keeps the standard Gen 3 link protocol
  works (Ruby, Sapphire, Emerald, FireRed, LeafGreen).
- **ESP32-S3 sender firmware**: sends the runner to a DS over DS Download Play,
  so a DS with only a GBA cartridge can play (no flashcart needed).
- **ESP32-S3 relay firmware**: a Wi-Fi access point for the DS that passes the
  link traffic to the PC over USB.
- **Web bridge**: a web page (Chrome or Edge) that joins a Celio room and
  carries the link between the relay and Celio. Nothing to install.

```
GBA game ─ emulated link port ─ DS Wi-Fi ─ ESP32-S3 relay ─ USB ─ bridge page ─ Celio ─ partner
```

## What you need

- A Nintendo DS or DS Lite (the link uses the DS's own Wi-Fi mode, so a DSi
  or 3DS runs the games but cannot link).
- An ESP32-S3 board (4 MB flash or more).
- Your own **GBA BIOS** dump, SHA-1 `300c20df6731a33952ded8c436f7f186d25d3492`.
- Your own dump of **DS Download Station - Volume 1**, either USA (SHA-1
  `f18b55f3e1259c03e10d0ecb549693b42905ceb5`) or EUR (SHA-1
  `b734ae62dccfbf61dc98fa4793239419fada57f7`). Only needed for Download Play.

Both sender formats require these two files. The patcher checks their SHA-1
hashes before building and processes both files locally.

## Building

### Windows

Double-click **Build-Windows.cmd** and select your GBA BIOS and DS Download
Station dump. Choose the **GBARunner 3 flashcart sender (.nds)** or
**ESP32-S3 sender (.bin)** and click **Build**. Choose **All senders, standalone
runners and relay** to build the full set. The patcher shows the expected and
actual SHA-1 for each input.

Without the bundled folders, install [devkitPro](https://devkitpro.org) to
`C:\devkitPro` and install Python 3.10 or newer. For ESP32-S3 output, install
ESP-IDF 5.5.6 with esp-clang to `C:\Espressif`. Then run `Build-Windows.cmd` or:

```
python build.py --bios C:\path\to\gba_bios.bin --station "C:\path\to\Download Station.nds"
```

### Linux

1. Install devkitPro with devkitARM (`sudo dkp-pacman -S nds-dev`). The build
   looks in `$DEVKITPRO`, default `/opt/devkitpro`.
2. Install [ESP-IDF 5.5.6](https://docs.espressif.com/projects/esp-idf/en/v5.5.6/esp32s3/get-started/linux-macos-setup.html)
   and its clang toolchain (`$IDF_PATH/tools/idf_tools.py install esp-clang`),
   then open an ESP-IDF shell: `. $IDF_PATH/export.sh`.
3. Build:

   ```
   python3 build.py --bios ~/gba_bios.bin --station ~/download_station.nds
   ```

   `python3 build_gui.py` opens the same build window as on Windows.

`--target nds` builds only the flashcart sender and needs only devkitPro.
`--target esp32` builds only the ESP32-S3 sender and also requires ESP-IDF.
The default CLI build makes all outputs. `--skip-firmware` builds all the
`.nds` outputs. Sender filenames include `-EUR` when you supply the EUR dump.

### Download Play runner

The ESP32-S3 sender and the flashcart sender deliver **GBARunner 3 Celio**
(`runner/Celio`, from GBARunner-3-Celio) with your GBA BIOS and every game
config built in, since a DS that downloads it has no SD card. It boots the
Slot-2 cartridge and saves to it. Press **L + R + SELECT** in game to switch
Wi-Fi on (the power LED blinks) and off. It links through the **GBARunner 3
Celio ESP32 relay firmware and PC Bridge**. The patcher regenerates the
built-in table from `runner/Celio/configs` each time and fills the compiled
runner's BIOS slot with the verified dump.

### Output (`out` folder)

| File | What it is |
| --- | --- |
| `GBARunner3-Celio-Slot1.nds` | Runner for Slot-1 flashcarts (games and saves on the SD card) |
| `GBARunner3-Celio-Slot2.nds` | Runner for Slot-2 carts |
| `GBARunner3-Celio-Sender.nds` | Download Play sender for a second DS with a flashcart |
| `GBARunner3-Celio-Sender-EUR.nds` | Same sender made from the EUR Download Station dump |
| `esp32-s3/DSGBALink-Sender.bin` | ESP32-S3 Download Play sender firmware |
| `esp32-s3/DSGBALink-Sender-EUR.bin` | ESP32-S3 Download Play sender firmware built from the EUR dump |
| `esp32-s3/DSGBALink-Relay.bin` | ESP32-S3 link relay firmware |

The sender images in `out/` contain data from your BIOS and Download Station
dumps. Keep these images for local use. Export the committed source with
`git archive --format=zip -o GBLink-DS-LinkCable-Emu-source.zip HEAD` so local
dumps, build folders and sender images stay out of the distribution.

## Flashing the ESP32-S3

```
python flash.py sender --port COM8
python flash.py sender-eur --port COM8
python flash.py relay  --port COM8
```

Use your board's port (`/dev/ttyACM0` or similar on Linux). `flash.py` uses
the bundled ESP-IDF Python on Windows, or `pip install esptool pyserial` elsewhere.
One board holds one firmware at a time.

## Playing with Download Play

For a flashcart sender, run `GBARunner3-Celio-Sender.nds` (USA) or
`GBARunner3-Celio-Sender-EUR.nds` (EUR) on a second DS, then continue at step 2.

1. Flash the **sender** firmware that matches the USA or EUR dump used for the
   build, then power the board.
2. On the DS, with your GBA cartridge in Slot-2, open **DS Download Play** and
   pick **HaxxStation**.
3. In the Download Station menu, pick GBARunner3 and confirm. The game starts.

Saving never freezes the game: the save goes to RAM first and reaches the
cartridge right after, while the game keeps running. Wait until the
cartridge's light stops before you switch the DS off.

To link afterwards, flash the **relay** firmware (or use a second board).

## Linking through Celio

The DS links through this chain:

```
DS (GBA game) ─Wi-Fi─▶ ESP32-S3 relay ─USB─▶ bridge page in your browser ─internet─▶ Celio ─▶ partner
```

The bridge is a web page (`bridge/index.html`) that talks to the relay with the
browser's Web Serial support, so it needs **Chrome or Edge** on Windows, Linux
or macOS, and nothing to install.

1. Flash the **relay** firmware and plug the board into the PC.
2. Open `bridge/index.html` in Chrome or Edge (double-click it, or drag it into
   the browser).
3. Click **Connect relay** and pick the board's port.
4. Click **Create room** and send the code to your partner, or type their code
   and click **Join room**. Your partner can use their own DSGBALink setup or a
   GB-Link on Celio's site.
5. Start the game on the DS. The DS connects to the relay by itself, and the
   page asks **A DS wants to connect**: click **Allow** (or **Reject**).
6. Go to a Pokémon Center's link room as usual. The link starts by itself.
   After a battle or trade you can link again in the same room.

Keep the page open while you play. A rejected DS stays off until its game is
restarted. If the DS loses the relay (for example when the relay restarts as
the page connects to it), it joins again within about 10 seconds and the page
asks again.

On Linux, if the port does not appear, add yourself to the serial group
(`sudo usermod -aG dialout $USER`, then log in again).

## Repository layout

| Folder | Contents |
| --- | --- |
| `runner/Slot1`, `runner/Slot2` | GBARunner3 with the link port (see below); `Slot2/configs` holds the per-game settings |
| `runner/libnds-1.8.3` | The libnds release the runners build against |
| `firmware/sender` | ESP32-S3 DS Download Play sender (ESP-IDF) |
| `firmware/relay` | ESP32-S3 link relay (ESP-IDF) |
| `bridge` | The bridge page: `index.html` (the page), `bridge.js` (all of its logic), `socket.io.min.js` (Socket.IO client) |
| `tools` | `make_sender.py` (the HaxxStation patcher), `make_game_settings.py`, `build_runners.sh`, `bundle_windows_tools.py` |
| `tests` | Offline tests (see below) |

The link code in the runners (identical in Slot1 and Slot2):

| File (under `code/core`) | Role |
| --- | --- |
| `arm9/source/Peripherals/SioLink.cpp` | The emulated link port and the GB-Link adapter that answers the game |
| `arm9/source/Peripherals/SioLinkVBlank.s` | Runs the link port's per-frame work from the VBlank interrupt |
| `arm9/source/Peripherals/Sio.s` | Sends the game's SIOCNT and SIOMLT_SEND writes to `SioLink.cpp` |
| `arm7/source/Wireless/LinkRadio.cpp` | Joins the relay, asks to connect, carries link packets |
| `arm7/source/Wireless/LinkWifi.c` | Minimal DS Wi-Fi driver (raw 802.11 frames) |
| `common/LinkMailbox.h` | Memory the ARM9 and ARM7 share for the link |
| `common/LinkWire.h` | The 32-byte packet between the DS and the bridge (also in `firmware/relay`) |

Slot-2 builds save to a RAM copy of the cartridge's flash and write it to the
cartridge in the background, a little each frame and never during a link
(`arm9/source/Save/SaveFlash.cpp`). A flash write would otherwise freeze the
game for a moment and break a link.

## Tests

```
node tests/test_bridge.js       # the bridge: link sessions with packet loss, Allow / Reject (needs Node.js)
python tests/test_sio_link.py   # the link port against a model of the games' link code (needs g++ or clang++)
```

## Licenses

DSGBALink's own code is MIT licensed (see `LICENSE`). Parts come from other
projects under their own terms, and some have no license. See
[THIRD_PARTY.md](THIRD_PARTY.md) before you redistribute.
