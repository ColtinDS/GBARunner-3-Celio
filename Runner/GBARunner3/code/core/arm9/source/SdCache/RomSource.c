#include "common.h"
#include <string.h>
#include <libtwl/mem/memExtern.h>
#include "RomSource.h"

// NOTE: GBARunner3 keeps .bss in VRAM, which ignores 8-bit writes, so flags here are u32.
u32 gRomSourceIsCart = false;
u32 gRomSourceCartSize = 0;

static u32 sCartFilePosition;

static bool isHeaderValid(void)
{
    // Read the ROM bus in words. Byte loads from the slot are unreliable.
    u32 words[0xC0 / sizeof(u32)];
    romsrc_readCart(0, words, sizeof(words));
    const u8* header = (const u8*)words;
    if (header[0xB2] != 0x96)
        return false;

    u8 checksum = 0;
    for (u32 i = 0xA0; i <= 0xBC; i++)
        checksum -= header[i];
    checksum -= 0x19;
    return checksum == header[0xBD];
}

bool romsrc_detectSlot2Cart(void)
{
    mem_setGbaCartridgeCpu(EXMEMCNT_SLOT2_CPU_ARM9);
    // Standard GBA cart timing (same as the GBA's default 4/2 waitstates):
    // ROM: 10 cycles first access, 6 cycles sequential. SRAM/Flash: 18 cycles. PHI off.
    mem_setGbaCartridgeRomWaits(EXMEMCNT_SLOT2_ROM_WAIT1_10, EXMEMCNT_SLOT2_ROM_WAIT2_6);
    mem_setGbaCartridgeRamWait(EXMEMCNT_SLOT2_RAM_WAIT_18);
    mem_setGbaCartridgePhi(EXMEMCNT_SLOT2_PHI_LOW);
    return isHeaderValid();
}

static bool isMirrorOrOpenBus(u32 offset)
{
    const vu16* probe = (const vu16*)(SLOT2_ROM_BASE + offset);
    const vu16* start = (const vu16*)SLOT2_ROM_BASE;

    // Smaller carts usually mirror the rom above their size (unused address lines)...
    bool mirror = true;
    for (u32 i = 0; i < 0x100 / 2; i++)
    {
        if (probe[i] != start[i])
        {
            mirror = false;
            break;
        }
    }
    if (mirror)
        return true;

    // ...while others return the address-derived open bus pattern.
    for (u32 i = 0; i < 16; i++)
    {
        u32 address = offset + i * 2;
        if (probe[i] != ((address >> 1) & 0xFFFF))
            return false;
    }
    return true;
}

void romsrc_useSlot2Cart(void)
{
    gRomSourceIsCart = 1;
    sCartFilePosition = 0;

    u32 size = 1024 * 1024;
    while (size < 32 * 1024 * 1024)
    {
        if (isMirrorOrOpenBus(size))
            break;
        size <<= 1;
    }
    gRomSourceCartSize = size;
}

void romsrc_readCart(u32 offset, void* dst, u32 size)
{
    // The Slot-2 bus is 16-bit; 32-bit loads are split into two sequential halfword reads.
    const vu32* src = (const vu32*)(SLOT2_ROM_BASE + offset);
    u32* out = (u32*)dst;
    for (u32 i = 0; i < size; i += 4)
        *out++ = *src++;
}

u32 romsrc_getSize(FIL* romFile)
{
    if (gRomSourceIsCart)
        return gRomSourceCartSize;
    return f_size(romFile);
}

FRESULT romsrc_seek(FIL* romFile, u32 offset)
{
    if (gRomSourceIsCart)
    {
        sCartFilePosition = offset;
        return FR_OK;
    }
    return f_lseek(romFile, offset);
}

FRESULT romsrc_read(FIL* romFile, void* dst, u32 size, UINT* read)
{
    if (!gRomSourceIsCart)
        return f_read(romFile, dst, size, read);

    u32 available = 0;
    if (sCartFilePosition < gRomSourceCartSize)
        available = gRomSourceCartSize - sCartFilePosition;
    if (size > available)
        size = available;

    if (((sCartFilePosition | (u32)dst | size) & 3) == 0)
    {
        // fast path (used by the save tag scanner)
        romsrc_readCart(sCartFilePosition, dst, size);
        sCartFilePosition += size;
        *read = size;
        return FR_OK;
    }

    // byte-wise copy so unaligned positions/sizes also work
    const vu16* src = (const vu16*)(SLOT2_ROM_BASE + (sCartFilePosition & ~1u));
    u8* out = (u8*)dst;
    u32 pos = sCartFilePosition;
    for (u32 i = 0; i < size; i++, pos++)
    {
        u16 halfword = src[(pos - (sCartFilePosition & ~1u)) >> 1];
        *out++ = (pos & 1) ? (halfword >> 8) : (halfword & 0xFF);
    }
    sCartFilePosition += size;
    *read = size;
    return FR_OK;
}
