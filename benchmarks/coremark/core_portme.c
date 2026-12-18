/* Bare-metal CoreMark port for SpecHDL RISC-V CPUs (no CSRs, cycle markers via RAM). */
#include <stdarg.h>
#include "coremark.h"
#include "core_portme.h"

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

/* Exported symbols observed by the Cocotb testbench (zero CSR dependency):
 * - coremark_mark: written with 1 in start_time(), 2 in stop_time().
 * - coremark_crcs[0..4]: seedcrc, crclist, crcmatrix, crcstate, crcfinal.
 * - tohost: written with 1 (PASS) or 3 (FAIL) in portable_fini().
 */
volatile ee_u32 coremark_mark = 0;
volatile ee_u32 coremark_crcs[5] = {0, 0, 0, 0, 0};
volatile ee_u32 coremark_iterations = ITERATIONS;
static volatile ee_u32 coremark_validated = 0;
static volatile ee_u32 coremark_errors = 0;

extern volatile ee_u32 tohost[2];

#define EE_TICKS_PER_SEC 1

void start_time(void)
{
    coremark_mark = 1;
}

void stop_time(void)
{
    coremark_mark = 2;
}

CORE_TICKS get_time(void)
{
    /* Return >= 10 ticks so core_main.c's 10-second wall-clock check does not
     * flag an error during RTL simulation; true cycle count is measured
     * cycle-accurately by the testbench between coremark_mark=1 and 2. */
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
    p->portable_id = 1;
}

void portable_fini(core_portable *p)
{
    ee_u32 code = (coremark_validated && !coremark_errors) ? 1u : 3u;
    p->portable_id = 0;
    tohost[0] = code;
    tohost[1] = 0u;
    for (;;) {
        __asm__ volatile("jal zero, .");
    }
}
