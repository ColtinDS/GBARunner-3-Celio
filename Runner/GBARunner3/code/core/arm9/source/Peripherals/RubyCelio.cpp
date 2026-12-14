#include "common.h"
#include "cp15.h"
#include "RubyCelioMailbox.h"
#include "RubyCelio.h"
#include <string.h>

extern "C" {
[[gnu::section(".ewram.bss")]] RubyMailbox gRubyMailbox;
}

namespace {

struct GameLink {
    RubyPacket input, output;
    bool sentIdle;
    bool leaving;
    u8 closeMask;
    bool readyRequested, connectRequested;
    bool waitingForRadio, reconnecting;
    u32 radioId;
    u8 gameState;
};

[[gnu::section(".celio.state")]] GameLink link;

void requestRadio(u32 id)
{
    gRubyMailbox.radioRequest = id;
    dc_flushRange(const_cast<const u32*>(&gRubyMailbox.radioRequest), sizeof(u32));
    dc_drainWriteBuffer();
}

void closeLink()
{
    link.output.flags = RubyClosed;
    link.gameState = 0;
    link.waitingForRadio = false;
    link.readyRequested = false;
    link.reconnecting = false;
    requestRadio(0);
}

bool readPc(RubyPacket& packet)
{
    auto& slot = gRubyMailbox.fromPc;
    dc_invalidateRange(&slot, sizeof(slot));
    const u32 first = slot.version;
    if (first & 1u)
        return false;
    rubyMemoryBarrier();
    packet = slot.packet;
    rubyMemoryBarrier();
    dc_invalidateLine(&slot);
    return first == slot.version;
}

void publish()
{
    auto& slot = gRubyMailbox.fromDs;
    const u32 version = slot.version;
    slot.version = version + 1;
    dc_flushRange(&slot, 32);
    dc_drainWriteBuffer();
    slot.packet = link.output;
    dc_flushRange(&slot.packet, sizeof(slot.packet));
    dc_drainWriteBuffer();
    slot.version = version + 2;
    dc_flushRange(&slot, 32);
    dc_drainWriteBuffer();
}

void newEpoch(u32 epoch)
{
    link.output = {};
    link.output.magic = RubyFromDs;
    link.output.epoch = epoch;
    link.sentIdle = false;
    link.closeMask = 0;
    link.leaving = false;
    link.connectRequested = false;
    link.gameState = 0;
    publish();
}

void queueCommand(const u16* words)
{
    if (link.output.sequence - link.input.acknowledgment >= RubyCommandQueue)
    {
        closeLink();
        link.output.flags |= RubyOverflow;
        return;
    }
    auto& command = gRubyMailbox.commands[link.output.sequence % RubyCommandQueue];
    memcpy(command, words, sizeof(command));
    // Commit the command before publishing the newest sequence to ARM7.
    dc_flushRange(command, sizeof(command));
    dc_drainWriteBuffer();
    ++link.output.sequence;
}

} // namespace

void rubyCelioDisableSerial()
{
    if (link.output.epoch && (link.output.flags & RubyConnected))
    {
        const unsigned active = (1u << rubyPlayerCount(link.input.flags)) - 1;
        const bool reopen = (link.closeMask & active) == active && !link.leaving;
        if (reopen)
        {
            link.output.flags = RubyReopen;
            link.gameState = 0;
            link.readyRequested = false;
            link.reconnecting = true;
        }
        else
            closeLink();
        publish();
    }
    else if (gRubyMailbox.radioRequest && !link.reconnecting)
    {
        closeLink();
        if (link.output.epoch)
            publish();
    }
}

