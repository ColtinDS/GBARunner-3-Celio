#include "common.h"
#include <libtwl/mem/memVram.h>
#include <libtwl/mem/memNtrWram.h>
#include <libtwl/mem/memExtern.h>
#include <libtwl/sys/sysPower.h>
#include <libtwl/gfx/gfx3d.h>
#include <libtwl/gfx/gfxPalette.h>
#include <libtwl/gfx/gfx.h>
#include <libtwl/gfx/gfxBackground.h>
#include <libtwl/gfx/gfxOam.h>
#include <libtwl/gfx/gfxStatus.h>
#include <libtwl/rtos/rtosIrq.h>
#include <libtwl/ipc/ipcFifo.h>
#include <libtwl/ipc/ipcFifoSystem.h>
#include "SioTraceMailbox.h"
#include <array>
#include <memory>
#include <string.h>
#include <stdlib.h>
#include "cp15.h"
#include "BootScreen.h"
#include "RomPicker.h"
#include "Fat/ff.h"
#include "VirtualMachine/VirtualMachine.h"
#include "Emulator/IoRegisters.h"
#include "Core/Environment.h"
#include "Peripherals/DmaTransfer.h"
#include "Peripherals/Rfu.h"
#include "Logger/NitroEmulatorOutputStream.h"
#include "Logger/PlainLogger.h"
#include "Logger/NullLogger.h"
#include "Save/SaveTagScanner.h"
#include "Save/Save.h"
#include "Save/SaveSlot2.h"
#include "SdCache/SdCache.h"
#include "SdCache/RomSource.h"
#include "JitPatcher/JitCommon.h"
#include "JitPatcher/JitArm.h"
#include "Peripherals/Sound/GbaSound9.h"
#include "Patches/HarvestMoonPatches.h"
#include "Patches/BadMixerPatch.h"
#include "Application/Settings/AppSettingsService.h"
#include "GbaHeader.h"
#include "MemoryEmulator/MemoryLoadStore.h"
#include "GbaColorCorrection/ColorLut.h"
#include "MemoryProtectionConfiguration.h"
#include "MemoryProtectionUnit.h"
#include "MemoryEmulator/RomDefs.h"
#include "Application/GbaDisplayConfigurationService.h"
#include "Application/GbaBorderService.h"
#include "Application/SplashScreen.h"
#include "Patches/PatchSwi.h"
#include "Patches/SelfModifyingPatches.h"
#include "Emulator/BootAnimationSkip.h"
#include "MemoryEmulator/Arm/ArmDispatchTable.h"
#include "VirtualMachine/VMUndefinedArmTable.h"
#include "MemoryEmulator/HiCodeCacheMapping.h"
#include "VirtualMachine/VMNestedIrq.h"
#include "arm9Clock.h"

#define BIOS_FILE_PATH                  "/_gba/bios.bin"
#define SETTINGS_FILE_PATH              "/_gba/gbarunner3.json"
#define GAME_SETTINGS_FILE_PATH_FORMAT  "/_gba/configs/%c%c%c%c%02X.json"
#define LAST_ROM_FILE_PATH              "/_gba/lastrom.txt"
#define PATH_BUFFER_SIZE                512
#define LAUNCH_PATH_SIZE                256

// Path buffers live on the heap: VRAM .bss ignores byte writes, and EWRAM .bss
// has no room (one more page there pushes the ROM cache past the end of EWRAM).
static char* sLaunchPath;
static char* sArgRomPath;
static char* sRomPath;
static char* sSavePath;
static char* sLastRomPath;

[[gnu::section(".ewram.bss")]]
FATFS gFatFs;
[[gnu::section(".ewram.bss")]]
FIL gFile;
[[gnu::section(".ewram.bss")]]
GbaHeader gRomHeader;

[[gnu::section(".vramhi.bss")]]
u32 gGbaBios[16 * 1024 / 4] alignas(256);

/// @brief Opcodes returned by bios reads.
u32 memu_biosOpcodes[4]
{
    0xE25EF004, // MEMU_BIOS_OPCODE_ID_IRQ_ENTRY
    0xE129F000, // MEMU_BIOS_OPCODE_ID_RESET
    0xE55EC002, // MEMU_BIOS_OPCODE_ID_IRQ_EXIT
    0xE3A02004  // MEMU_BIOS_OPCODE_ID_SWI_EXIT
};

static NitroEmulatorOutputStream sIsNitroOutput;
[[gnu::section(".ewram.bss")]]
static PlainLogger sPlainLogger { LogLevel::All, &sIsNitroOutput };
static NullLogger sNullLogger;
ILogger* gLogger;
static SplashScreen* sSplashScreen;

static void setupLogger()
{
    if (Environment::IsIsNitroEmulator())
        gLogger = &sPlainLogger;
    else
        gLogger = &sNullLogger;
}

