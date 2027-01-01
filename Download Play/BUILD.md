# Download Play builder source

The 1.4.0 release reuses all six [1.3.0 model ZIPs](README.md) unchanged. These are the standalone Windows builders. They include the current sender C source, sanitized linked firmware base, BIOS-free runner template, and local Python builder. Extract the ZIP for your board and double-click `Build with my files.cmd`. The output is a board-specific `.bin` for flash address `0x0`.

**Protect your original files.** Save the sender under a new filename in a separate folder. If Windows asks to replace a file, cancel and pick a new name. Selecting your BIOS or Station dump as the output can overwrite it. The command-line options `--output` and `--assets-output` must each point to a separate new file.

The repository's `Download Play` root also runs the ESP32-S3 1.3.0 builder through `Build-Windows.cmd` or `Build with my files.cmd`. Its active path is `build_gui.py` → `build_bin.py` → `Tools/make_sender.py`. The inputs are the user's 16 KiB GBA BIOS and USA DS Download Station Volume 1 dump. `runner/game-template.nds` has an empty BIOS slot; `firmware/base/sanitized-base.bin` has an empty Download Play asset slot. The builder checks the resulting image against the verified image hash before saving it.

`firmware/sender/main` contains the tested ESP32-S3 radio and protocol source. The older `build.py`, `create_senders.py`, `runner/template`, and `firmware/base/Sanitized-DSGBALink-Sender-Base.bin` remain as historical creator sources; use the active path above or the model ZIPs for the 1.3.0 sender. A full C source build requires a local ESP-IDF 5.5.6 installation and private assets generated from the user's inputs. The S2, C3, C5, and C6 radio source is inside their own model ZIPs; the C5 and C6 ZIPs include the hardware-tested radio fixes.

## Optional ESP-IDF build

The standard Windows builder fills the linked firmware base. It does not need ESP-IDF. To compile C from a model ZIP, extract it in a separate folder and follow its README.

The Windows scripts first check `DSGBALINK_TOOLCHAINS`, then the `toolchains` folder beside `local_idf.py`. Set this variable to the parent of both `esp-idf-v5.5.6` and `idf-tools`. For example, in the PowerShell window used for the build, run `$env:DSGBALINK_TOOLCHAINS = 'C:\esp\toolchains'`. The expected layout is

```text
esp-idf-v5.5.6/tools/idf.py
idf-tools/python_env/idf5.5_py3.11_env/Scripts/python.exe
idf-tools/tools/cmake/3.30.2/bin/
idf-tools/tools/ninja/1.12.1/
idf-tools/tools/{arch}/{version}/{arch}/bin/
```

Use `xtensa-esp-elf` for `{arch}` on the original ESP32, S2 and S3. Use `riscv32-esp-elf` on C3, C5 and C6. Replace `{version}` with the installed toolchain version. Check `local_idf.py` if your installation uses other directory names.

In the S2, C3, C5 and C6 folders, `build_firmware.py` uses the same `out` filename as the standard command-line builder. Use a fresh folder or give the first output a different name using `--output`. The original ESP32 source build writes `DSGBALink-Sender-ESP-32S-1.3.0-Test.bin` and the S3 source build writes `DSGBALink-Sender-ESP32-S3-source-rebuild.bin`. Fresh compiler output can differ from the linked base.

## Private inputs

The builder ZIPs and repository do not contain a GBA BIOS, Download Station dump, or generated sender. On first use, the pinned HaxxStation source is downloaded and verified by SHA-1 if it is not already cached locally. No input is uploaded.
