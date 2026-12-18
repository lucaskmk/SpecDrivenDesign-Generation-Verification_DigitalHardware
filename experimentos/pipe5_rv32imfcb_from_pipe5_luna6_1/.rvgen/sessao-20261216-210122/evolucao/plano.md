# Plano de evolução: RV32IMB_ZICOND -> RV32IMFCB_ZICOND_ZICSR

Origem: `experimentos/pipe5_from_rv32imb_zicond_luna6_1`

## Linha de base (antes de mudar)

- spec-riscv-test (rv32imb_zicond): 48/48 casos
- register_file: 5/5 teste(s) de componente ok
- decode_unit: 5/5 teste(s) de componente ok
- if_id_reg: 5/5 teste(s) de componente ok
- id_ex_reg: 5/5 teste(s) de componente ok
- forwarding_unit: 5/5 teste(s) de componente ok
- iterative_divider: 6/6 teste(s) de componente ok
- execute_unit: 5/5 teste(s) de componente ok
- ex_mem_reg: 5/5 teste(s) de componente ok
- memory_stage: 5/5 teste(s) de componente ok
- mem_wb_reg: 5/5 teste(s) de componente ok
- hazard_control: 5/5 teste(s) de componente ok
- cpu: 4/4 teste(s) de componente ok

## Entendimento da IA

The approved design covers RV32IMB_Zicond with a five-stage integer pipeline, but the new contract adds compressed instruction fetch and decompression, RV32F state and operations, Zcf memory operations, Zicsr and M-mode state, and precise synchronous traps. The existing integer register file, integer forwarding, iterative integer divider, and generic memory lane-selection stage remain correctly scoped and can be frozen. Decode, pipeline registers, integer execute, hazard control, and the top-level need changes to carry instruction length, FP operands/results, destination-bank metadata, and trap/CSR controls. New blocks provide compressed decompression, FP registers and forwarding, FP execution and iterative divide/square root, and CSR/trap state. The CPU must preserve the existing architectural pipeline while extending hazard handling for FP dependencies and CSR serialization, and flushing younger work on traps.

## Decomposição-alvo

| Bloco | Ação | De | O que muda |
|---|---|---|---|
| `register_file` | mantido (congelado) | register_file | No change. The existing integer register file remains correctly scoped, including x0 suppression, synchronous writes, asynchronous reads, and WB-to-ID bypass. |
| `decode_unit` | muda | decode_unit | Extend decode for canonical instructions produced by decompression, RV32F and Zcf, CSR/system instructions, and source-use metadata for integer, FP (including rs3), and load-use hazards. Report unsupported/reserved encodings for precise illegal-instruction handling while preserving raw field addresses. |
| `compressed_decompressor` | novo | - | New combinational IF block supporting the specified RV32C Zca and Zcf encodings, canonical expansion, architectural HINTs as NOPs, and illegal reserved encodings. |
| `if_id_reg` | muda | if_id_reg | Extend the captured fetch record with raw instruction bits and the compressed-length marker; retain asynchronous reset, hold, and flush behavior. |
| `id_ex_reg` | muda | id_ex_reg | Extend the EX record with raw instruction, compressed marker, and three FP source values; preserve hold for iterative operations and bubble behavior for hazards and flushes. |
| `forwarding_unit` | mantido (congelado) | forwarding_unit | No change. Its integer EX/MEM and MEM/WB forwarding policy remains correct for x-register operands. |
| `fp_register_file` | novo | - | New 32×32-bit FP register file; unlike the integer file, f0 is writable. Includes three asynchronous reads and WB-to-ID bypass. |
| `fp_forwarding_unit` | novo | - | New FP equivalent of the integer forwarding unit, with three independent sources and no suppression of f0. |
| `iterative_divider` | mantido (congelado) | iterative_divider | No change. Its 32-cycle integer DIV/DIVU/REM/REMU request interface and special-case behavior remain applicable. |
| `execute_unit` | muda | execute_unit | Retain integer RV32I/M/B/Zicond execution, but accept compressed metadata for PC+2 links, recognize canonical C expansions and FENCE NOPs, and report illegal encodings and misaligned memory/control targets for precise traps. FP arithmetic and CSR state are handled by dedicated blocks. |
| `fp_execute_unit` | novo | - | New combinational RV32F operation unit for non-iterative operations, including correctly rounded arithmetic/FMA, conversions, comparisons, sign injection, min/max, moves, and classification; validates effective rounding mode and FS availability. |
| `fp_div_sqrt_unit` | novo | - | New sequential iterative FDIV.S and FSQRT.S unit with captured operands and rounding mode, busy/done stall protocol, and result plus accrued flags. |
| `ex_mem_reg` | muda | ex_mem_reg | Expand the EX/MEM transaction to distinguish integer and FP destinations, retain original funct3 and FP store data, and carry FP flags and retirement metadata. A faulting instruction must be converted to a bubble before it can write memory or a register. |
| `memory_stage` | mantido (congelado) | memory_stage | No change. It already supports word loads/stores and generic store payloads; the parent supplies FP store bits and the correct word selector for FLW/FSW and Zcf equivalents. |
| `mem_wb_reg` | muda | mem_wb_reg | Extend WB metadata with FP destination-bank selection and FP flag update payloads, while retaining valid-qualified write controls. |
| `csr_unit` | novo | - | New M-mode and floating-point CSR state block. Implements CSR reads/writes, read-only and nonexistent CSR checks, fcsr mirrors, mstatus FS and dirty updates, counters, synchronous exception entry, and MRET state transitions. |
| `hazard_control` | muda | hazard_control | Extend the control decision inputs for FP load-use, integer/FP iterative busy, EX redirect, synchronous trap, and CSR serialization; trap has priority over redirect, and iterative stalls hold PC/IF/ID/ID/EX while bubbling EX/MEM. |
| `cpu` | muda | cpu | Integrate the extended five-stage pipeline, compressed fetch, two architectural register banks, FP units, CSR/trap state, expanded pipeline records, and new hazard controls. Preserve the exact external interface and suppress stores during reset, bubbles, and faulting instructions. |

## Removidos

- (nenhum)
