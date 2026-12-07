#pragma once

#define SIO_TRACE_CHANNEL 20
#define SIO_TRACE_REQUEST 0
#define SIO_TRACE_SAMPLE 32
#define SIO_TRACE_COMPLETED 36
#define SIO_TRACE_BYTES 64

#ifndef __ASSEMBLER__
#include <stddef.h>

// ARM7 owns the first line. ARM9 owns the second line.
struct alignas(32) SioTraceMailbox
{
    volatile u32 request;
    volatile u32 probeRequest;
    alignas(32) volatile u32 sample;
    volatile u32 completed;
    volatile u32 probeAck;
    volatile u32 rubyPatchInstalled;
    volatile u32 rubyHookMask;
};
static_assert(offsetof(SioTraceMailbox, request) == SIO_TRACE_REQUEST);
static_assert(offsetof(SioTraceMailbox, sample) == SIO_TRACE_SAMPLE);
static_assert(offsetof(SioTraceMailbox, completed) == SIO_TRACE_COMPLETED);
static_assert(sizeof(SioTraceMailbox) == SIO_TRACE_BYTES);

#ifdef ARM9
extern "C" SioTraceMailbox gSioTrace;
#endif
#endif
