# Plano de evolução: RV32IMB_ZICOND -> RV32IMB_ZICOND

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

The ISA remains identical (all 76 RV32I + M + Zba + Zbb + Zbs + Zicond instructions), and the external top-level cpu entity ports are unchanged, but the microarchitecture changes from single-cycle to a 5-stage pipeline (IF/ID/EX/MEM/WB) with a multicycle iterative divider/remainder unit. Combinational 32-bit division/remainder must be removed from the EX-stage ALU and implemented sequentially across clock cycles with busy/done handshaking. The pipeline requires EX-stage data forwarding from EX/MEM (non-load) and MEM/WB (including JAL/JALR pc+4 values and store rs2 data), WB-to-ID register bypass for simultaneous write/read, 1-cycle load-use hazard stalling in ID, multicycle div_busy stalling in EX while allowing MEM/WB to drain, control-hazard flushing of IF/ID and ID/EX on taken branches/JAL/JALR in EX, registered MEM-stage data bus outputs, and full asynchronous active-high reset clearing PC, registers, pipeline state, data_write, and divider state.

## Decomposição-alvo

| Bloco | Ação | De | O que muda |
|---|---|---|---|
| `imm_gen` | mantido (congelado) | imm_gen | Unchanged; purely combinational immediate generator reused in the ID stage fed by IF/ID instruction. |
| `reg_file` | mantido (congelado) | reg_file | Unchanged; 2R1W register bank written by WB stage on rising clock edge, with WB-to-ID bypass implemented cleanly in ID using forwarding_unit control. |
| `control_unit` | mantido (congelado) | control_unit | Unchanged; full 76-instruction combinational decoder reused in the ID stage. Load identification (wb_sel = "01") and iterative div identification (alu_op in 0x0F..0x12) map directly from existing outputs. |
| `branch_unit` | mantido (congelado) | branch_unit | Unchanged; purely combinational branch comparator moved into the EX stage and driven with forwarded rs1/rs2 operands. |
| `lsu` | mantido (congelado) | lsu | Unchanged; purely combinational load alignment/extension unit moved into the MEM stage and driven by EX/MEM pipeline registers. |
| `alu` | muda | alu | Remove combinational 32-bit division and remainder operators for DIV, DIVU, REM, and REMU (alu_op 0x0F..0x12 now return 0x00000000 as unused by EX when div_unit is selected) so no combinational division exists in the EX critical path. |
| `div_unit` | novo | - | New sequential iterative multicycle divider/remainder unit for DIV, DIVU, REM, and REMU. |
| `forwarding_unit` | novo | - | New combinational forwarding unit handling EX-stage operand forwarding (EX/MEM priority over MEM/WB) and ID-stage WB-to-ID bypass. |
| `hazard_unit` | novo | - | New combinational pipeline stall and flush controller. |
| `cpu` | muda | cpu | Converted from single-cycle datapath to a 5-stage pipeline (IF/ID/EX/MEM/WB) integrating IF/ID, ID/EX, EX/MEM, and MEM/WB pipeline registers, WB-to-ID bypass muxes, EX forwarding muxes (including JAL/JALR pc+4 forwarding and forwarded store rs2 data), iterative div_unit handshake, hazard_unit stall/flush control, and registered MEM-stage bus outputs. |

## Removidos

- (nenhum)
