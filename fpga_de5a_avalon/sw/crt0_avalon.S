/* Bare-metal startup for SpecHDL Avalon-MM SoC on DE5a-Net (RV32I pure).
 *   ROM      : 0x0000_0000 .. 0x0000_FFFF (64 KB)
 *   RAM      : 0x0001_0000 .. 0x0001_FFFF (64 KB)
 *   CLINT    : 0x0200_0000 .. 0x0200_FFFF
 *   JTAGUART : 0x1000_0000 .. 0x1000_0007
 *   SYS_CTRL : 0x2000_0000 .. 0x2000_001F
 */
    .section .text.init, "ax", @progbits
    .global _start
_start:
    la sp, __stack_top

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

    li t0, 0x2000000C
    li t1, 3
    sw t1, 0(t0)
5:
    jal zero, 5b
