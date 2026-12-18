/* Bare-metal startup for SpecHDL CPUs on DE5a-Net FPGA (RV32I pure, zero CSRs).
 * Memory map:
 *   ROM : 0x0000_0000 .. 0x0000_FFFF (64 KB) - .text.init, .text, .rodata, LMA(.data)
 *   RAM : 0x0001_0000 .. 0x0001_FFFF (64 KB) - .mailbox, .data, .bss, stack
 *   MMIO: 0x0002_0000 .. 0x0002_001F         - CYCLE_LO, CYCLE_HI, MARK, TOHOST
 */
    .section .text.init, "ax", @progbits
    .global _start
_start:
    /* Set stack pointer to top of 64 KB RAM (0x0002_0000) */
    la sp, __stack_top

    /* Copy .data from ROM (LMA) to RAM (VMA) */
    la t0, __data_lma
    la t1, __data_start
    la t2, __data_end
1:
    bgeu t1, t2, 2f
    lw t3, 0(t0)
    sw t3, 0(t1)
    addi t0, t0, 4
    addi t1, t1, 4
    j 1b

    /* Zero .bss in RAM */
2:
    la t0, __bss_start
    la t1, __bss_end
3:
    bgeu t0, t1, 4f
    sw zero, 0(t0)
    addi t0, t0, 4
    j 3b

4:
    call main

    /* Fallback if main returns without calling portable_fini: signal FAIL (3) */
    li t0, 0x0002000C
    li t1, 3
    sw t1, 0(t0)
5:
    jal zero, 5b
