#pragma once

// Simple text screen on the sub engine, used before the GBA game starts:
// boot errors and the SD card ROM picker.

constexpr int BOOT_SCREEN_COLUMNS = 31; // column 0 is left blank as a margin
constexpr int BOOT_SCREEN_ROWS = 24;

void bootScreenOpen();
void bootScreenClear();
/// @brief Writes one row of text. Lowercase is shown as uppercase.
/// @param highlight Draws the row in the highlight colour.
void bootScreenWriteRow(int row, const char* text, bool highlight = false);
/// @brief Turns the sub screen back off and hands VRAM C back to LCDC.
void bootScreenClose();

/// @brief Start-up progress: adds a line to the boot log on the top screen
///        (opening it if needed), so a hang shows the step it stopped at.
void bootStatus(const char* text, const char* detail = nullptr);

/// @brief Shows a boot error and halts.
[[noreturn]] void bootError(const char* message, const char* hint = nullptr);