static bool mountDldi()
{
    FRESULT res = f_mount(&gFatFs, "fat:", 1);
    if (res != FR_OK)
    {
        gLogger->Log(LogLevel::Error, "Mounting dldi failed\n");
        return false;
    }
    f_chdrive("fat:");
    return true;
}

static bool mountDsiSd()
{
    FRESULT res = f_mount(&gFatFs, "sd:", 1);
    if (res != FR_OK)
    {
        gLogger->Log(LogLevel::Error, "Mounting DSi sd failed\n");
        return false;
    }
    f_chdrive("sd:");
    return true;
}

static bool mountAgbSemihosting()
{
    FRESULT res = f_mount(&gFatFs, "pc:", 1);
    if (res != FR_OK)
    {
        gLogger->Log(LogLevel::Error, "Mounting agb semihosting failed\n");
        return false;
    }
    f_chdrive("pc:");
    return true;
}

static bool loadGbaBios()
{
    memset(&gFile, 0, sizeof(gFile));
    if (f_open(&gFile, BIOS_FILE_PATH, FA_OPEN_EXISTING | FA_READ) != FR_OK)
        return false;
    UINT bytesRead = 0;
    const bool loaded = f_size(&gFile) == sizeof(gGbaBios) &&
        f_read(&gFile, gGbaBios, sizeof(gGbaBios), &bytesRead) == FR_OK &&
        bytesRead == sizeof(gGbaBios);
    const FRESULT closed = f_close(&gFile);
    return loaded && closed == FR_OK;
}

static constexpr auto sBiosRelocations = std::to_array<u16>
({
    0x027C, 0x0AB8, 0x0ABC, 0x0AC4, 0x0ACC, 0x0ADC,
    0x0AE0, 0x0AE4, 0x0AEC, 0x0AF0, 0x0B0C, 0x0B2C,
    0x1430, 0x16F8, 0x16FC, 0x1700, 0x1788, 0x1924,
    0x1D64, 0x1D6C, 0x1D80, 0x1D84, 0x1D90, 0x1D9C,
    0x23A4, 0x2624, 0x26C0, 0x2C14, 0x30AC, 0x37D4,
    0x37D8, 0x37E0, 0x37E4, 0x381C, 0x3820, 0x3824,
    0x3828, 0x38A0, 0x38A4, 0x38A8, 0x38AC, 0x38B0,
    0x390C, 0x3910, 0x3914, 0x3918, 0x391C, 0x3920,
    0x3924, 0x3984, 0x3988, 0x398C, 0x3990, 0x3994,
    0x3998, 0x399C, 0x39C4, 0x39C8, 0x39CC
});

static void relocateGbaBios()
{
    const u32 base = (u32)gGbaBios;
    //swi table
    for (int i = 0; i < 43; i++)
        gGbaBios[(0x01C8 >> 2) + i] += base;
    *(vu16*)(((u8*)gGbaBios) + 0x868) = 0; // prevent address check fail
    for (int i = 0; i < 38; i++)
        gGbaBios[(0x3738 >> 2) + i] += base;
    for (u16 address : sBiosRelocations)
        gGbaBios[address >> 2] += base;
}

static void applyBiosVmPatches()
{
    gGbaBios[0x0024 >> 2] = 0xE1E0009C; // mrs r12, spsr
    gGbaBios[0x0028 >> 2] = 0xE1A0009E; // mrs lr, cpsr
    gGbaBios[0x005C >> 2] = 0xE1C9009C; // msr spsr_cf, r12
    gGbaBios[0x0064 >> 2] = 0xEE64008E; // subs pc, lr, #4
    gGbaBios[0x007C >> 2] = 0x01A0009C; // mrseq r12, cpsr
    gGbaBios[0x0084 >> 2] = 0x0189009C; // msreq cpsr_cf, r12
    gGbaBios[0x0090 >> 2] = 0xE1890090; // msr cpsr_cf, r0
    gGbaBios[0x00D4 >> 2] = 0xE1890090; // msr cpsr_cf, r0
    gGbaBios[0x00E4 >> 2] = 0xE1890090; // msr cpsr_cf, r0
    gGbaBios[0x00F0 >> 2] = 0xE1C9009E; // msr spsr_cf, lr
    gGbaBios[0x00F8 >> 2] = 0xE1890090; // msr cpsr_cf, r0
    gGbaBios[0x0104 >> 2] = 0xE1C9009E; // msr spsr_cf, lr
    gGbaBios[0x010C >> 2] = 0xE1890090; // msr cpsr_cf, r0
    gGbaBios[0x013C >> 2] = 0xEE64008E; // subs pc, lr, #4
    gGbaBios[0x0150 >> 2] = 0xE1E0009B; // mrs r11, spsr
    gGbaBios[0x0160 >> 2] = 0xE189009B; // msr cpsr_cf, r11
    gGbaBios[0x0178 >> 2] = 0xE189009C; // msr cpsr_cf, r12
    gGbaBios[0x0180 >> 2] = 0xE1C9009B; // msr spsr_cf, r11
    gGbaBios[0x0188 >> 2] = 0xEE64000E; // movs pc, lr
    gGbaBios[0x0388 >> 2] = 0xE189009C; // msr cpsr_cf, r12
}

