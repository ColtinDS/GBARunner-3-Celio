# DSGBALink ESP32-S3 sender

ESP32-S3 firmware that acts as a Nintendo DS Download Play host. It sends a
HaxxStation (DS Download Station) client to a DS over the air, then the
Download Station menu, then the GBARunner3 build chosen from that menu. No
second DS or flashcart is needed on the sending side.

## How it works

The sender runs in two stages, the same way a real DS Download Station does.

1. **Download Play boot.** The ESP32 advertises the client in DS beacons,
   accepts the DS's association and runs the multiboot exchange: user name,
   RSA signature block, then the client's ARM9/ARM7 binaries in 504-byte
   blocks. The DS reboots into the client.
2. **Download Station.** The client reconnects and asks for `demomenu`. The
   sender sends the menu, the user picks the game (`rom0000d`), and the
   sender sends GBARunner3. The DS then boots it.

Frames go out raw with `esp_wifi_80211_tx` on channel 7 at 2 Mbps (802.11b).
The DS multiplayer protocol (MP CMD, reply and ACK frames) is implemented in
`main/download_play.c`. The menu and game transfers are paced like FIX94's
Wii DS ROM Sender: a send only counts once the DS has replied to it, and
unanswered sends repeat.

## Building and flashing

The release's `Build-Windows.cmd` makes a temporary sender `.nds`, packs the files this
firmware serves, and places them in the included sanitized ESP32-S3 sender image.
Only the finished `.bin` is saved in `out`. This local builder does not
compile the firmware source. Building this source independently requires
ESP-IDF **5.5.6**; the driver patch below targets that release's libraries.

To flash the merged `.bin` made by the Windows builder, open the [ESP Web Tool](https://esptool.spacehuhn.com/), select the board's serial port and the file, set address `0x0`, and click **Program**.

`main/assets.bin` holds Nintendo and GBARunner3 binaries, so `.gitignore`
keeps it out of the repository. The included firmware base has its embedded
asset payload cleared and contains no BIOS or Download Station dump.

## Using it

1. Power the ESP32-S3.
2. On the DS, open **DS Download Play** and pick **HaxxStation**.
3. When the Download Station menu opens, pick the GBARunner3 entry and
   confirm the download.

Restart the ESP32-S3 sender between Download Play attempts, whether the
previous attempt succeeded or failed. In 1.2.4, it may take several attempts
for GBARunner3 to launch. Restart the sender before each retry; reliability
is still being fine-tuned for future hotfixes.

With ESP-IDF 5.5.6 installed, run `idf.py -p COM8 monitor` from this firmware
project folder to view the log (replace `COM8` with your board's port). It
prints one status line per state change and every 2 s. The states
are: `waiting`, `username`, `signature`, `signature-wait`,
`client-download`, `client-boot`, `menu-request`, `menu-length`,
`menu-data`, `selection`, `game-length`, `game-data` and `complete`.

To log the DS's replies during the Download Station stage, build with
`DLP_TRACE_REPLIES` set to 1 in `main/download_play.c`.

## Driver patch

At configure time, `prepare_driver.py` copies ESP-IDF's `esp_wifi` component
into the build folder. It then uses `weaken_validator.py` to make two symbols
in the copied libraries weak, so this firmware can replace them:

- `ieee80211_raw_frame_sanity_check` (libnet80211). The stock check rejects
  the DS MP frame types. The replacement in `main.c` allows only beacons, MP
  CMD frames and MP ACK frames sent from this host.
- `mac_tx_set_duration` (libpp), renamed to `dlp_tx_set_duration`. It
  requests the 512 µs Duration a DS host puts in MP CMD frames. The radio
  still sends 0 for these multicast frames, and the DS accepts that.

Your ESP-IDF install is not modified.

## Files

| File | Purpose |
| --- | --- |
| `main/main.c` | Wi-Fi setup, raw frame TX/RX, MP ACK, main loop |
| `main/download_play.c/.h` | Download Play and Download Station protocol |
| `prepare_assets.py` | Builds `main/assets.bin` from a sender `.nds` |
| `prepare_driver.py`, `weaken_validator.py` | Build-time driver patch |
| `partitions.csv`, `sdkconfig.defaults` | Flash layout and ESP-IDF settings |

## Credits

- FIX94, Wii DS ROM Sender (MIT, see `LICENSE-FIX94.txt`): Download
  Station message layout and pacing.
- HaxxStation by Gericom, shutterbug2000 and Apache Thunder.
- GBATEK and melonDS: DS wireless and multiplayer frame formats.
- GBARunner3 by Gericom and contributors.

## License

MIT, see `LICENSE`. The Download Station message layout follows FIX94's
MIT-licensed Wii DS ROM Sender, whose notice is kept in `LICENSE-FIX94.txt`.
The generated `main/assets.bin` is not covered: it contains Nintendo's
Download Station client and a GBARunner3 build under their own terms.
