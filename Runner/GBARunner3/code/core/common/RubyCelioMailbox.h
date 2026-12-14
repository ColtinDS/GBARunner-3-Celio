#pragma once

#include "RubyWire.h"

constexpr unsigned RubyIpcChannel = 21;
constexpr unsigned RubyCommandQueue = 32;
constexpr unsigned RubySendWindow = 8;

struct alignas(32) RubyMailboxSlot {
    volatile uint32_t version;
    alignas(32) RubyPacket packet;
};

struct RubyMailbox {
    RubyMailboxSlot fromPc;
    RubyMailboxSlot fromDs;
    alignas(32) uint16_t commands[RubyCommandQueue][8];
    alignas(32) uint16_t peerCommands[RubySendWindow][RubyPeerWords];
    // Separate cache lines for the ARM9 request and the ARM7 acknowledgment.
    alignas(32) volatile uint32_t radioRequest;
    alignas(32) volatile uint32_t radioActive;
};
static_assert(sizeof(RubyMailboxSlot) == 64);

inline void rubyMemoryBarrier()
{
    asm volatile("" ::: "memory");
}

#ifdef ARM9
extern "C" RubyMailbox gRubyMailbox;
#endif