static void applyBiosJitPatches()
{
    gGbaBios[0x00DC >> 2] = 0xE1B0009E; // bx lr (jump to rom)
    gGbaBios[0x0134 >> 2] = 0xEE800090; // ldr pc, [r0, #-4] (jump to irq handler)
}

static void fillOpenBusPattern(u32 loadedSize)
{
    // Past the end of a small ROM the GBA bus returns the address pattern.
    auto* linear = reinterpret_cast<u32*>(ROM_LINEAR_DS_ADDRESS);
    for (u32 offset = (loadedSize + 3) & ~3u; offset < ROM_LINEAR_SIZE; offset += sizeof(u32))
    {
        const u32 low = (offset >> 1) & 0xffff;
        linear[offset / sizeof(u32)] = low | (((low + 1) & 0xffff) << 16);
    }
}

static void loadSdRom(const char* romPath)
{
    memset(&gFile, 0, sizeof(gFile));
    if (f_open(&gFile, romPath, FA_OPEN_EXISTING | FA_READ) != FR_OK)
        bootError("ROM FILE NOT FOUND", romPath);
    if (f_size(&gFile) < sizeof(GbaHeader))
        bootError("ROM FILE IS TOO SMALL", romPath);
    sdc_init();
    UINT bytesRead = 0;
    f_read(&gFile, &gRomHeader, sizeof(GbaHeader), &bytesRead);
    f_lseek(&gFile, ROM_LINEAR_GBA_ADDRESS - 0x08000000);
    bytesRead = 0;
    f_read(&gFile, (void*)ROM_LINEAR_DS_ADDRESS, ROM_LINEAR_SIZE, &bytesRead);
    fillOpenBusPattern(bytesRead);

    HarvestMoonPatches().TryApplyPatches(gRomHeader.gameCode);
    if (BadMixerPatch().TryApplyPatch())
        gLogger->Log(LogLevel::Debug, "Bad mixer patch applied\n");
}

static void loadSlot2Rom()
{
    romsrc_readCart(0, &gRomHeader, sizeof(gRomHeader));
    romsrc_useSlot2Cart();
    sdc_init();

    const u32 romSize = romsrc_getSize(&gFile);
    const u32 linearSize = romSize < ROM_LINEAR_SIZE ? romSize : ROM_LINEAR_SIZE;
    romsrc_readCart(0, reinterpret_cast<void*>(ROM_LINEAR_DS_ADDRESS), linearSize);
    fillOpenBusPattern(linearSize);
    if (BadMixerPatch().TryApplyPatch())
        gLogger->Log(LogLevel::Debug, "Bad mixer patch applied\n");
}

static void disableSramReads(void)
{
    memu_setLoad8Handler(0xE, memu_load8Undefined);
    memu_setLoad8Handler(0xF, memu_load8Undefined);
    memu_setLoad16Handler(0xE, memu_load16Undefined);
    memu_setLoad16Handler(0xF, memu_load16Undefined);
    memu_setLoad32Handler(0xE, memu_load32Undefined);
    memu_setLoad32Handler(0xF, memu_load32Undefined);
}

static void disableSramWrites(void)
{
    memu_setStore8Handler(0xE, memu_store8Undefined);
    memu_setStore8Handler(0xF, memu_store8Undefined);
    memu_setStore16Handler(0xE, memu_store16Undefined);
    memu_setStore16Handler(0xF, memu_store16Undefined);
    memu_setStore32Handler(0xE, memu_store32Undefined);
    memu_setStore32Handler(0xF, memu_store32Undefined);
}

static void prepareSlot2Save()
{
    u32 tagRomAddress;
    const SaveTypeInfo* info = SaveTagScanner().FindSaveTag(&gFile, &sdc_cache[0][0], tagRomAddress);
    static constexpr SaveTypeInfo noSave{};
    if (!info)
        info = &noSave;

    const auto family = info->type & SAVE_TYPE_MASK;
    if (family == SAVE_TYPE_FLASH && info->size != SLOT2_FLASH1M_SIZE)
        bootError("UNSUPPORTED SLOT 2 FLASH SAVE");

    if (info->patchFunc && !info->patchFunc(info, &gFile, tagRomAddress, &sdc_cache[0][0]))
        bootError("SLOT 2 SAVE SETUP FAILED");

    // Flash1M hooks access the cartridge directly and retain the DS RTC fallback.
    g_useSlot2Save = family == SAVE_TYPE_SRAM || family == SAVE_TYPE_EEPROM;
    if (family != SAVE_TYPE_SRAM)
        disableSramWrites();
    sav_initializeSave(info, nullptr);
}

