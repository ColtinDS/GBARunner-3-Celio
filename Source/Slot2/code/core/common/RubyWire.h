#pragma once

#include <stdint.h>

constexpr uint16_t RubyFromDs = 0x3144; // D1
constexpr uint16_t RubyFromPc = 0x3150; // P1

enum RubyGameFlags : uint16_t {
    RubyReady = 1, RubyConnected = 2, RubyClosed = 4, RubyOverflow = 8,
    RubyPeerWindow = 16, RubyReopen = 32
};

enum RubyBridgeFlags : uint16_t {
    RubySeatAssigned = 1, RubyChild = 2, RubyStart = 4,
    RubyPermit = 8, RubyLinked = 16, RubyStopped = 32, RubyRestart = 64
};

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
