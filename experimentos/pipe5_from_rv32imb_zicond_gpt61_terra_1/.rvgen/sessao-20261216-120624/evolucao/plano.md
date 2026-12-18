# Plano de evolução: RV32IMB_ZICOND -> RV32IMB_ZICOND

Origem: `experimentos/rv32imb_zicond_gpt61_terra_1`

## Linha de base (antes de mudar)

- spec-riscv-test (rv32imb_zicond): 48/48 casos
- register_file: 5/5 teste(s) de componente ok
- integer_alu: 5/5 teste(s) de componente ok
- cpu: 5/5 teste(s) de componente ok

## Entendimento da IA

The ISA and external CPU ports are unchanged, but instruction completion is no longer single-cycle. The CPU must implement IF/ID, ID/EX, EX/MEM and MEM/WB registers, forwarding, WB-to-ID bypass, load-use interlocks, EX-stage control-flow flushes and a sequential iterative divider. Memory requests must originate in MEM, and reset must asynchronously clear all architectural and pipeline state and suppress stores. The supplied baseline demonstrates the previous design, not conformance of the proposed pipeline. In particular, the existing combinational ALU cannot be kept with its division contract, and the sequential register file is not classified as keep.

## Decomposição-alvo

| Bloco | Ação | De | O que muda |
|---|---|---|---|
| `register_file` | muda | register_file | Retain the existing interface and externally observable old-data-before-edge read timing, but rework and revalidate the sequential implementation for integration with pipeline WB. WB-to-ID bypass is deliberately external. |
| `integer_alu` | muda | integer_alu | Remove combinational DIV, DIVU, REM and REMU. Retain the existing ports and combinational OP/OP-IMM behavior for RV32I, Zba, Zbb, Zbs, Zicond and MUL variants. Division encodings now produce zero in this block and are handled by iterative_divider. |
| `instruction_decoder` | novo | - | Extract ID decoding and immediate formation from the former top-level implementation. |
| `forwarding_unit` | novo | - | Add independent WB-to-ID bypass and two EX operand forwarding paths. |
| `hazard_control` | novo | - | Add centralized pipeline hold, bubble and flush control. |
| `iterative_divider` | novo | - | Replace combinational division and remainder with a sequential bit-iterative unit. |
| `execute_control` | novo | - | Separate non-ALU EX datapath and redirect decisions from the former single-cycle top level. |
| `load_formatter` | novo | - | Extract asynchronous MEM load-lane selection and extension into a combinational leaf. |
| `cpu` | muda | cpu | Replace single-cycle sequencing with the five-stage pipeline, instantiate the new datapath and control blocks, and remove the old combinational division path. |

## Removidos

- (nenhum)
