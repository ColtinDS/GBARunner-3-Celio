#include "common.h"
#include <string.h>
#include <stdlib.h>
#include <libtwl/gfx/gfxStatus.h>
#include "Fat/ff.h"
#include "BootScreen.h"
#include "RomPicker.h"

#define REG_KEYINPUT_ARM9   (*(vu16*)0x04000130)

namespace
{
    constexpr u16 KEY_A_BIT = 1 << 0;
    constexpr u16 KEY_B_BIT = 1 << 1;
    constexpr u16 KEY_RIGHT_BIT = 1 << 4;
    constexpr u16 KEY_LEFT_BIT = 1 << 5;
    constexpr u16 KEY_UP_BIT = 1 << 6;
    constexpr u16 KEY_DOWN_BIT = 1 << 7;
    constexpr u16 KEY_R_BIT = 1 << 8;
    constexpr u16 KEY_L_BIT = 1 << 9;

    constexpr u32 MAX_ENTRIES = 512;
    constexpr u32 MAX_PATH = 512;
    constexpr int LIST_FIRST_ROW = 4;
    constexpr int LIST_ROWS = 17;

    enum class EntryType : u32 { Cartridge, Parent, Directory, File };

    struct Entry
    {
        char* name;
        EntryType type;
    };

    // The core's main stack is under 1 KiB of DTCM, so every buffer here is on the heap.
    Entry* sEntries;
    u32 sEntryCount;
    char* sDir;
    char* sLine;      // one row of text, 64 bytes
    char* sLeftName;  // folder we just left, 256 bytes

    void waitVBlank()
    {
        while (REG_VCOUNT >= 192);
        while (REG_VCOUNT < 192);
    }

    u16 readKeys()
    {
        return ~REG_KEYINPUT_ARM9 & 0x3FF;
    }

    char lower(char c)
    {
        return (c >= 'A' && c <= 'Z') ? c + ('a' - 'A') : c;
    }

    int compareNoCase(const char* a, const char* b)
    {
        while (*a && lower(*a) == lower(*b))
        {
            ++a;
            ++b;
        }
        return (u8)lower(*a) - (u8)lower(*b);
    }

    bool hasRomExtension(const char* name)
    {
        const char* dot = strrchr(name, '.');
        if (!dot)
            return false;
        return compareNoCase(dot, ".gba") == 0 || compareNoCase(dot, ".agb") == 0;
    }

    char* copyString(const char* text)
    {
        const u32 length = strlen(text);
        char* copy = static_cast<char*>(malloc(length + 1));
        if (!copy)
            return nullptr;
        memcpy(copy, text, length + 1);
        return copy;
    }

    void freeEntries()
    {
        for (u32 i = 0; i < sEntryCount; ++i)
            free(sEntries[i].name);
        sEntryCount = 0;
    }

    bool entryLess(const Entry& a, const Entry& b)
    {
        if (a.type != b.type)
            return a.type < b.type;
        return compareNoCase(a.name, b.name) < 0;
    }

    void sortEntries()
    {
        // Shell sort: small and no recursion, which keeps stack use low.
        for (u32 gap = sEntryCount / 2; gap > 0; gap /= 2)
        {
            for (u32 i = gap; i < sEntryCount; ++i)
            {
                const Entry entry = sEntries[i];
                u32 j = i;
                while (j >= gap && entryLess(entry, sEntries[j - gap]))
                {
                    sEntries[j] = sEntries[j - gap];
                    j -= gap;
                }
                sEntries[j] = entry;
            }
        }
    }

    bool isRoot(const char* dir)
    {
        return dir[0] == '/' && dir[1] == 0;
    }

    void addEntry(const char* name, EntryType type)
    {
        if (sEntryCount >= MAX_ENTRIES)
            return;
        char* copy = copyString(name);
        if (!copy)
            return; // out of heap: show what fits
        sEntries[sEntryCount].name = copy;
        sEntries[sEntryCount].type = type;
        ++sEntryCount;
    }

