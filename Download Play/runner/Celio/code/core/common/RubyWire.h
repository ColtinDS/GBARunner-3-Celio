#pragma once

#include <stdint.h>

constexpr uint16_t RubyFromDs = 0x3144; // D1
constexpr uint16_t RubyFromPc = 0x3150; // P1

enum RubyGameFlags : uint16_t {
    RubyReady = 1, RubyConnected = 2, RubyClosed = 4, RubyOverflow = 8,
    RubyPeerWindow = 16, RubyReopen = 32, RubyMultiPeer = 64
};

enum RubyBridgeFlags : uint16_t {
    RubySeatAssigned = 1, RubySeatLow = 2, RubyStart = 4,
    RubyPermit = 8, RubyLinked = 16, RubyStopped = 32, RubyRestart = 64,
    // Bits 7–8 store player count minus two. Bit 9 is the high bit of the seat.
    RubyPlayerCountMask = 3 << 7, RubySeatHigh = 1 << 9
};

constexpr unsigned RubyMaxPlayers = 4;
constexpr unsigned RubyPeerWords = (RubyMaxPlayers - 1) * 8;

constexpr unsigned rubyPlayerCount(uint16_t flags)
{
    return 2 + ((flags & RubyPlayerCountMask) >> 7);
}

constexpr unsigned rubyPlayerSeat(uint16_t flags)
{
    return ((flags & RubySeatLow) >> 1) | ((flags & RubySeatHigh) >> 8);
}

constexpr uint32_t rubyNextEpoch(uint32_t epoch)
{
    return epoch == UINT32_MAX ? 1u : epoch + 1u;
}

struct RubyPacket {
    uint16_t magic;
    uint16_t flags;
    uint32_t epoch;
    uint32_t sequence;
    uint32_t acknowledgment;
    uint16_t words[8];
};
static_assert(sizeof(RubyPacket) == 32);

// Three peer commands in seat order, omitting the DS player's seat.
struct RubyPeerPacket {
    RubyPacket first;
    uint16_t extraWords[RubyPeerWords - 8];
};
static_assert(sizeof(RubyPeerPacket) == 64);
