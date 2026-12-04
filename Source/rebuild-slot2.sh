#!/usr/bin/env bash
set -euo pipefail

source_dir="$(cd "$(dirname "$0")" && pwd)"
out="${1:?Pass an absolute MSYS2 build path, for example /c/nds-build}"
case "$out" in
    /*) ;;
    *) echo "Pass an absolute MSYS2 build path, for example /c/nds-build"; exit 2 ;;
esac

mkdir -p "$out"
out="$(cd "$out" && pwd)"
if [[ "$out" =~ [[:space:]] ]]; then
    echo "The build output path needs to be free of spaces."
    exit 2
fi

export DEVKITPRO="${DEVKITPRO:-/c/devkitPro}"
export DEVKITARM="${DEVKITARM:-$DEVKITPRO/devkitARM}"
export PATH="$DEVKITARM/bin:$DEVKITPRO/tools/bin:$PATH"
if [[ ! -f "$DEVKITARM/ds_rules" ]]; then
    echo "Set DEVKITPRO and DEVKITARM to your installed Windows devkitPro paths."
    exit 2
fi

# Stage everything under the build directory so the handoff can live in a
# folder with spaces and the source snapshots stay clean.
scratch="$(mktemp -d "$out/celio-slot2-XXXXXX")"
echo "Build directory $scratch"
mkdir "$scratch/Slot2" "$scratch/libnds-1.8.3"
cp -R "$source_dir/Slot2/." "$scratch/Slot2"
cp -R "$source_dir/libnds-1.8.3/." "$scratch/libnds-1.8.3"
code="$scratch/Slot2/code"
legacy="$scratch/libnds-1.8.3"
jobs="${JOBS:-4}"
args=(-C "$code/bootstrap" -j"$jobs" _EXTRADEFS= "LIBNDS=$legacy")

make "${args[@]}" CPPFLAGS=-DGBAR3_S3_WIFI_TEST checkcorearm9
make "${args[@]}" CPPFLAGS=-DGBAR3_S3_WIFI_TEST checkarm7
make "${args[@]}" 'LD=arm-none-eabi-g++ -Wl,-u,_dldi_start' checkarm9

nds="$scratch/GBARunner 3 Celio 1.1.0 Slot 2.nds"
ndstool -c "$nds" -7 "$code/core/arm7/GBARunner3.elf" \
    -9 "$code/bootstrap/arm9/GBARunner3.elf" \
    -b "$legacy/icon.bmp" "Celio Multi Slot 2;Celio Test;http://devkitpro.org"
sha256sum "$nds"

