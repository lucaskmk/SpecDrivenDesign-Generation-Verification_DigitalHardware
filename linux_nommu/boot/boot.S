/* Minimal M-mode bootloader for SpecHDL DE5a-Net Linux NOMMU (ROM_I @ 0x0000_0000).
 *
 * Protocol over altera_avalon_jtag_uart (0x1000_0000):
 *   1. Waits for DDR4B calibration (SYS_CTRL+0x10: cal_ok=1, si5340_done=1).
 *   2. Prints "SpecHDL-BOOT\n" on JTAG-UART.
 *   3. Receives magic 0x4C494E58 ("LINX"), kernel_size (u32 LE), dtb_size (u32 LE).
 *   4. Writes kernel bytes to 0x8000_0000 and DTB bytes to 0x8100_0000.
 *   5. Prints "BOOT!\n", executes fence.i, sets a0=0, a1=0x8100_0000, jumps to 0x8000_0000.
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

    /* Print banner */
    la      a0, msg_ready
    jal     ra, uart_puts

    /* Wait for magic "LINX" (0x4C494E58) */
    li      t3, 0x4C494E58
2:
    jal     ra, uart_get_u32
    bne     a0, t3, 2b

    /* Receive kernel_size and dtb_size */
    jal     ra, uart_get_u32
    mv      s0, a0          /* s0 = kernel_size */
    jal     ra, uart_get_u32
    mv      s1, a0          /* s1 = dtb_size */

    /* Receive kernel to 0x8000_0000 */
    li      s2, 0x80000000
    mv      s3, s0
3:
    beqz    s3, 4f
    jal     ra, uart_getc
    sb      a0, 0(s2)
    addi    s2, s2, 1
    addi    s3, s3, -1
    j       3b

    /* Receive DTB to 0x8100_0000 */
4:
    li      s2, 0x81000000
    mv      s3, s1
5:
    beqz    s3, 6f
    jal     ra, uart_getc
    sb      a0, 0(s2)
    addi    s2, s2, 1
    addi    s3, s3, -1
    j       5b

6:
    la      a0, msg_boot
    jal     ra, uart_puts
    fence.i
    li      a0, 0           /* mhartid = 0 */
    li      a1, 0x81000000  /* dtb address */
    li      t0, 0x80000000  /* kernel entry */
    jr      t0

/* a0 = byte read (blocking) */
uart_getc:
    li      t0, 0x10000000
1:
    lw      t1, 0(t0)
    li      t2, 0x8000
    and     t2, t1, t2      /* RVALID bit 15 */
    beqz    t2, 1b
    andi    a0, t1, 0xFF
    ret

/* a0 = u32 little-endian read (blocking) */
uart_get_u32:
    addi    sp, sp, -16
    sw      ra, 12(sp)
    sw      s4, 8(sp)
    sw      s5, 4(sp)
    jal     ra, uart_getc
    mv      s4, a0
    jal     ra, uart_getc
    slli    a0, a0, 8
    or      s4, s4, a0
    jal     ra, uart_getc
    slli    a0, a0, 16
    or      s4, s4, a0
    jal     ra, uart_getc
    slli    a0, a0, 24
    or      a0, s4, a0
    lw      s5, 4(sp)
    lw      s4, 8(sp)
    lw      ra, 12(sp)
    addi    sp, sp, 16
    ret

/* a0 = char to write (blocking) */
uart_putc:
    li      t0, 0x10000000
1:
    lw      t1, 4(t0)       /* CTRL register: WSPACE in bits 31:16 */
    srli    t1, t1, 16
    beqz    t1, 1b
    sw      a0, 0(t0)
    ret

/* a0 = null-terminated string */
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
    .asciz "\r\nSpecHDL-BOOT ready\r\n"
msg_boot:
    .asciz "BOOT!\r\n"
