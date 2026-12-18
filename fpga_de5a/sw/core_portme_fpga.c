/* Bare-metal CoreMark port for SpecHDL Golden Top-Level on DE5a-Net FPGA.
 * Zero CSR dependency: uses hardware MMIO cycle counter at 0x0002_0000 and
 * exports all 5 CRCs + cycle count in fixed RAM mailbox at 0x0001_0000.
 */
#include <stdarg.h>
#include "coremark.h"
#include "core_portme.h"

#define MMIO_CYCLE_LO (*(volatile ee_u32 *)0x00020000u)
#define MMIO_CYCLE_HI (*(volatile ee_u32 *)0x00020004u)
#define MMIO_MARK     (*(volatile ee_u32 *)0x00020008u)
#define MMIO_TOHOST   (*(volatile ee_u32 *)0x0002000Cu)

#define MAILBOX_MAGIC 0xC0DE5A01u

typedef struct {
    ee_u32 magic;
    ee_u32 tohost;
    ee_u32 iterations;
    ee_u32 cycles_lo;
    ee_u32 cycles_hi;
    ee_u32 crcs[5];
    ee_u32 validated;
    ee_u32 errors;
    ee_u32 reserved[4];
} fpga_mailbox_t;

__attribute__((section(".mailbox")))
volatile fpga_mailbox_t fpga_mailbox;

#if VALIDATION_RUN
volatile ee_s32 seed1_volatile = 0x3415;
volatile ee_s32 seed2_volatile = 0x3415;
volatile ee_s32 seed3_volatile = 0x66;
#endif
#if PERFORMANCE_RUN
volatile ee_s32 seed1_volatile = 0x0;
volatile ee_s32 seed2_volatile = 0x0;
volatile ee_s32 seed3_volatile = 0x66;
#endif
#if PROFILE_RUN
volatile ee_s32 seed1_volatile = 0x8;
volatile ee_s32 seed2_volatile = 0x8;
volatile ee_s32 seed3_volatile = 0x8;
#endif
volatile ee_s32 seed4_volatile = ITERATIONS;
volatile ee_s32 seed5_volatile = 0;

static volatile ee_u32 coremark_crcs[5] = {0, 0, 0, 0, 0};
static volatile ee_u32 coremark_validated = 0;
static volatile ee_u32 coremark_errors = 0;
static volatile ee_u32 measured_cycles_lo = 0;
static volatile ee_u32 measured_cycles_hi = 0;

#define EE_TICKS_PER_SEC 1

void start_time(void)
{
    MMIO_MARK = 1u;
}

void stop_time(void)
{
    MMIO_MARK = 2u;
    measured_cycles_lo = MMIO_CYCLE_LO;
    measured_cycles_hi = MMIO_CYCLE_HI;
}

CORE_TICKS get_time(void)
{
    return 10;
}

secs_ret time_in_secs(CORE_TICKS ticks)
{
    return (secs_ret)(ticks / EE_TICKS_PER_SEC);
}

ee_u32 default_num_contexts = 1;

static int str_starts_with(const char *s, const char *prefix)
{
    while (*prefix) {
        if (*s++ != *prefix++) {
            return 0;
        }
    }
    return 1;
}

int ee_printf(const char *fmt, ...)
{
    va_list ap;
    va_start(ap, fmt);
    if (str_starts_with(fmt, "Correct operation validated")) {
        coremark_validated = 1;
    } else if (str_starts_with(fmt, "Errors detected")) {
        coremark_errors = 1;
    } else if (str_starts_with(fmt, "seedcrc")) {
        coremark_crcs[0] = (ee_u32)va_arg(ap, unsigned int);
    } else if (str_starts_with(fmt, "[%d]crclist")) {
        (void)va_arg(ap, int);
        coremark_crcs[1] = (ee_u32)va_arg(ap, unsigned int);
    } else if (str_starts_with(fmt, "[%d]crcmatrix")) {
        (void)va_arg(ap, int);
        coremark_crcs[2] = (ee_u32)va_arg(ap, unsigned int);
    } else if (str_starts_with(fmt, "[%d]crcstate")) {
        (void)va_arg(ap, int);
        coremark_crcs[3] = (ee_u32)va_arg(ap, unsigned int);
    } else if (str_starts_with(fmt, "[%d]crcfinal")) {
        (void)va_arg(ap, int);
        coremark_crcs[4] = (ee_u32)va_arg(ap, unsigned int);
    }
    va_end(ap);
    return 0;
}

void portable_init(core_portable *p, int *argc, char *argv[])
{
    (void)argc;
    (void)argv;
    fpga_mailbox.magic = 0u;
    fpga_mailbox.tohost = 0u;
    fpga_mailbox.iterations = ITERATIONS;
    p->portable_id = 1;
}

void portable_fini(core_portable *p)
{
    ee_u32 code = (coremark_validated && !coremark_errors) ? 1u : 3u;
    p->portable_id = 0;

    fpga_mailbox.iterations = ITERATIONS;
    fpga_mailbox.cycles_lo = measured_cycles_lo;
    fpga_mailbox.cycles_hi = measured_cycles_hi;
    for (int i = 0; i < 5; i++) {
        fpga_mailbox.crcs[i] = coremark_crcs[i];
    }
    fpga_mailbox.validated = coremark_validated;
    fpga_mailbox.errors = coremark_errors;
    fpga_mailbox.tohost = code;
    fpga_mailbox.magic = MAILBOX_MAGIC;

    MMIO_TOHOST = code;

    for (;;) {
        __asm__ volatile("jal zero, .");
    }
}