/// @brief Save handling for a ROM file: the save lives in <rom folder>/saves/<rom name>.sav.
static void prepareSdSave(const char* savePath)
{
    const auto& gameSettings = gAppSettingsService.GetAppSettings().gameSettings;
    g_useSlot2Save = gameSettings.slot2Save;
    if (g_useSlot2Save && (Environment::IsDsiMode() || !slot2CartridgeGameCodeMatches()))
    {
        gLogger->Log(LogLevel::Debug, "Slot2 save disabled: cartridge game code mismatch\n");
        g_useSlot2Save = false;
    }
    if (gameSettings.saveType == GbaSaveType::None)
    {
        gLogger->Log(LogLevel::Debug, "Save Type: None\n");
        g_useSlot2Save = false;
        disableSramReads();
        disableSramWrites();
        return;
    }

    u32 tagRomAddress;
    const SaveTypeInfo* saveTypeInfo = SaveTagScanner().FindSaveTag(&gFile, &sdc_cache[0][0], tagRomAddress);
    if (saveTypeInfo)
    {
        gLogger->Log(LogLevel::Debug, "%s\n", saveTypeInfo->tag);
        if (saveTypeInfo->patchFunc &&
            !saveTypeInfo->patchFunc(saveTypeInfo, &gFile, tagRomAddress, &sdc_cache[0][0]))
        {
            gLogger->Log(LogLevel::Error, "Save patching failed\n");
        }

        const auto family = saveTypeInfo->type & SAVE_TYPE_MASK;
        if (family == SAVE_TYPE_EEPROM)
            disableSramReads();
        if (family == SAVE_TYPE_EEPROM || family == SAVE_TYPE_FLASH)
            disableSramWrites();
    }

    sav_initializeSave(saveTypeInfo, g_useSlot2Save ? "/_gba/slot2.sav" : savePath);
}

/// @brief Drops a "fat:" / "sd:" style drive prefix; the drive is already selected.
static const char* withoutDrive(const char* path)
{
    for (u32 i = 0; i < 6 && path[i]; ++i)
    {
        if (path[i] == ':')
            return path + i + 1;
    }
    return path;
}

static void copyPath(char* dst, const char* src, u32 dstSize = PATH_BUFFER_SIZE)
{
    if (!src)
    {
        dst[0] = 0;
        return;
    }
    src = withoutDrive(src);
    u32 i = 0;
    if (src[0] != '/' && src[0] != 0)
        dst[i++] = '/';
    while (*src && i < dstSize - 1)
        dst[i++] = *src++;
    dst[i] = 0;
}

static void folderOf(const char* path, char* dst)
{
    copyPath(dst, path);
    char* slash = strrchr(dst, '/');
    if (!slash || slash == dst)
        strcpy(dst, "/");
    else
        *slash = 0;
}

static void buildSavePath(const char* romPath, char* savePath)
{
    // <rom folder>/saves/<rom name without extension>.sav, like TWiLight Menu++.
    folderOf(romPath, savePath);
    u32 length = strlen(savePath);
    if (length > 1)
        savePath[length++] = '/';
    strcpy(savePath + length, "saves");
    const FRESULT mkdirResult = f_mkdir(savePath);
    if (mkdirResult != FR_OK && mkdirResult != FR_EXIST)
        gLogger->Log(LogLevel::Error, "Could not create the saves folder\n");
    length = strlen(savePath);
    savePath[length++] = '/';
    const char* name = strrchr(romPath, '/');
    name = name ? name + 1 : romPath;
    const char* dot = strrchr(name, '.');
    u32 nameLength = dot ? (u32)(dot - name) : strlen(name);
    if (length + nameLength + 5 > PATH_BUFFER_SIZE)
        nameLength = PATH_BUFFER_SIZE - length - 5;
    memcpy(savePath + length, name, nameLength);
    strcpy(savePath + length + nameLength, ".sav");
}

static void loadLastRomPath()
{
    sLastRomPath[0] = 0;
    // FIL holds a sector buffer: keep it off the small stack.
    auto file = std::make_unique<FIL>();
    memset(file.get(), 0, sizeof(FIL));
    if (f_open(file.get(), LAST_ROM_FILE_PATH, FA_OPEN_EXISTING | FA_READ) != FR_OK)
        return;
    UINT bytesRead = 0;
    f_read(file.get(), sLastRomPath, PATH_BUFFER_SIZE - 1, &bytesRead);
    f_close(file.get());
    sLastRomPath[bytesRead] = 0;
    for (u32 i = 0; i < bytesRead; ++i)
    {
        if (sLastRomPath[i] == '\r' || sLastRomPath[i] == '\n')
        {
            sLastRomPath[i] = 0;
            break;
        }
    }
    if (sLastRomPath[0] != '/')
        sLastRomPath[0] = 0;
}

