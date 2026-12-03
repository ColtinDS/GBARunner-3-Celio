#include "common.h"
#include <libtwl/gfx/gfx.h>
#include <libtwl/gfx/gfxBackground.h>
#include <libtwl/gfx/gfxPalette.h>
#include <libtwl/mem/memVram.h>
#include <libtwl/sys/sysPower.h>
#include "Slot2BootError.h"

#define CONST
#include "Peripherals/freeze_font.inc"
#undef CONST

static constexpr int MAP_OFFSET = 0x2000;
static constexpr int MAP_WIDTH = 32;
static constexpr int STATUS_ROW = 6;

static vu16* screenMap()
{
    return GFX_BG_SUB + MAP_OFFSET / sizeof(u16);
}

static u16 glyphFor(char c)
{
    if ('0' <= c && c <= '9')
        return 1 + c - '0';
    if ('A' <= c && c <= 'Z')
        return 11 + c - 'A';
    return 0;
}

static void writeRow(int row, const char* text)
{
    vu16* tiles = screenMap() + row * MAP_WIDTH;
    tiles[0] = 0;
    for (int i = 1; i < MAP_WIDTH; ++i)
    {
        tiles[i] = *text ? glyphFor(*text++) : 0;
    }
}

[[noreturn]] void slot2BootError(const char* message)
{
    sys_setMainEngineToTopScreen();
    sys_set2DGraphicsSubPower(true);
    mem_setVramCMapping(MEM_VRAM_C_SUB_BG_00000);
    REG_MASTER_BRIGHT_SUB = 0;
    REG_DISPCNT_SUB = 0x00010000;
    GFX_PLTT_BG_SUB[0] = 0x0421;
    GFX_PLTT_BG_SUB[1] = 0x7FFF;

    vu32* tiles = reinterpret_cast<vu32*>(GFX_BG_SUB);
    for (unsigned glyph = 0; glyph < sizeof(font) / sizeof(font[0]); ++glyph)
    {
        for (unsigned row = 0; row < 7; ++row)
        {
            u32 pixels = 0;
            for (unsigned col = 0; col < 5; ++col)
            {
                if (font[glyph][row] & (16 >> col))
                    pixels |= 1u << (4 * (col + 1));
            }
            tiles[glyph * 8 + row] = pixels;
        }
        tiles[glyph * 8 + 7] = 0;
    }
    for (unsigned i = 0; i < MAP_WIDTH * MAP_WIDTH; ++i)
        screenMap()[i] = 0;

    REG_BG0CNT_SUB = (MAP_OFFSET / 0x800) << 8;
    REG_BG0HOFS_SUB = 0;
    REG_BG0VOFS_SUB = 0;
    writeRow(2, "GBARUNNER3 SLOT 2");
    writeRow(STATUS_ROW, message);
    REG_DISPCNT_SUB |= 1 << 8;
    while (true)
    {
        asm volatile("" ::: "memory");
    }
}
