# Plano de evolução: RV32IMB_ZICOND -> RV32IMFCB_ZICOND_ZICSR

Origem: `experimentos/pipe5_from_rv32imb_zicond_gemini4_hydrogen_1`

## Linha de base (antes de mudar)

- spec-riscv-test (rv32imb_zicond): 48/48 casos
- imm_gen: 4/4 teste(s) de componente ok
- reg_file: 5/5 teste(s) de componente ok
- control_unit: 5/5 teste(s) de componente ok
- branch_unit: 5/5 teste(s) de componente ok
- lsu: 5/5 teste(s) de componente ok
- alu: 5/5 teste(s) de componente ok
- div_unit: 5/5 teste(s) de componente ok
- forwarding_unit: 5/5 teste(s) de componente ok
- hazard_unit: 5/5 teste(s) de componente ok
- cpu: 5/5 teste(s) de componente ok

## Entendimento da IA

The specification expands from a 5-stage pipelined RV32IMB_Zicond CPU (76 instructions) to a 5-stage pipelined RV32IMFCB_Zicond_Zicsr CPU (142 instructions). Key additions are: (1) RV32C (Zca + Zcf) 16-bit compressed instructions with IALIGN = 16, requiring 2-byte aligned PC increments (+2/+4) and link addresses, combinational decompression to 32-bit canonical instructions, and NOP execution for RV32I/RV32C HINTs and FENCE; (2) RV32F single-precision IEEE 754-2008 binary32 floating-point (26 instructions), adding a writable 32x32-bit FP register bank (f0..f31 with 3 read ports and f0 writable), FP forwarding and load-use stalling, single-rounding FMA/add/sub/mul, iterative multicycle FDIV.S/FSQRT.S, conversions/comparisons/classification, subnormal support, canonical qNaN 0x7FC00000, and exact 5-mode G/R/S rounding; and (3) Zicsr + minimal M-mode, adding CSRs (including fflags/frm/fcsr, mstatus.FS, mtvec, mepc, mcause, mtval, mcycle/minstret), ECALL/EBREAK/MRET, CSR/FP pipeline serialization, and precise synchronous exception handling that flushes younger instructions and prevents spurious stores or register writes.

## Decomposição-alvo

| Bloco | Ação | De | O que muda |
|---|---|---|---|
| `rvc_decompressor` | novo | - | New combinational RV32C (Zca + Zcf) decompressor expanding 16-bit compressed instructions into canonical 32-bit instructions and detecting instruction length and illegal compressed encodings. |
| `imm_gen` | mantido (congelado) | imm_gen | No change; operates on the decompressed 32-bit instruction word and already covers I, S, B, U, and J formats (including FLW/FSW). |
| `reg_file` | mantido (congelado) | reg_file | No change; GPR x0..x31 semantics are unchanged. |
| `fp_reg_file` | novo | - | New 32x32-bit floating-point register bank (f0..f31) with writable f0, 3 combinational read ports (fs1, fs2, fs3), 1 synchronous write port, and asynchronous reset to zero. |
| `control_unit` | muda | control_unit | Extended to decode FENCE (as NOP), Zicsr/M-mode (CSRRW/S/C/WI/SI/CI, ECALL, EBREAK, MRET), and all 26 RV32F instructions, emit FP/CSR control signals and source-register usage predicates, and assert is_illegal on invalid encodings. |
| `branch_unit` | mantido (congelado) | branch_unit | No change; BEQ..BGEU comparison logic is unchanged (C.BEQZ/C.BNEZ expand to BEQ/BNE). |
| `lsu` | mantido (congelado) | lsu | No change; FLW uses data_width="10" and passes 32-bit data_read_data directly through lsu. |
| `alu` | mantido (congelado) | alu | No change; all integer ALU, MUL*, Zba, Zbb, Zbs, and Zicond operations remain identical. |
| `div_unit` | mantido (congelado) | div_unit | No change; iterative 32-bit integer divider/remainder unit remains identical. |
| `fpu_fma` | novo | - | New combinational IEEE-754 binary32 FMA/Add/Sub/Mul execution unit with single rounding and full subnormal/GRS/qNaN support. |
| `fpu_div_sqrt` | novo | - | New sequential iterative IEEE-754 binary32 divider and square-root unit avoiding combinational division. |
| `fpu_conv_cmp` | novo | - | New combinational IEEE-754 binary32 conversion, comparison, min/max, sign-injection, move, and classification unit. |
| `csr_unit` | novo | - | New Zicsr and minimal M-mode CSR file supporting atomic CSRRW/S/C, FP fflags/frm/fcsr, mstatus.FS dirtying/gating, 64-bit mcycle/minstret, trap entry, and MRET. |
| `forwarding_unit` | mantido (congelado) | forwarding_unit | No change; handles GPR (x0..x31) EX forwarding and WB-to-ID bypass. |
| `fp_forwarding_unit` | novo | - | New 3-source FP forwarding and WB-to-ID bypass controller supporting writable f0. |
| `hazard_unit` | muda | hazard_unit | Extended to use explicit source-usage flags from control_unit, handle FP load-use hazards (including f0), fpu_busy stalls, CSR/MRET pipeline serialization stalls, and precise EX trap flushes (including flushing EX/MEM on trap). |
| `cpu` | muda | cpu | Updated 5-stage pipeline integrating RV32C decompression (+2/+4 PC and link), FP register file and 3-unit FPU (with iterative FDIV/FSQRT), FP forwarding, Zicsr/M-mode CSRs, CSR/FP serialization, misaligned load/store checks, and precise synchronous exception trapping. |

## Removidos

- (nenhum)
