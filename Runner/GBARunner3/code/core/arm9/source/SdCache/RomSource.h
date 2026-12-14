#pragma once
#include <stdbool.h>
#include "Fat/ff.h"

// RomSource: lets GBARunner3 fetch the GBA rom either from a file on the SD card
// (the normal behaviour) or straight from a real GBA cartridge in Slot-2
// (DS / DS Lite in DS mode only).
//
// In Slot-2 cart mode the ARM9 owns the Slot-2 bus, the cart rom is visible at
// 0x08000000-0x09FFFFFF and the cart save chip at 0x0A000000-0x0A00FFFF.

#define SLOT2_ROM_BASE      0x08000000u
#define SLOT2_SAVE_BASE     0x0A000000u

#ifdef __cplusplus
extern "C" {
#endif

// u32, not bool: globals live in VRAM, which ignores 8-bit writes
extern u32 gRomSourceIsCart;
extern u32 gRomSourceCartSize;

/// @brief Takes the Slot-2 bus for the ARM9, sets safe wait states and checks
///        whether a GBA cartridge with a valid header is inserted.
///        Must only be called in DS mode (there is no Slot-2 in DSi mode).
bool romsrc_detectSlot2Cart(void);

/// @brief Switches the rom source to the Slot-2 cartridge and detects its size.
void romsrc_useSlot2Cart(void);

static inline bool romsrc_isCart(void)
{
    return gRomSourceIsCart != 0;
}

/// @brief Copies bytes from the Slot-2 cartridge rom. Offset and size must be 4-aligned.
void romsrc_readCart(u32 offset, void* dst, u32 size);

// File-like helpers used by the save tag scanner and save patchers, so they work
// the same whether the rom comes from a file or from the cartridge.
u32 romsrc_getSize(FIL* romFile);
FRESULT romsrc_seek(FIL* romFile, u32 offset);
FRESULT romsrc_read(FIL* romFile, void* dst, u32 size, UINT* read);

#ifdef __cplusplus
}
#endif
