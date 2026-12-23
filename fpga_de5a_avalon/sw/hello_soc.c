/* Bare-metal SoC test for SpecHDL Avalon-MM + DDR4B on DE5a-Net (Arria 10).
 * Tests:
 *   1. On-chip RAM byte/halfword/word integrity
 *   2. RISC-V CLINT mtime / mtimecmp / msip
 *   3. DDR4B calibration (wait for cal_success) + word/byte/halfword/stride memtest
 *   4. JTAG-UART TX banner + results
 *   5. Mailbox at 0x0001_0000 + SYS_CTRL TOHOST=1 (PASS) / 3 (FAIL)
 */
#include <stdint.h>

#define CLINT_MSIP        (*(volatile uint32_t *)0x02000000u)
#define CLINT_MTIMECMP_LO (*(volatile uint32_t *)0x02004000u)
#define CLINT_MTIMECMP_HI (*(volatile uint32_t *)0x02004004u)
#define CLINT_MTIME_LO    (*(volatile uint32_t *)0x0200BFF8u)

#define JTAG_UART_DATA    (*(volatile uint32_t *)0x10000000u)
#define JTAG_UART_CTRL    (*(volatile uint32_t *)0x10000004u)

#define SYS_CYCLE_LO      (*(volatile uint32_t *)0x20000000u)
#define SYS_MARK          (*(volatile uint32_t *)0x20000008u)
#define SYS_TOHOST        (*(volatile uint32_t *)0x2000000Cu)
#define SYS_DDR_STATUS    (*(volatile uint32_t *)0x20000010u)

#define DDR4_BASE         0x80000000u
#define MAILBOX_MAGIC     0xA7A45A01u

typedef struct {
    uint32_t magic;
    uint32_t tohost;
    uint32_t ram_ok;
    uint32_t clint_ok;
    uint32_t ddr_status;
    uint32_t ddr_ok;
    uint32_t ddr_words_tested;
    uint32_t ddr_fail_addr;
    uint32_t ddr_fail_got;
    uint32_t mtime_delta;
    uint32_t cycles;
    uint32_t uart_sent;
    uint32_t reserved[4];
} soc_mailbox_t;

__attribute__((section(".mailbox")))
volatile soc_mailbox_t mailbox;

static uint32_t uart_tx_count = 0;

static void uart_putc(char c) {
    for (uint32_t tries = 0; tries < 2000; tries++) {
        if ((JTAG_UART_CTRL >> 16) != 0) {
            JTAG_UART_DATA = (uint32_t)(uint8_t)c;
            uart_tx_count++;
            return;
        }
    }
}

static void uart_puts(const char *s) {
    while (*s) uart_putc(*s++);
}

static void uart_puthex(uint32_t v) {
    static const char hex[] = "0123456789ABCDEF";
    uart_puts("0x");
    for (int i = 28; i >= 0; i -= 4) uart_putc(hex[(v >> i) & 0xFu]);
}

static uint32_t test_ram(void) {
    volatile uint32_t *w = (volatile uint32_t *)0x00010800u;
    volatile uint16_t *h = (volatile uint16_t *)0x00010800u;
    volatile uint8_t  *b = (volatile uint8_t  *)0x00010800u;
    w[0] = 0x11223344u; if (w[0] != 0x11223344u) return 0;
    b[1] = 0xAAu;       if (w[0] != 0x1122AA44u) return 0;
    h[1] = 0xBEEFu;     if (w[0] != 0xBEEFAA44u) return 0;
    b[3] = 0x5Au;       if (w[0] != 0x5AEFAA44u) return 0;
    return 1;
}