static void storeLastRomPath(const char* romPath)
{
    auto file = std::make_unique<FIL>();
    memset(file.get(), 0, sizeof(FIL));
    if (f_open(file.get(), LAST_ROM_FILE_PATH, FA_CREATE_ALWAYS | FA_WRITE) != FR_OK)
        return;
    UINT written = 0;
    f_write(file.get(), romPath, strlen(romPath), &written);
    f_close(file.get());
}

/// @brief Finds the DLDI driver name the launcher patched into the bootstrap
///        (still in main RAM below 0x02040000 at this point).
static const char* findDldiName()
{
    for (u32 address = 0x02000000; address < 0x02040000; address += 4)
    {
        const auto* words = reinterpret_cast<const u32*>(address);
        if (words[0] == 0xBF8DA5ED && memcmp(words + 1, " Chishm", 8) == 0)
        {
            static char* name = nullptr;
            if (!name)
                name = static_cast<char*>(malloc(48));
            if (!name)
                return "(OUT OF MEMORY)";
            memcpy(name, reinterpret_cast<const char*>(address + 0x10), 47);
            name[47] = 0;
            return name[0] ? name : "(NO NAME)";
        }
    }
    return "NOT FOUND";
}

/// @brief Chooses the game: a ROM passed by the launcher, the Slot-2 cartridge,
///        or a ROM picked from the SD card. Returns true for the cartridge.
static bool chooseGame()
{
    if (sArgRomPath[0])
    {
        // The launcher (for example a TWiLight Menu++ .argv file) named the ROM.
        strcpy(sRomPath, sArgRomPath);
        return false;
    }

    // There is no Slot-2 in DSi mode (DSi/3DS running TWiLight Menu++ from SD).
    bootStatus(Environment::IsDsiMode() ? "DSI MODE: NO SLOT 2" : "CHECKING SLOT 2...");
    const bool cartPresent = !Environment::IsDsiMode() && romsrc_detectSlot2Cart();
    constexpr u16 KEY_SELECT_BIT = 1 << 2;
    const bool selectHeld = !(*(vu16*)0x04000130 & KEY_SELECT_BIT);
    if (cartPresent && !selectHeld)
    {
        bootStatus("SLOT 2 CARTRIDGE FOUND");
        return true;
    }
    bootStatus(cartPresent ? "SELECT HELD: OPENING ROM LIST" : "NO CARTRIDGE: OPENING ROM LIST");

    // Heap, not stack: the core's main stack is under 1 KiB.
    auto cartTitleBuffer = std::make_unique<char[]>(16);
    char* cartTitle = cartTitleBuffer.get();
    if (cartPresent)
    {
        auto header = std::make_unique<GbaHeader>();
        romsrc_readCart(0, header.get(), sizeof(GbaHeader));
        for (u32 i = 0; i < sizeof(header->gameTitle); ++i)
        {
            const char c = header->gameTitle[i];
            if (c == 0)
                break;
            cartTitle[i] = (c >= 0x20 && c < 0x7F) ? c : ' ';
        }
        if (!cartTitle[0])
            strcpy(cartTitle, "GBA CARTRIDGE");
    }

    loadLastRomPath();
    char* startFolder = static_cast<char*>(malloc(PATH_BUFFER_SIZE));
    if (!startFolder)
        bootError("OUT OF MEMORY (START FOLDER)");
    folderOf(sLastRomPath[0] ? sLastRomPath : (sLaunchPath[0] ? sLaunchPath : "/"), startFolder);
    const auto result = romPickerRun(startFolder, sLastRomPath[0] ? sLastRomPath : nullptr,
        cartPresent ? cartTitle : nullptr, sRomPath, PATH_BUFFER_SIZE);
    free(startFolder);
    if (result == RomPickerResult::Slot2Cartridge)
        return true;
    storeLastRomPath(sRomPath);
    return false;
}

extern "C" void logAddress(u32 address)
{
    gLogger->Log(LogLevel::Trace, "0x%X\n", address);
}

static bool shouldMountDsiSd(bool launchedFromFat)
{
    // DSi mode reads the console's own SD card, unless a DSi flashcart
    // (or TWiLight Menu++ on one) launched us from its "fat:" drive.
    return Environment::IsDsiMode() && !launchedFromFat;
}

