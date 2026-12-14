#include "common.h"
#include <string.h>
#include <libtwl/gfx/gfx.h>
#include <libtwl/gfx/gfxBackground.h>
#include <libtwl/gfx/gfxPalette.h>
#include <libtwl/mem/memVram.h>
#include <libtwl/sys/sysPower.h>
#include "BootScreen.h"

// 5x7 glyphs, one byte per row, bit 4 is the leftmost pixel.
static const u8 sFont[][7] =
{
    {0,0,0,0,0,0,0},                                                            // ' '
    {14,17,19,21,25,17,14},{4,12,4,4,4,4,14},{14,17,1,2,4,8,31},{30,1,1,14,1,1,30},
    {2,6,10,18,31,2,2},{31,16,16,30,1,1,30},{14,16,16,30,17,17,14},{31,1,2,4,8,8,8},
    {14,17,17,14,17,17,14},{14,17,17,15,1,1,14},                                // 0-9
    {14,17,17,31,17,17,17},{30,17,17,30,17,17,30},{14,17,16,16,16,17,14},
    {30,17,17,17,17,17,30},{31,16,16,30,16,16,31},{31,16,16,30,16,16,16},
    {14,17,16,23,17,17,15},{17,17,17,31,17,17,17},{14,4,4,4,4,4,14},
    {7,2,2,2,2,18,12},{17,18,20,24,20,18,17},{16,16,16,16,16,16,31},
    {17,27,21,21,17,17,17},{17,25,21,19,17,17,17},{14,17,17,17,17,17,14},
    {30,17,17,30,16,16,16},{14,17,17,17,21,18,13},{30,17,17,30,20,18,17},
    {15,16,16,14,1,1,30},{31,4,4,4,4,4,4},{17,17,17,17,17,17,14},
    {17,17,17,17,17,10,4},{17,17,17,21,21,21,10},{17,17,10,4,10,17,17},
    {17,17,10,4,4,4,4},{31,1,2,4,8,16,31},                                      // A-Z
    {0,0,0,0,0,12,12},   // .
    {0,0,0,31,0,0,0},    // -
    {0,0,0,0,0,0,31},    // _
    {2,4,8,8,8,4,2},     // (
    {8,4,2,2,2,4,8},     // )
    {1,1,2,4,8,16,16},   // /
    {8,4,2,1,2,4,8},     // >
    {2,4,8,16,8,4,2},    // <
    {14,8,8,8,8,8,14},   // [
    {14,2,2,2,2,2,14},   // ]
    {4,4,4,4,4,0,4},     // !
    {4,4,8,0,0,0,0},     // '
    {12,18,20,8,21,18,13}, // &
    {0,4,4,31,4,4,0},    // +
    {0,0,0,0,12,4,8},    // ,
    {10,10,31,10,31,10,10}, // #
    {0,12,12,0,12,12,0}, // :
    {0,0,8,21,2,0,0},    // ~
    {0,0,31,0,31,0,0},   // =
    {14,17,1,2,4,0,4},   // ?
    {4,10,17,0,0,0,0},   // ^ (also used for unknown characters)
};

static constexpr char sExtraGlyphs[] = ".-_()/><[]!'&+,#:~=?^";
static constexpr int MAP_OFFSET = 0x2000;
static constexpr int MAP_WIDTH = 32;

// u32: these live in VRAM .bss, which ignores byte writes.
static u32 sScreenOpen;
static u32 sStatusRow;

static vu16* screenMap()
{
    return GFX_BG_SUB + MAP_OFFSET / sizeof(u16);
}

static u16 glyphFor(char c)
{
    if (c >= 'a' && c <= 'z')
        c -= 'a' - 'A';
    if ('0' <= c && c <= '9')
        return 1 + c - '0';
    if ('A' <= c && c <= 'Z')
        return 11 + c - 'A';
    if (c == ' ')
        return 0;
    for (u32 i = 0; i < sizeof(sExtraGlyphs) - 1; ++i)
    {
        if (sExtraGlyphs[i] == c)
            return 37 + i;
    }
    return 37 + sizeof(sExtraGlyphs) - 2; // '^' for anything else (non-ASCII names)
}

