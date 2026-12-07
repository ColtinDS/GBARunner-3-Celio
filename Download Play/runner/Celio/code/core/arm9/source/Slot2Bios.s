    .section .rodata.gEmbeddedSlot2Bios, "a", %progbits
    .balign 4
    .global gEmbeddedSlot2Bios
    .type gEmbeddedSlot2Bios, %object
gEmbeddedSlot2Bios:
    @ build.py replaces this 16 KiB region after compiling the runner.
    .ascii "DSGBALink BIOS placeholder v1"
    .zero 16384 - (. - gEmbeddedSlot2Bios)
    .size gEmbeddedSlot2Bios, . - gEmbeddedSlot2Bios
    .if . - gEmbeddedSlot2Bios != 16384
    .error "The BIOS placeholder must be exactly 16384 bytes"
    .endif