static void applyGameJitPatches()
{
    gLogger->Log(LogLevel::Debug, "Applying game JIT patches...\n");

    const auto& runSettings = gAppSettingsService.GetAppSettings().runSettings;
    for (u32 i = 0; i < runSettings.jitPatchAddressCount; ++i)
    {
        u32 jitPatchAddress = runSettings.jitPatchAddresses[i];
        if (jitPatchAddress >= 0x08000000u && jitPatchAddress < 0x0A000000u)
        {
            gLogger->Log(LogLevel::Debug, "0x%08X\n", jitPatchAddress);
            if (jitPatchAddress >= ROM_LINEAR_GBA_ADDRESS && jitPatchAddress < ROM_LINEAR_END_GBA_ADDRESS)
            {
                jit_processArmInstruction(reinterpret_cast<u32*>(jitPatchAddress - ROM_LINEAR_GBA_ADDRESS + ROM_LINEAR_DS_ADDRESS));
            }

            jit_processArmInstruction(static_cast<u32*>(sdc_loadRomBlockForPatching(jitPatchAddress)));
        }
    }
}

static void setupJit()
{
    jit_init();

    const auto& runSettings = gAppSettingsService.GetAppSettings().runSettings;
    if (runSettings.enableJit)
    {
        if (runSettings.jitPatchAddresses && runSettings.jitPatchAddressCount > 0)
        {
            // manual jit patches
            applyGameJitPatches();
            jit_disable();
        }
        else
        {
            // jit enabled
            applyBiosJitPatches();
        }
    }
    else
    {
        // jit disabled
        jit_disable();
    }
}

static void setupWramInstructionCache()
{
    const auto& runSettings = gAppSettingsService.GetAppSettings().runSettings;
    mpu_setRegionInstructionCacheEnable(MPU_REGION_GBA_IWRAM, runSettings.enableWramInstructionCache);
    mpu_setRegionInstructionCacheEnable(MPU_REGION_GBA_EWRAM, runSettings.enableWramInstructionCache);
}

static void setupRomInstructionCache()
{
    const auto& runSettings = gAppSettingsService.GetAppSettings().runSettings;
    mpu_setRegionInstructionCacheEnable(MPU_REGION_MAIN_MEMORY_GBA_ROM, runSettings.enableRomInstructionCache);
}

static void setupIWramDataCache()
{
    const auto& runSettings = gAppSettingsService.GetAppSettings().runSettings;
    mpu_setRegionDataCacheEnable(MPU_REGION_GBA_IWRAM, runSettings.enableIWramDataCache);
    mpu_setRegionDataBufferability(MPU_REGION_GBA_IWRAM, false);
}

static void setupEWramDataCache()
{
    const auto& runSettings = gAppSettingsService.GetAppSettings().runSettings;
    mpu_setRegionDataCacheEnable(MPU_REGION_GBA_EWRAM, runSettings.enableEWramDataCache);
    mpu_setRegionDataBufferability(MPU_REGION_GBA_EWRAM, false);
}

static void setupArm9Clock()
{
    if (Environment::IsDsiMode())
    {
        const auto& runSettings = gAppSettingsService.GetAppSettings().runSettings;
        ScfgArm9Clock arm9Clock = runSettings.forceDSModeArm9ClockSpeed
            ? ScfgArm9Clock::Nitro67MHz    // Force DS mode clock if true
            : ScfgArm9Clock::Twl134MHz;

        scfg_setArm9Clock(arm9Clock);
    }
}

static void loadGameSpecificSettings()
{
    auto path = std::make_unique<char[]>(128);
    mini_snprintf(path.get(), 128, GAME_SETTINGS_FILE_PATH_FORMAT,
        gRomHeader.gameCode & 0xFF, (gRomHeader.gameCode >> 8) & 0xFF,
        (gRomHeader.gameCode >> 16) & 0xFF, gRomHeader.gameCode >> 24,
        gRomHeader.softwareVersion);

    if (gAppSettingsService.TryLoadAppSettings(path.get()))
    {
        gLogger->Log(LogLevel::Debug, "Loaded game specific settings from %s\n", path.get());
    }
}

[[gnu::interrupt("IRQ")]]
static void splashScreenIrqHandler()
{
    rtos_ackIrqMask(RTOS_IRQ_VBLANK);
    if (sSplashScreen)
    {
        sSplashScreen->VBlank();
    }
}

static void startSplashScreenAnimation()
{
    REG_IME = 0;
    rtos_setIrqMask(0);

    // Set the irq vector (at a mirror address to keep GCC happy)
    *(vu32*)0x01000018 = 0xE51FF004; // ldr pc,= splashScreenIrqHandler
    *(vu32*)0x0100001C = (u32)splashScreenIrqHandler;

    rtos_setIrqMask(RTOS_IRQ_VBLANK);
    rtos_ackIrqMask(~0u);
    REG_IME = 1;
    gfx_setVBlankIrqEnabled(true);
    arm_enableIrqs();
}

