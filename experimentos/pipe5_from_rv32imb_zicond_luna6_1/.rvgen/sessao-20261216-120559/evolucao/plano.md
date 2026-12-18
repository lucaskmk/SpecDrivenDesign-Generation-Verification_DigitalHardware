# Plano de evolução: RV32IMB_ZICOND -> RV32IMB_ZICOND

Origem: `experimentos/rv32imb_zicond_luna6_1`

## Linha de base (antes de mudar)

- spec-riscv-test (rv32imb_zicond): 48/48 casos
- register_file: 5/5 teste(s) de componente ok
- execute_unit: 6/6 teste(s) de componente ok
- cpu: 5/5 teste(s) de componente ok

## Entendimento da IA

The ISA and external CPU interface are unchanged, but the execution model is no longer single-cycle. The CPU must now use explicit IF/ID, ID/EX, EX/MEM, and MEM/WB pipeline registers, with WB-sourced register writes, WB→ID bypass, EX forwarding, load-use stalls, control-flow flushes, and an iterative multi-cycle DIV/REM unit. Memory outputs must come from EX/MEM, and loads must be selected and extended in MEM before entering MEM/WB. The former execute_unit cannot remain as-is: its single-cycle memory and division behavior conflicts with the new stage boundaries and divider requirement. The register file’s storage behavior remains, but its interface is extended to provide the required WB→ID bypass.

## Decomposição-alvo

| Bloco | Ação | De | O que muda |
|---|---|---|---|
| `register_file` | muda | register_file | Retain the 32-register storage, asynchronous reset, two asynchronous read ports, and synchronous write port; add an explicit WB-to-ID read bypass so an ID read matching the current MEM/WB destination sees the pending WB value before the write edge. |
| `decode_unit` | novo | - | Add an ID-stage decoder for register indices, source-use information, and load classification used by register reads and load-use hazard detection. |
| `if_id_reg` | novo | - | Add the IF/ID pipeline register with asynchronous reset, hold, and flush behavior. |
| `id_ex_reg` | novo | - | Add the ID/EX pipeline register carrying the decoded instruction context and register operands; support hold and bubble injection. |
| `forwarding_unit` | novo | - | Add EX-stage operand forwarding with EX/MEM priority over MEM/WB and exclude EX/MEM loads. |
| `iterative_divider` | novo | - | Add a sequential restoring or non-restoring divider for DIV, DIVU, REM, and REMU; do not use combinational 32-bit division or remainder operators in EX. |
| `execute_unit` | muda | execute_unit | Replace the former single-cycle instruction-to-memory/writeback unit with an EX-stage combinational unit. Remove load-data selection and division arithmetic from this block; expose division request controls and accept the iterative divider result. Resolve branches and jumps in EX and compute arithmetic, multiply, and effective addresses using forwarded operands. |
| `ex_mem_reg` | novo | - | Add the EX/MEM pipeline register for execution results and memory controls, with a bubble input for divider stalls. |
| `memory_stage` | novo | - | Add a combinational MEM-stage block that drives the external data bus from EX/MEM and selects/sign-extends asynchronous load data. |
| `mem_wb_reg` | novo | - | Add the MEM/WB pipeline register for the final register-writeback value and controls. |
| `hazard_control` | novo | - | Add centralized hazard and event-priority control for load-use stalls, iterative-divider stalls, and EX redirects. |
| `cpu` | muda | cpu | Replace the single-cycle PC/register-file/execute wiring with the five-stage pipeline, pipeline registers, hazard and forwarding control, MEM-stage bus handling, and iterative divider. Preserve the exact public entity and ports. |

## Removidos

- (nenhum)
