# Plano de evolução: RV32IMB_ZICOND -> RV32IMCB_ZICOND_ZICSR

Origem: `experimentos/rv32imb_zicond_gemini4_hydrogen_1`

## Linha de base (antes de mudar)

- spec-riscv-test (rv32imb_zicond): 48/48 casos
- imm_gen: 4/4 teste(s) de componente ok
- reg_file: 5/5 teste(s) de componente ok
- control_unit: 5/5 teste(s) de componente ok
- alu: 5/5 teste(s) de componente ok
- branch_unit: 5/5 teste(s) de componente ok
- lsu: 5/5 teste(s) de componente ok
- cpu: 5/5 teste(s) de componente ok

## Entendimento da IA

The specification evolves the single-cycle CPU from RV32IMB_Zicond (76 instructions) to RV32IMCB_Zicond_Zicsr (112 instructions) with IALIGN=16 and minimal M-mode support. Specifically: (1) RV32C (Zca) adds 27 16-bit compressed instructions fetched on 2-byte boundaries where instr_data(1 downto 0) /= "11" selects 16-bit decoding, pc+2 sequential progression, pc+2 link addresses for C.JAL/C.JALR, and C.J 0 (0xA001) as a valid halt loop; (2) FENCE (opcode 0001111, funct3 000, including FENCE.TSO/HINTs) and RV32I/RV32C HINTs must execute as NOPs without raising illegal-instruction traps; (3) Zicsr + minimal M-mode adds 6 CSR instructions (CSRRW, CSRRS, CSRRC, CSRRWI, CSRRSI, CSRRCI) and 3 system instructions (ECALL, EBREAK, MRET), the minimal M-mode CSR map (mstatus, misa, mtvec, mscratch, mepc with IALIGN=16 WARL bit 0=0, mcause, mtval, 64-bit mcycle/minstret and RO mirrors cycle/instret, mhartid), synchronous exception handling (illegal instruction, breakpoint, load/store address misaligned, M-mode ECALL) with combinational suppression of data_write and reg_write on traps, and updated next-PC priority (trap > MRET > JAL/JALR > taken branch > pc+2/4). All existing arithmetic, branch, immediate, register-file, and load-alignment datapath blocks remain valid when paired with a front-end 16-bit decompressor, an expanded decoder, a dedicated CSR/M-mode unit, and updated top-level trap/PC control.

## Decomposição-alvo

| Bloco | Ação | De | O que muda |
|---|---|---|---|
| `c_decoder` | novo | - | New combinational RV32C (Zca) 16-bit decompressor block added at the instruction fetch front-end to expand compressed instructions into canonical 32-bit equivalents, flag 16-bit length (for pc+2 / link+2), handle RV32C HINTs as NOPs, and detect illegal compressed encodings. |
| `imm_gen` | mantido (congelado) | imm_gen | Unchanged; operates on the decompressed 32-bit instruction word produced by c_decoder. |
| `reg_file` | mantido (congelado) | reg_file | Unchanged; trap-time write suppression is enforced combinationally on reg_write in cpu. |
| `control_unit` | muda | control_unit | Extended to decode FENCE (as a legal NOP), Zicsr instructions (CSRRW/CSRRS/CSRRC/CSRRWI/CSRRSI/CSRRCI with wb_sel="11"), and M-mode system instructions (ECALL, EBREAK, MRET); added is_load for load-misalignment checking and is_illegal to distinguish unrecognized encodings from valid NOPs/HINTs. |
| `alu` | mantido (congelado) | alu | Unchanged; all new instructions either expand to RV32I operations or execute in csr_unit. |
| `branch_unit` | mantido (congelado) | branch_unit | Unchanged; C.BEQZ and C.BNEZ expand to BEQ/BNE against x0. |
| `lsu` | mantido (congelado) | lsu | Unchanged; load/store address misalignment trap checks are handled cleanly using alu_result(1 downto 0), data_width, is_load, and data_write in cpu. |
| `csr_unit` | novo | - | New M-mode CSR register file and trap/MRET state unit implementing the minimal CSR map, atomic CSR read/modify/write semantics, read-only/missing CSR illegal-access detection, 64-bit mcycle/minstret counters, and synchronous reset/trap/MRET transitions. |
| `cpu` | muda | cpu | Integrates c_decoder and csr_unit; updates sequential/link PC computation to pc+2 for compressed instructions vs. pc+4 for 32-bit instructions; adds wb_sel="11" for CSR readback; computes synchronous trap signals (illegal instruction, EBREAK, ECALL, misaligned load/store) with combinational suppression of data_write, reg_write, and minstret on traps; and implements the new next-PC priority (trap > MRET > JAL/JALR > taken branch > pc+2/4). |

## Removidos

- (nenhum)