void bootScreenOpen()
{
    // Text on the top screen, the splash moves to the bottom one meanwhile.
    sys_setMainEngineToBottomScreen();
    sys_set2DGraphicsSubPower(true);
    mem_setVramCMapping(MEM_VRAM_C_SUB_BG_00000);
    REG_MASTER_BRIGHT_SUB = 0;
    REG_DISPCNT_SUB = 0x00010000;
    GFX_PLTT_BG_SUB[0] = 0x0421;      // background
    GFX_PLTT_BG_SUB[1] = 0x7FFF;      // normal text
    GFX_PLTT_BG_SUB[16 + 0] = 0x0421;
    GFX_PLTT_BG_SUB[16 + 1] = 0x03FF; // highlighted text (yellow)

    vu32* tiles = reinterpret_cast<vu32*>(GFX_BG_SUB);
    for (u32 glyph = 0; glyph < sizeof(sFont) / sizeof(sFont[0]); ++glyph)
    {
        for (u32 row = 0; row < 7; ++row)
        {
            u32 pixels = 0;
            for (u32 col = 0; col < 5; ++col)
            {
                if (sFont[glyph][row] & (16 >> col))
                    pixels |= 1u << (4 * (col + 1));
            }
            tiles[glyph * 8 + row] = pixels;
        }
        tiles[glyph * 8 + 7] = 0;
    }
    bootScreenClear();

    REG_BG0CNT_SUB = (MAP_OFFSET / 0x800) << 8;
    REG_BG0HOFS_SUB = 0;
    REG_BG0VOFS_SUB = 0;
    REG_DISPCNT_SUB |= 1 << 8;
    sScreenOpen = 1;
    sStatusRow = 0;
}

void bootScreenClear()
{
    for (u32 i = 0; i < MAP_WIDTH * MAP_WIDTH; ++i)
        screenMap()[i] = 0;
}

void bootScreenWriteRow(int row, const char* text, bool highlight)
{
    if (row < 0 || row >= BOOT_SCREEN_ROWS)
        return;
    const u16 palette = highlight ? (1 << 12) : 0;
    vu16* tiles = screenMap() + row * MAP_WIDTH;
    tiles[0] = 0;
    for (int i = 1; i < MAP_WIDTH; ++i)
        tiles[i] = (text && *text) ? (glyphFor(*text++) | palette) : 0;
}

void bootScreenClose()
{
    if (!sScreenOpen)
        return;
    REG_DISPCNT_SUB = 0x00010000;
    bootScreenClear();
    // Clear the glyph tiles too, so nothing stale is left in VRAM C.
    vu32* tiles = reinterpret_cast<vu32*>(GFX_BG_SUB);
    for (u32 i = 0; i < MAP_OFFSET / sizeof(u32); ++i)
        tiles[i] = 0;
    GFX_PLTT_BG_SUB[0] = 0;
    mem_setVramCMapping(MEM_VRAM_C_LCDC);
    sys_setMainEngineToTopScreen();
    sScreenOpen = 0;
    sStatusRow = 0;
}

void bootStatus(const char* text, const char* detail)
{
    if (!sScreenOpen)
        bootScreenOpen();
    if (sStatusRow == 0)
    {
        bootScreenWriteRow(0, "GBARUNNER 3 CELIO 1.2.0");
        bootScreenWriteRow(1, "STARTING UP...");
        sStatusRow = 3;
    }
    if (sStatusRow >= BOOT_SCREEN_ROWS)
    {
        // Keep the newest lines: clear the log area and continue at the top.
        for (int row = 3; row < BOOT_SCREEN_ROWS; ++row)
            bootScreenWriteRow(row, nullptr);
        sStatusRow = 3;
    }
    bootScreenWriteRow(sStatusRow++, text, true);
    if (detail && sStatusRow < BOOT_SCREEN_ROWS)
        bootScreenWriteRow(sStatusRow++, detail);
}

[[noreturn]] void bootError(const char* message, const char* hint)
{
    if (!sScreenOpen)
        bootScreenOpen();
    if (sStatusRow == 0)
        sStatusRow = 3;
    if (sStatusRow + 3 >= BOOT_SCREEN_ROWS)
    {
        for (int row = 3; row < BOOT_SCREEN_ROWS; ++row)
            bootScreenWriteRow(row, nullptr);
        sStatusRow = 3;
    }
    bootScreenWriteRow(0, "GBARUNNER 3 CELIO 1.2.0");
    bootScreenWriteRow(1, "STOPPED WITH AN ERROR:");
    bootScreenWriteRow(sStatusRow + 1, message, true);
    if (hint)
        bootScreenWriteRow(sStatusRow + 2, hint);
    while (true)
    {
        asm volatile("" ::: "memory");
    }
}