static uint32_t test_ddr4(uint32_t *tested, uint32_t *fail_addr, uint32_t *fail_got) {
    /* 1. Wait up to ~1s (at 50 MHz) for SI5340B + DDR4B EMIF calibration */
    uint32_t t_start = CLINT_MTIME_LO;
    uint32_t st = 0;
    while ((CLINT_MTIME_LO - t_start) < 50000000u) {
        st = SYS_DDR_STATUS;
        if (st & 0x1u) break;       /* cal_success */
        if (st & 0x2u) return 0u;   /* cal_fail */
    }
    if ((st & 0x1u) == 0u) return 0u;

    /* 2. Byte/halfword/word test at DDR4_BASE */
    volatile uint32_t *w = (volatile uint32_t *)DDR4_BASE;
    volatile uint16_t *h = (volatile uint16_t *)DDR4_BASE;
    volatile uint8_t  *b = (volatile uint8_t  *)DDR4_BASE;
    w[0] = 0x12345678u;
    b[1] = 0xABu;
    h[1] = 0xCAFEu;
    uint32_t got = w[0];
    if (got != 0xCAFEAB78u) {
        *fail_addr = DDR4_BASE;
        *fail_got = got;
        return 0u;
    }

    /* 3. Address-uniqueness test across 16 MB (stride 4 KB, 4096 words + 256 contiguous) */
    uint32_t count = 0;
    for (uint32_t i = 0; i < 256u; i++) {
        uint32_t addr = DDR4_BASE + 0x100u + (i << 2);
        uint32_t pat = 0xA5A50000u ^ (addr + (i << 8));
        *(volatile uint32_t *)addr = pat;
    }
    for (uint32_t i = 0; i < 256u; i++) {
        uint32_t addr = DDR4_BASE + 0x100u + (i << 2);
        uint32_t pat = 0xA5A50000u ^ (addr + (i << 8));
        uint32_t v = *(volatile uint32_t *)addr;
        count++;
        if (v != pat) {
            *fail_addr = addr;
            *fail_got = v;
            *tested = count;
            return 0u;
        }
    }
    for (uint32_t i = 0; i < 4096u; i++) {
        uint32_t addr = DDR4_BASE + (i << 12); /* 0..16 MB */
        uint32_t pat = 0x5A3C0000u ^ addr;
        *(volatile uint32_t *)addr = pat;
    }
    for (uint32_t i = 0; i < 4096u; i++) {
        uint32_t addr = DDR4_BASE + (i << 12);
        uint32_t pat = 0x5A3C0000u ^ addr;
        uint32_t v = *(volatile uint32_t *)addr;
        count++;
        if (v != pat) {
            *fail_addr = addr;
            *fail_got = v;
            *tested = count;
            return 0u;
        }
    }
    *tested = count;
    return 1u;
}

int main(void) {
    mailbox.magic = 0;
    mailbox.tohost = 0;
    mailbox.ddr_ok = 0;
    mailbox.ddr_fail_addr = 0;
    mailbox.ddr_fail_got = 0;

    SYS_MARK = 1u;

    uint32_t ram_ok = test_ram();

    uint32_t t0 = CLINT_MTIME_LO;
    CLINT_MTIMECMP_HI = 0u;
    CLINT_MTIMECMP_LO = t0 + 500u;
    while (CLINT_MTIME_LO < (t0 + 500u)) {}
    uint32_t delta = CLINT_MTIME_LO - t0;
    CLINT_MSIP = 1u;
    uint32_t msip_rd = CLINT_MSIP & 1u;
    CLINT_MSIP = 0u;
    uint32_t clint_ok = (delta >= 500u && msip_rd == 1u && (CLINT_MSIP & 1u) == 0u) ? 1u : 0u;

    uint32_t ddr_tested = 0, ddr_faddr = 0, ddr_fgot = 0;
    uint32_t ddr_ok = test_ddr4(&ddr_tested, &ddr_faddr, &ddr_fgot);
    uint32_t ddr_st = SYS_DDR_STATUS;

    SYS_MARK = 2u;
    uint32_t cycles = SYS_CYCLE_LO;

    uart_puts("\r\nDE5a-Net Avalon-MM + DDR4B\r\n");
    uart_puts("DDR4B: "); uart_puts(ddr_ok ? "PASS " : "FAIL ");
    uart_puthex(ddr_st); uart_puts("\r\n");

    uint32_t pass = (ram_ok && clint_ok && ddr_ok) ? 1u : 3u;
    mailbox.ram_ok = ram_ok;
    mailbox.clint_ok = clint_ok;
    mailbox.ddr_status = ddr_st;
    mailbox.ddr_ok = ddr_ok;
    mailbox.ddr_words_tested = ddr_tested;
    mailbox.ddr_fail_addr = ddr_faddr;
    mailbox.ddr_fail_got = ddr_fgot;
    mailbox.mtime_delta = delta;
    mailbox.cycles = cycles;
    mailbox.uart_sent = uart_tx_count;
    mailbox.tohost = pass;
    mailbox.magic = MAILBOX_MAGIC;

    SYS_TOHOST = pass;
    for (;;) { __asm__ volatile("jal zero, ."); }
}
