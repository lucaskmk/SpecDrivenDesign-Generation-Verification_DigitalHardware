# Plano de evolução: RV32IMB_ZICOND -> RV32IMCB_ZICOND_ZICSR

Origem: `experimentos/rv32imb_zicond_luna6_1`

## Linha de base (antes de mudar)

- spec-riscv-test (rv32imb_zicond): 48/48 casos
- register_file: 5/5 teste(s) de componente ok
- execute_unit: 6/6 teste(s) de componente ok
- cpu: 5/5 teste(s) de componente ok

## Entendimento da IA

The approved baseline covers RV32IMB_Zicond only: its register file remains correctly scoped, but its execute unit and CPU assume fixed 32-bit instructions, sequential PC+4, and no CSR or trap state. The new contract adds RV32C/Zca, so fetch and execution must handle 16-bit instructions, mixed 16/32-bit boundaries, PC+2 sequencing and compressed link values. It also adds Zicsr and M-mode exceptions, requiring CSR state, synchronous trap entry, MRET, CSR access checks and retirement/cycle counters. FENCE and architectural C HINT encodings must act as NOPs, while other unsupported encodings trap. The top-level CPU ports remain fixed; its PC, bus behavior, reset handling and integration must change to support the expanded execution and trap priorities.

## Decomposição-alvo

| Bloco | Ação | De | O que muda |
|---|---|---|---|
| `register_file` | mantido (congelado) | register_file | No change. The existing asynchronous two-read, synchronous one-write register file and asynchronous reset behavior remain suitable for the expanded ISA. |
| `instruction_decompressor` | novo | - | Add a combinational RV32C/Zca decoder that converts supported 16-bit encodings into canonical 32-bit instructions and reports instruction length and illegal compressed encodings. |
| `execute_unit` | muda | execute_unit | Extend the existing combinational execution block to consume the decompressed instruction and length, implement compressed link/sequencing behavior, recognize FENCE as a NOP, and report illegal instructions, system operations, CSR requests and misaligned data accesses for trap handling. |
| `csr_unit` | novo | - | Add stateful M-mode CSR storage, access validation, counters and trap/MRET status updates required by Zicsr. |
| `cpu` | muda | cpu | Retain the fixed public entity while replacing the fixed-width fetch/decode wiring with decompression, adding CSR/trap integration and updating PC and reset behavior for IALIGN=16. Gate register and memory writes on any synchronous trap, and apply the required PC priority: trap, MRET, jump, taken branch, sequential increment. |

## Removidos

- (nenhum)
