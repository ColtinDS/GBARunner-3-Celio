#!/usr/bin/env bash
# Builds the three GBARunner3 runners with devkitARM. Called by build.py; on
# Windows it runs in devkitPro's MSYS2 bash.
#
#   build_runners.sh OUTPUT_DIR all|sender
#
# The output directory holds the generated game settings headers. The
# Download Play template contains a reserved 16 KiB slot for the user's BIOS.
# The all mode also builds the standalone Slot-1 and Slot-2 runners.
set -euo pipefail

root="$(cd "$(dirname "$0")/.." && pwd)"
out="${1:?Pass the output directory}"
mode="${2:?Pass all or sender}"
[[ "$mode" == all || "$mode" == sender ]] || { echo "Expected all or sender" >&2; exit 2; }

required=("runner/libnds-1.8.3/Makefile" "runner/Celio/code/bootstrap/Makefile")
if [[ "$mode" == all ]]; then
    required+=("runner/Slot1/code/bootstrap/Makefile" "runner/Slot2/code/bootstrap/Makefile")
fi
for path in "${required[@]}"; do
    [[ -e "$root/$path" ]] || { echo "Download Play source snapshot is incomplete: missing $path" >&2; exit 2; }
done

export DEVKITPRO="${DEVKITPRO:-/opt/devkitpro}"
export DEVKITARM="${DEVKITARM:-$DEVKITPRO/devkitARM}"
export PATH="$DEVKITARM/bin:$DEVKITPRO/tools/bin:$PATH"
[[ -f "$DEVKITARM/ds_rules" ]] || { echo "devkitARM not found in $DEVKITARM" >&2; exit 2; }

[[ "$out" != *" "* ]] || { echo "The output path cannot contain spaces" >&2; exit 2; }
mkdir -p "$out"
# Build in a scratch copy, so the source tree stays clean.
scratch="$(mktemp -d "$out/build-XXXXXX")"
trap 'rm -rf "$scratch"' EXIT
mkdir "$scratch/tmp"
export TMPDIR="$scratch/tmp" TMP="$scratch/tmp" TEMP="$scratch/tmp"
cp -R "$root/runner/libnds-1.8.3" "$scratch/libnds"
jobs="${JOBS:-4}"
if [[ ! -f "$scratch/libnds/lib/libnds7.a" || ! -f "$scratch/libnds/lib/libnds9.a" ||
      ! -f "$scratch/libnds/include/nds/libversion.h" ]]; then
    make -C "$scratch/libnds" -j"$jobs" include/nds/libversion.h release
fi

build_runner() {
    local source="$1" name="$2" download_play="${3:-0}" defines="${4:-}"
    cp -R "$root/runner/$source" "$scratch/$name"
    local code="$scratch/$name/code"
    local libtwl="$code/libs/libtwl"
    if [[ ! -f "$libtwl/libtwl7/lib/libtwl7.a" || ! -f "$libtwl/libtwl9/lib/libtwl9.a" ]]; then
        make -C "$libtwl" -j"$jobs" "LIBNDS=$scratch/libnds"
    fi
    local args=(-C "$code/bootstrap" -j"$jobs" _EXTRADEFS= "LIBNDS=$scratch/libnds")
    if [[ "$source" != Slot1 ]]; then
        cp "$out/$source-EmbeddedGameSettings.h" "$code/core/arm9/source/EmbeddedGameSettings.h"
    fi
    if [[ "$download_play" == 1 ]]; then
        args+=(GBAR3_DOWNLOAD_PLAY=1)
    fi
    make "${args[@]}" ${defines:+"CPPFLAGS=$defines"} checkcorearm9
    make "${args[@]}" ${defines:+"CPPFLAGS=$defines"} checkarm7
    make "${args[@]}" 'LD=arm-none-eabi-g++ -Wl,-u,_dldi_start' checkarm9
    ndstool -c "$out/$name.nds" -7 "$code/core/arm7/GBARunner3.elf" \
        -9 "$code/bootstrap/arm9/GBARunner3.elf" \
        -b "$scratch/libnds/icon.bmp" "GBARunner3 ${name%-template};DSGBALink;Celio link"
    echo "Built $name.nds"
}

if [[ "$mode" == all ]]; then
    build_runner Slot1 GBARunner3-Celio-Slot1
    build_runner Slot2 GBARunner3-Celio-Slot2
fi
build_runner Celio GBARunner3-Celio-DownloadPlay-template 1 -DGBAR3_S3_WIFI_TEST