    bool loadDirectory(const char* cartTitle)
    {
        freeEntries();
        if (cartTitle)
            addEntry(cartTitle, EntryType::Cartridge);
        if (!isRoot(sDir))
            addEntry("..", EntryType::Parent);

        auto dir = static_cast<DIR*>(malloc(sizeof(DIR)));
        auto info = static_cast<FILINFO*>(malloc(sizeof(FILINFO)));
        if (!dir || !info)
            bootError("OUT OF MEMORY (FOLDER)");
        if (f_opendir(dir, sDir) != FR_OK)
        {
            free(dir);
            free(info);
            return false;
        }
        while (f_readdir(dir, info) == FR_OK && info->fname[0] != 0)
        {
            if (info->fname[0] == '.' || (info->fattrib & (AM_HID | AM_SYS)))
                continue;
            if (info->fattrib & AM_DIR)
            {
                // Skip the runner's own folders.
                if (compareNoCase(info->fname, "_gba") == 0 || compareNoCase(info->fname, "saves") == 0)
                    continue;
                addEntry(info->fname, EntryType::Directory);
            }
            else if (hasRomExtension(info->fname))
                addEntry(info->fname, EntryType::File);
        }
        free(info);
        f_closedir(dir);
        free(dir);
        sortEntries();
        return true;
    }

    void enterChild(const char* name)
    {
        u32 length = strlen(sDir);
        if (length + 1 + strlen(name) + 1 > MAX_PATH)
            return;
        if (!isRoot(sDir))
            sDir[length++] = '/';
        strcpy(sDir + length, name);
    }

    // Returns the name of the folder that was left, so it can stay selected.
    const char* enterParent()
    {
        char* slash = strrchr(sDir, '/');
        if (!slash)
        {
            strcpy(sDir, "/");
            return nullptr;
        }
        if (slash == sDir)
        {
            // Move the folder name past the new "/" terminator so it stays readable.
            memmove(sDir + 2, slash + 1, strlen(slash + 1) + 1);
            sDir[1] = 0;
            return sDir + 2;
        }
        *slash = 0;
        return slash + 1;
    }

    u32 findEntry(const char* name)
    {
        if (!name)
            return 0;
        for (u32 i = 0; i < sEntryCount; ++i)
        {
            if (sEntries[i].type != EntryType::Cartridge && compareNoCase(sEntries[i].name, name) == 0)
                return i;
        }
        return 0;
    }

    void drawList(u32 selected, u32 top, const char* cartTitle)
    {
        char* line = sLine;
        bootScreenWriteRow(0, "GBARUNNER 3 CELIO");
        bootScreenWriteRow(1, cartTitle ? "CHOOSE A GAME" : "CHOOSE A GBA ROM");

        // Show the end of long folder paths, it is the part that matters.
        const u32 dirLength = strlen(sDir);
        const char* dirText = dirLength > BOOT_SCREEN_COLUMNS ? sDir + dirLength - BOOT_SCREEN_COLUMNS : sDir;
        bootScreenWriteRow(2, dirText);
        bootScreenWriteRow(3, nullptr);

        for (int row = 0; row < LIST_ROWS; ++row)
        {
            const u32 index = top + row;
            if (index >= sEntryCount)
            {
                bootScreenWriteRow(LIST_FIRST_ROW + row, index == 0 && row == 0 ? "  NO GBA ROMS IN THIS FOLDER" : nullptr);
                continue;
            }
            const Entry& entry = sEntries[index];
            line[0] = index == selected ? '>' : ' ';
            line[1] = ' ';
            u32 length = 2;
            const u32 limit = BOOT_SCREEN_COLUMNS;
            auto append = [&](const char* text)
            {
                while (*text && length < limit)
                    line[length++] = *text++;
            };
            switch (entry.type)
            {
                case EntryType::Cartridge:
                    append("SLOT 2: ");
                    append(entry.name);
                    break;
                case EntryType::Parent:
                    append("../");
                    break;
                case EntryType::Directory:
                    append(entry.name);
                    append("/");
                    break;
                case EntryType::File:
                    append(entry.name);
                    break;
            }
            line[length] = 0;
            bootScreenWriteRow(LIST_FIRST_ROW + row, line, index == selected);
        }
        bootScreenWriteRow(22, nullptr);
        bootScreenWriteRow(23, "A:OPEN B:BACK L/R:PAGE");
    }
}

