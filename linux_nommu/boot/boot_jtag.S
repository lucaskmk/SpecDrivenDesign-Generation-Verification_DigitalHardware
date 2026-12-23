/* Ultra-fast M-mode bootloader for SpecHDL DE5a-Net Linux NOMMU.
 * Kernel (0x8000_0000) and DTB (0x8100_0000) are loaded directly into DDR4B
 * via Intel JTAG-to-Avalon-MM Master (system-console) in seconds.
 * Then host sends 'G' on JTAG-UART (or CPU waits here cleanly).
 */
    .section .text.boot, "ax"
    .globl _start
_start:
    la      sp, 0x0001FFF0
    csrw    mie, zero
    csrw    mstatus, zero

    /* Wait for DDR4B cal_ok (bit 0) and si5340_done (bit 2) */
    li      t0, 0x20000010
1:
    lw      t1, 0(t0)
    andi    t1, t1, 5
    li      t2, 5
    bne     t1, t2, 1b

    la      a0, msg_ready
    jal     ra, uart_puts

    /* Wait for 'G' (0x47) on JTAG-UART after system-console finishes loading DDR4B */
    li      t3, 0x47
2:
    jal     ra, uart_getc
    bne     a0, t3, 2b

    la      a0, msg_boot
    jal     ra, uart_puts
    fence.i
    li      a0, 0           /* mhartid = 0 */
    li      a1, 0x81000000  /* DTB in DDR4B */
    li      t0, 0x80000000  /* Linux Image in DDR4B */
    jr      t0

uart_getc:
    li      t0, 0x10000000
1:
    lw      t1, 0(t0)
    li      t2, 0x8000
    and     t2, t1, t2
    beqz    t2, 1b
    andi    a0, t1, 0xFF
    ret

uart_putc:
    li      t0, 0x10000000
1:
    lw      t1, 4(t0)
    srli    t1, t1, 16
    beqz    t1, 1b
    sw      a0, 0(t0)
    ret

uart_puts:
    addi    sp, sp, -16
    sw      ra, 12(sp)
    sw      s4, 8(sp)
    mv      s4, a0
1:
    lbu     a0, 0(s4)
    beqz    a0, 2f
    jal     ra, uart_putc
    addi    s4, s4, 1
    j       1b
2:
    lw      s4, 8(sp)
    lw      ra, 12(sp)
    addi    sp, sp, 16
    ret

    .section .rodata
msg_ready:
    .asciz "\r\nSpecHDL-BOOT ready (JTAG-Master)\r\n"
msg_boot:
    .asciz "BOOT!\r\n"
