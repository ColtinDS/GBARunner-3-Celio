#pragma once
#include "common.h"

enum class RomPickerResult
{
    File,
    Slot2Cartridge
};

/// @brief Lets the player pick a .gba file on the SD card (A opens, B goes up a folder).
/// @param startDir Folder to open first, for example "/" or "/roms/gba".
/// @param lastRom Full path of the ROM picked last time (highlighted if it is in startDir), may be null.
/// @param cartTitle Title of a detected Slot-2 cartridge to offer as the first entry, or null.
/// @param outPath Receives the full path of the chosen ROM.
RomPickerResult romPickerRun(const char* startDir, const char* lastRom, const char* cartTitle,
    char* outPath, u32 outPathSize);
