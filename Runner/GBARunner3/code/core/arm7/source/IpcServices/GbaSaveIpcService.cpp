#include "common.h"
#include "GbaSaveIpcService.h"

#define SAVE_WAIT_FRAMES        10
// Flash/EEPROM saves (saveDataSize == 0) are written to the file as the game saves; the
// ARM9 only has to sync it. Wait for the game to stop writing for a second, so a whole
// save is synced once and is on the card within about 1-2 seconds of finishing.
#define FILE_SYNC_WAIT_FRAMES   60

void GbaSaveIpcService::OnMessageReceived(u32 data)
{
    auto cmd = static_cast<GbaSaveIpcCommand>(data & 0x7);
    switch (cmd)
    {
        case GBA_SAVE_IPC_CMD_SETUP:
        {
            _saveShared = reinterpret_cast<gba_save_shared_t*>((data >> 3) << 5);
            SendResponseMessage(0);
            break;
        }
    }
}

void GbaSaveIpcService::Update()
{
    // Also flash saves (saveDataSize == 0) and DSi mode: before, neither was ever written
    // back until power-off, so a 3DS or DSi could lose saves.
    if (!_saveShared)
        return;

    switch (_saveShared->saveState)
    {
        case GBA_SAVE_STATE_CLEAN:
        {
            break;
        }
        case GBA_SAVE_STATE_DIRTY:
        {
            _saveShared->saveState = GBA_SAVE_STATE_WAIT;
            _saveWaitCounter = _saveShared->saveDataSize == 0 ? FILE_SYNC_WAIT_FRAMES : SAVE_WAIT_FRAMES;
            break;
        }
        case GBA_SAVE_STATE_WAIT:
        {
            if (--_saveWaitCounter == 0)
            {
                _saveShared->saveState = GBA_SAVE_STATE_WRITE;
            }
            break;
        }
        case GBA_SAVE_STATE_WRITE:
        {
            // arm9 will set the state back to GBA_SAVE_STATE_CLEAN
            break;
        }
    }
}

bool GbaSaveIpcService::FlushSaveIfDirty()
{
    bool saveIsClean;
    if (!_saveShared)
    {
        saveIsClean = true;
    }
    else
    {
        saveIsClean = false;
        switch (_saveShared->saveState)
        {
            case GBA_SAVE_STATE_CLEAN:
            {
                saveIsClean = true;
                break;
            }
            case GBA_SAVE_STATE_DIRTY:
            case GBA_SAVE_STATE_WAIT:
            {
                // force write
                _saveShared->saveState = GBA_SAVE_STATE_WRITE;
                break;
            }
            case GBA_SAVE_STATE_WRITE:
            {
                // keep waiting for write to end
                break;
            }
        }
    }

    return saveIsClean;
}