static void waitSplashScreenAnimation()
{
    while (!sSplashScreen->IsFinished())
    {
        arm_waitForInterrupt();
    }
}

static void stopSplashScreenAnimation()
{
    arm_disableIrqs();
    REG_IME = 0;
    gfx_setVBlankIrqEnabled(false);
    rtos_setIrqMask(0);
    rtos_ackIrqMask(~0u);

    *(vu32*)0x01000018 = 0xEAFFFFFE; // b .
    *(vu32*)0x0100001C = 0xEAFFFFFE; // b .
}

extern u32 hicodeUndefinedData[];

extern "C" void gbaRunnerMain(int argc, char* argv[])
{
    // Like the original runner, read the launcher's arguments after heap_init()
    // (they are stored with the bootstrap, outside the heap), and copy them
    // before the EWRAM clear further down.
    const bool launchedFromFat = argc > 0 && argv[0] &&
        argv[0][0] == 'f' && argv[0][1] == 'a' && argv[0][2] == 't' && argv[0][3] == ':';
    heap_init();
    sLaunchPath = static_cast<char*>(malloc(LAUNCH_PATH_SIZE));
    sArgRomPath = static_cast<char*>(malloc(LAUNCH_PATH_SIZE));
    sRomPath = static_cast<char*>(malloc(PATH_BUFFER_SIZE));
    sSavePath = static_cast<char*>(malloc(PATH_BUFFER_SIZE));
    sLastRomPath = static_cast<char*>(malloc(PATH_BUFFER_SIZE));
    if (!sLaunchPath || !sArgRomPath || !sRomPath || !sSavePath || !sLastRomPath)
    {
        // Nothing else is set up yet: a red screen is all we can show.
        GFX_PLTT_BG_MAIN[0] = 0x1F;
        while (true);
    }
    copyPath(sLaunchPath, argc > 0 ? argv[0] : nullptr, LAUNCH_PATH_SIZE);
    copyPath(sArgRomPath, argc > 1 ? argv[1] : nullptr, LAUNCH_PATH_SIZE);
    sRomPath[0] = 0;
    sSavePath[0] = 0;
    sLastRomPath[0] = 0;

    REG_DISPCNT = 0x10000;
    REG_DISPCNT_SUB = 0x10000;
    GFX_PLTT_BG_SUB[0] = 0;

    vm_nestedIrqLevel = 1; // prevent enabling nested irqs during initialization

    sSplashScreen = new SplashScreen();
    sSplashScreen->Initialize();

    mem_setVramBMapping(MEM_VRAM_AB_MAIN_BG_40000);
    mem_setVramCMapping(MEM_VRAM_C_LCDC);
    mem_setVramDMapping(MEM_VRAM_D_LCDC);
    // these are already mapped by bootstrap
    // mem_setVramEMapping(MEM_VRAM_E_MAIN_BG_00000);
    // mem_setVramFMapping(MEM_VRAM_FG_MAIN_OBJ_00000);
    // mem_setVramGMapping(MEM_VRAM_FG_MAIN_OBJ_04000);
    mem_setNtrWramMapping(MEM_NTR_WRAM_ARM9, MEM_NTR_WRAM_ARM9);
    mem_setVramHMapping(MEM_VRAM_H_LCDC);
    mem_setVramIMapping(MEM_VRAM_I_LCDC);
    sys_set3DGeometryEnginePower(true); // enable geometry engine to generate gx fifo irq
    REG_GXSTAT = 0; // gx fifo irqs must be off

    Environment::Initialize();
    setupLogger();

    mem_setMainMemoryPriority(EXMEMCNT_MAIN_MEM_PRIO_ARM7);

    startSplashScreenAnimation();

    bootStatus("DLDI DRIVER:", findDldiName());
    bootStatus("LAUNCHED FROM:", sLaunchPath[0] ? sLaunchPath : "(LAUNCHER GAVE NO PATH)");
    bootStatus(shouldMountDsiSd(launchedFromFat) ? "MOUNTING DSI SD CARD..." : "MOUNTING FLASHCART SD (DLDI)...");
    bool mountResult;
    if (shouldMountDsiSd(launchedFromFat))
        mountResult = mountDsiSd();
    else
        mountResult = mountDldi();

    if (!mountResult)
        bootError("COULD NOT READ THE SD CARD", "CHECK THE CARD (AND DLDI PATCH)");

    bootStatus("SD CARD OK. LOADING SETTINGS...");
    gAppSettingsService.TryLoadAppSettings(SETTINGS_FILE_PATH);

    bootStatus("LOADING GBA BIOS...");
    patch_resetSwiPatches();
    if (!loadGbaBios())
        bootError("GBA BIOS NOT FOUND", "PUT BIOS.BIN (16 KB) IN /_GBA/");
    relocateGbaBios();
    applyBiosVmPatches();
    if (chooseGame())
    {
        bootStatus("READING SLOT 2 CARTRIDGE...");
        loadSlot2Rom();
        loadGameSpecificSettings();
        bootStatus("SETTING UP CARTRIDGE SAVE...");
        prepareSlot2Save();
    }
    else
    {
        bootStatus("LOADING ROM:", sRomPath);
        loadSdRom(sRomPath);
        loadGameSpecificSettings();
        buildSavePath(sRomPath, sSavePath);
        bootStatus("LOADING SAVE:", sSavePath);
        prepareSdSave(sSavePath);
    }
    bootStatus("STARTING GAME...");
    slot2FlashForgetBank();

    SelfModifyingPatches().ApplyPatches(gAppSettingsService.GetAppSettings().runSettings);

    waitSplashScreenAnimation();
    stopSplashScreenAnimation();
    delete sSplashScreen;
    sSplashScreen = nullptr;

    // The JIT takes VRAM C over from the boot screen.
    bootScreenClose();
    memset(emu_ioRegisters, 0, sizeof(emu_ioRegisters));
    memu_initializeArmDispatchTable();
    vm_initializeUndefinedArmTable();
    setupJit();
    const bool enableRfu = gAppSettingsService.GetAppSettings().runSettings.enableRfu;
    const unsigned rfuInstall = rfu_install(gRomHeader.gameCode, gRomHeader.softwareVersion, enableRfu);
    if (enableRfu && gRomHeader.softwareVersion == 1 &&
        (gRomHeader.gameCode == GAMECODE("BPGE") || gRomHeader.gameCode == GAMECODE("BPRE")) &&
        rfuInstall != 3)
        bootError("FRLG REV 1 HOOK MISMATCH");
    if (rfuInstall == 3)
    {
        // Wait silently for ARM7 to finish TWL->NTR WiFi switch and lwifi_init()
        // before gbas_init() starts high-priority SoundThread and GBA VM starts SD traffic.
        volatile u16& vcount = *reinterpret_cast<volatile u16*>(0x04000006);
        for (unsigned i = 0; i < 45; ++i)
        {
            if (rfu_radioReport().stage >= 2)
                break;
            while (vcount >= 192) {}
            while (vcount < 192) {}
        }
    }


    const auto& displaySettings = gAppSettingsService.GetAppSettings().displaySettings;
    gGbaDisplayConfigurationService.ApplyDisplaySettings(displaySettings);
    if (displaySettings.enableCenterAndMask)
    {
        gGbaBorderService.SetupBorder(displaySettings.borderImage, gRomHeader.gameCode);
    }

    // Do not clear ewram before we read argv
    memset((void*)0x02000000, 0, 256 * 1024);
    memset((void*)0x03000000, 0, 32 * 1024);
    memset((void*)GFX_BG_MAIN, 0, 64 * 1024);
    memset((void*)((u32)GFX_BG_MAIN + 0x40000), 0, 128 * 1024); // vram B
    memset((void*)GFX_OBJ_MAIN, 0, 32 * 1024);
    dma_init();
    gbas_init();
    extern u8 __ewram_start[], __ewram_end[];
    dc_flushRange(__ewram_start, (u32)(__ewram_end - __ewram_start));
    dc_flushRange((void*)ROM_LINEAR_DS_ADDRESS, ROM_LINEAR_SIZE);
    dc_flushRange(gGbaBios, sizeof(gGbaBios));
    dc_drainWriteBuffer();
    ic_invalidateAll();
    setupWramInstructionCache();
    setupRomInstructionCache();
    setupIWramDataCache();
    setupEWramDataCache();
    setupArm9Clock();
    ipc_sendWordDirect(IPC_FIFO_MSG(SIO_TRACE_CHANNEL, reinterpret_cast<u32>(&gSioTrace) >> 5));

    hic_initialize();
    vm_nestedIrqLevel = 0;  // restore nested irq level
    rtos_setIrqMask(RTOS_IRQ_VBLANK);
    rtos_ackIrqMask(~0u);
    REG_IME = 1;
    gfx_setVBlankIrqEnabled(true);
    const auto& runSettings = gAppSettingsService.GetAppSettings().runSettings;
    VirtualMachine virtualMachine
    {
        runSettings.skipBiosIntro ? (void*)&emu_resetVectorSkipBootAnimation : &gGbaBios[0],
        &gGbaBios[0x140 >> 2],
        &gGbaBios[0x128 >> 2]
    };
    context_t runContext { };
    virtualMachine.Run(&runContext);
    while (true);
}