u32 rubyCelioLinkStep(u32* regs, u32 linkAddress, bool receiveByWord, bool& handled)
{
    RubyPacket input{};
    if (readPc(input))
        link.input = input;

    auto* advance = reinterpret_cast<volatile u8*>(regs[0]);
    const u8 request = *advance;
    const bool start = request == 1 && !gRubyMailbox.radioRequest &&
        (!link.output.epoch || (link.output.flags & RubyClosed));
    if (start)
    {
        link.output = {};
        link.waitingForRadio = true;
        link.readyRequested = true;
        link.radioId = rubyNextEpoch(link.radioId);
        requestRadio(link.radioId);
    }

    handled = link.waitingForRadio || link.output.epoch;
    if (!handled)
        return 0;
    *advance = 0;

    if (link.waitingForRadio)
    {
        if (request == 2)
        {
            closeLink();
            return 0;
        }
        auto& active = gRubyMailbox.radioActive;
        dc_invalidateLine(const_cast<u32*>(&active));
        rubyMemoryBarrier();
        if (active != link.radioId || !link.input.epoch)
            return 0;
        link.waitingForRadio = false;
    }
    if (!link.input.epoch)
    {
        closeLink();
        link.output = {};
        return 0;
    }
    if (link.input.epoch != link.output.epoch)
        newEpoch(link.input.epoch);

    const u16 pcFlags = link.input.flags;
    auto* send = reinterpret_cast<volatile u16*>(regs[1]);
    auto* receive = reinterpret_cast<volatile u16*>(regs[2]);
    auto* game = reinterpret_cast<volatile u8*>(linkAddress);
    const RubyPacket previous = link.output;
    const bool started = (pcFlags & (RubySeatAssigned | RubyStart)) == (RubySeatAssigned | RubyStart);
    const unsigned seat = rubyPlayerSeat(pcFlags);
    const unsigned players = rubyPlayerCount(pcFlags);
    const bool child = seat != 0;

    if (!link.output.epoch || (pcFlags & RubyStopped) || request == 2)
    {
        closeLink();
    }
    else if (link.output.flags & RubyReopen)
    {
        // Ruby can request its next handshake while transport still drains the old one.
        link.readyRequested |= request == 1;
    }
    else if (!(link.output.flags & RubyClosed))
    {
        if (link.gameState < 2)
        {
            link.readyRequested |= request == 1;
            link.gameState = link.readyRequested ? 2 : 1;
            if (link.readyRequested)
            {
                link.output.flags = RubyReady;
                link.readyRequested = false;
            }
        }
        else if (link.gameState == 2)
        {
            link.connectRequested |= request == 1;
            if (started && (pcFlags & RubyPermit) && (child || link.connectRequested))
                link.output.flags = RubyReady | RubyConnected;
        }

        if ((link.output.flags & RubyConnected) && (pcFlags & RubyLinked))
        {
            link.gameState = 4;
            link.reconnecting = false;
        }
    }

    bool hasLocalCommand = false;
    bool receivedPeer = false;
    if (link.gameState == 4)
    {
        u16 own[8];
        for (unsigned i = 0; i < 8; ++i)
        {
            own[i] = send[i];
            hasLocalCommand |= own[i] != 0;
            send[i] = 0;
        }
        if (hasLocalCommand)
        {
            // Match Celio's idle held-key filtering. Keep releases and changed inputs.
            const bool idle = own[0] == 0xCAFE && own[1] == 0x11 &&
                !(own[2] | own[3] | own[4] | own[5] | own[6] | own[7]);
            if (!idle || !link.sentIdle)
                queueCommand(own);
            link.sentIdle = idle;
            if (own[0] == 0x5FFF)
                link.closeMask |= 1u << seat;
            link.leaving |= own[0] == 0xCAFE && own[1] == 0x17;
        }
        receivedPeer = link.input.sequence > link.output.acknowledgment;
        auto& peer = gRubyMailbox.peerCommands[link.output.acknowledgment % RubySendWindow];
        if (receivedPeer)
            dc_invalidateRange(peer, sizeof(peer));
        // Ruby stores each word across players. Emerald stores each player's packet contiguously.
        const unsigned playerStride = receiveByWord ? 1 : 8;
        const unsigned wordStride = receiveByWord ? 4 : 1;
        unsigned peerOffset = 0;
        for (unsigned player = 0; player < RubyMaxPlayers; ++player)
        {
            const u16* words = nullptr;
            if (player == seat)
                words = own;
            else if (receivedPeer && player < players)
            {
                words = peer + peerOffset;
                peerOffset += 8;
                if (words[0] == 0x5FFF)
                    link.closeMask |= 1u << player;
                link.leaving |= words[0] == 0xCAFE && words[1] == 0x17;
            }
            auto* row = receive + player * playerStride;
            for (unsigned i = 0; i < 8; ++i)
                row[i * wordStride] = words ? words[i] : 0;
        }
        if (receivedPeer)
            ++link.output.acknowledgment;
    }

    const bool present = link.gameState >= 2 && started;
    const unsigned localId = present ? seat : 0;
    const unsigned isMaster = present && !child ? 8u : 0u;
    game[0] = isMaster;
    game[1] = link.gameState;
    game[2] = localId;
    game[3] = present ? players : 0;
    // Ruby skips its field callbacks when its entire receive batch is empty.
    const bool receivedNothing = link.gameState == 4 && !hasLocalCommand && !receivedPeer;
    game[12] = receivedNothing;
    game[14] = link.gameState == 4 && !child;
    for (unsigned i = 15; i <= 19; ++i)
        game[i] = 0;

    if (memcmp(&previous, &link.output, sizeof(previous)) != 0)
        publish();
    return localId | (present ? players << 2 : 0u) | (isMaster ? 0x20u : 0u)
        | (link.gameState == 4 ? 0x40u : 0u) | (receivedNothing ? 0x100u : 0u);
}

int rubyCelioSeat()
{
    if (!link.output.epoch || link.gameState < 2 || !(link.input.flags & RubyStart))
        return -1;
    return rubyPlayerSeat(link.input.flags);
}
