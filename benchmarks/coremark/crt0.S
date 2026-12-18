/* Bare-metal startup for SpecHDL RISC-V CPUs (reset PC = 0x00000000, no CSRs). */
    .section .text.init, "ax", @progbits
    .global _start
_start:
    la sp, __stack_top
    /* Zero .bss */
    la t0, __bss_start
    la t1, __bss_end
1:
    bgeu t0, t1, 2f
    sw zero, 0(t0)
    addi t0, t0, 4
    j 1b
2:
    call main
    /* Fallback: if portable_fini did not write tohost, signal FAIL (3). */
    la t0, tohost
    li t1, 3
    sw t1, 0(t0)
3:
    jal zero, 3b

    .section .tohost, "aw", @progbits
    .balign 8
    .global tohost
tohost:
    .dword 0
    .balign 8
    .global fromhost
fromhost:
    .dword 0