RomPickerResult romPickerRun(const char* startDir, const char* lastRom, const char* cartTitle,
    char* outPath, u32 outPathSize)
{
    sEntries = static_cast<Entry*>(malloc(MAX_ENTRIES * sizeof(Entry)));
    sEntryCount = 0;
    sDir = static_cast<char*>(malloc(MAX_PATH));
    sLine = static_cast<char*>(malloc(64));
    sLeftName = static_cast<char*>(malloc(256));
    if (!sEntries || !sDir || !sLine || !sLeftName)
        bootError("OUT OF MEMORY (ROM LIST)");
    strncpy(sDir, startDir && startDir[0] == '/' ? startDir : "/", MAX_PATH - 1);
    sDir[MAX_PATH - 1] = 0;
    if (!loadDirectory(cartTitle))
    {
        strcpy(sDir, "/");
        loadDirectory(cartTitle);
    }

    u32 selected = 0;
    if (lastRom)
    {
        const char* slash = strrchr(lastRom, '/');
        const u32 dirLength = slash ? (slash == lastRom ? 1 : slash - lastRom) : 0;
        if (slash && strlen(sDir) == dirLength && strncmp(sDir, lastRom, dirLength) == 0)
            selected = findEntry(slash + 1);
    }

    bootScreenOpen();
    u32 top = 0;
    u16 previousKeys = readKeys(); // ignore buttons still held from the launcher
    u32 repeatFrames = 0;
    RomPickerResult result = RomPickerResult::File;
    bool redraw = true;
    while (true)
    {
        if (selected < top)
            top = selected;
        if (selected >= top + LIST_ROWS)
            top = selected - LIST_ROWS + 1;
        if (redraw)
        {
            drawList(selected, top, cartTitle);
            redraw = false;
        }
        waitVBlank();

        const u16 keys = readKeys();
        const u16 pressed = keys & ~previousKeys;
        previousKeys = keys;
        u16 moves = pressed;
        if (keys & (KEY_UP_BIT | KEY_DOWN_BIT | KEY_LEFT_BIT | KEY_RIGHT_BIT | KEY_L_BIT | KEY_R_BIT))
        {
            if (++repeatFrames > 20 && (repeatFrames & 3) == 0)
                moves |= keys;
        }
        else
            repeatFrames = 0;

        if (sEntryCount)
        {
            const u32 last = sEntryCount - 1;
            if (moves & KEY_UP_BIT)
                selected = selected == 0 ? last : selected - 1;
            else if (moves & KEY_DOWN_BIT)
                selected = selected == last ? 0 : selected + 1;
            else if (moves & (KEY_LEFT_BIT | KEY_L_BIT))
                selected = selected > (u32)LIST_ROWS ? selected - LIST_ROWS : 0;
            else if (moves & (KEY_RIGHT_BIT | KEY_R_BIT))
                selected = selected + LIST_ROWS < last ? selected + LIST_ROWS : last;
            if (moves & (KEY_UP_BIT | KEY_DOWN_BIT | KEY_LEFT_BIT | KEY_RIGHT_BIT | KEY_L_BIT | KEY_R_BIT))
                redraw = true;
        }

        const Entry* entry = sEntryCount ? &sEntries[selected] : nullptr;
        if ((pressed & KEY_B_BIT) || ((pressed & KEY_A_BIT) && entry && entry->type == EntryType::Parent))
        {
            if (!isRoot(sDir))
            {
                const char* left = enterParent();
                sLeftName[0] = 0;
                if (left)
                {
                    strncpy(sLeftName, left, 255);
                    sLeftName[255] = 0;
                }
                loadDirectory(cartTitle);
                selected = findEntry(sLeftName);
                top = 0;
                redraw = true;
            }
            continue;
        }
        if (!(pressed & KEY_A_BIT) || !entry)
            continue;

        if (entry->type == EntryType::Cartridge)
        {
            result = RomPickerResult::Slot2Cartridge;
            break;
        }
        if (entry->type == EntryType::Directory)
        {
            enterChild(entry->name);
            if (!loadDirectory(cartTitle))
            {
                enterParent();
                loadDirectory(cartTitle);
            }
            selected = 0;
            top = 0;
            redraw = true;
            continue;
        }
        // A ROM file.
        const u32 dirLength = strlen(sDir);
        const u32 needed = dirLength + 1 + strlen(entry->name) + 1;
        if (needed > outPathSize)
            continue;
        strcpy(outPath, sDir);
        if (!isRoot(sDir))
            strcat(outPath, "/");
        strcat(outPath, entry->name);
        result = RomPickerResult::File;
        break;
    }

    bootScreenWriteRow(22, "LOADING...", true);
    freeEntries();
    free(sEntries);
    free(sDir);
    free(sLine);
    free(sLeftName);
    sEntries = nullptr;
    sDir = nullptr;
    sLine = nullptr;
    sLeftName = nullptr;
    bootScreenClose();
    return result;
}
