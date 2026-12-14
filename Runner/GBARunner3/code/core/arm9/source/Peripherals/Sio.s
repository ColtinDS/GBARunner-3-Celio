.section ".itcm", "ax"
.altmacro

#include "AsmMacros.inc"
#include "GbaIoRegOffsets.h"
#include "SioTraceMailbox.h"

arm_func emu_regSioCntSioMultiSendStore32
    ldr r11,= (emu_ioRegisters + GBA_REG_OFFS_SIOMULTI_SEND)
    mov r12, r9, ror #16
    strh r12, [r11]
    mov r9, r12, lsr #16

arm_func emu_regSioCntStore16
    ldr r11,= (emu_ioRegisters + GBA_REG_OFFS_SIOCNT)
    ldrh r10, [r11, #(GBA_REG_OFFS_RCNT - GBA_REG_OFFS_SIOCNT)]
    and r12, r9, #0x3000
    and r10, r10, #0xC000
    orr r10, r10, r12
    mov r10, r10, lsr #12
    cmp r10, #8
        andlo r10, r10, #3
        andhs r10, r10, #0xC
    cmp r10, #2
        bhs regSioCntStore16_multi

    // normal mode
    orr r9, r9, #(1 << 2) // SI
    and r12, r9, #0x81
    cmp r12, #0x81
        bne regSioCntStore16_end
    bic r9, r9, #0x80
    strh r9, [r11]
    tst r9, #0x4000 // irq
        bxeq lr
    ldr r12,= vm_emulatedIfImeIe
    ldr r10, [r12]
    orr r10, r10, #(1 << 7) // SIO IRQ
    str r10, [r12]
    b emu_updateIrqs

regSioCntStore16_multi:
    ldreq pc, =emu_sioTraceMultiStore

regSioCntStore16_end:
    strh r9, [r11]
    bx lr

// Keep the trace sampler out of the fixed-size ITCM.
.section ".text.emu_sioTraceMultiStore", "ax"
arm_func emu_sioTraceMultiStore
    ldrh r12, [r11, #(GBA_REG_OFFS_SIOMULTI_SEND - GBA_REG_OFFS_SIOCNT)]
    orr r12, r12, r9, lsl #16
    bic r9, r9, #0x7C
    orr r9, r9, #0xC
    strh r9, [r11]

    // Answer one ARM7 trace request without touching emulated link state.
    ldr r11, =gSioTrace
    mcr p15, 0, r11, c7, c6, 1
    ldr r10, [r11, #SIO_TRACE_REQUEST]
    cmp r10, #0
    bxeq lr
    ldr r9, [r11, #SIO_TRACE_COMPLETED]
    cmp r9, r10
    bxeq lr
    str r12, [r11, #SIO_TRACE_SAMPLE]
    str r10, [r11, #SIO_TRACE_COMPLETED]
    add r11, r11, #SIO_TRACE_SAMPLE
    mcr p15, 0, r11, c7, c10, 1
    mcr p15, 0, r11, c7, c10, 4
    bx lr

.section ".ewram.bss.sioTrace", "aw", %nobits
.balign 32
.global gSioTrace
gSioTrace:
    .space SIO_TRACE_BYTES
