/* Ambiente do spec-riscv-test mais a inicializacao de F que os rv32uf pedem. */
#include "../../../spec-riscv-test/env/riscv_test.h"
#define RVTEST_RV32UF .macro init; li t0, 0x6000; csrs mstatus, t0; csrwi fcsr, 0; li t0, 0; .endm
#define RVTEST_RV64UF RVTEST_RV32UF
