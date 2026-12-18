/* ACT4 model macros for SpecHDL CPUs (specs/cpu.md contract).
 *
 * Compatible with spec-riscv-test/spec_riscv_test/tb_riscv.py:
 * - Reset PC is 0x00000000 (see link.ld).
 * - STANDARD_SM_SUPPORTED is deliberately NOT defined: SpecHDL RV32I/RV32IM
 *   cores implement no CSRs and no privileged trap state.
 * - RVMODEL_HALT_PASS writes 1 to `tohost` and halts on a self-loop.
 * - RVMODEL_HALT_FAIL writes 3 (odd != 1) to `tohost` and halts on a self-loop.
 */
#ifndef _RVMODEL_MACROS_H
#define _RVMODEL_MACROS_H

#define RVMODEL_DATA_SECTION \
    .pushsection .tohost, "aw", @progbits; \
    .balign 8; .global tohost; tohost: .dword 0; \
    .balign 8; .global fromhost; fromhost: .dword 0; \
    .popsection

/* Termination: write HTIF tohost (1 = PASS, 3 = FAIL) detected by tb_riscv.py. */
#define RVMODEL_HALT_PASS \
    li x1, 1; \
    la t0, tohost; \
    write_tohost_pass: \
      sw x1, 0(t0); \
      j write_tohost_pass;

#define RVMODEL_HALT_FAIL \
    li x1, 3; \
    la t0, tohost; \
    write_tohost_fail: \
      sw x1, 0(t0); \
      j write_tohost_fail;

/* Console hooks: no-ops in the SpecHDL unprivileged contract. */
#define RVMODEL_IO_WRITE_STR(_R1, _R2, _R3, _STR_PTR)

/* Required by tests/env/check_defines.h even when interrupts are unused. */
#define RVMODEL_INTERRUPT_LATENCY 10
#define RVMODEL_TIMER_INT_SOON_DELAY 10000

#endif /* _RVMODEL_MACROS_H */
