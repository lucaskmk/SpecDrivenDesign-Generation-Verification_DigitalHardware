# Relatório Determinístico de Estratégias Microarquiteturais

Gerado automaticamente por `benchmarks/pipeline_audit/audit_pipeline.py` combinando **11 microbenchmarks de ciclo em Cocotb** (pelas portas públicas de `entity cpu`) e **auditoria estática de RTL (`src/*.vhd`)**.

## Quadro Comparativo de Estratégias

| CPU | Blocos | Microarquitetura | Regs. Pipeline | Muxes Forwarding EX | Bypass WB→ID | Load-Use | Branch / JAL | MUL | DIV / REM |
|---|---:|---|---|---|---|---|---|---|---|
| `rv32imb_zicond_luna6_1` | 3 | Monociclo | — | Monociclo | Monociclo | 0c | 0 / 0 | 1c | Comb. (1c) |
| `pipe5_from_rv32imb_zicond_luna6_1` | 12 | Pipeline 5 est. | 4 entidades | Muxes EX em `forwarding_unit` | Interno `register_file.vhd` | 1c | EX (2c) / EX (2c) | 1c | Iterativo (34c) |
| `pipe5_from_rv32imb_zicond_gpt61_terra_1` | 9 | Pipeline 5 est. | Inline `cpu.vhd` | Unificado ID+EX (`forwarding_unit`) | Unificado `forwarding_unit.vhd` | 1c | EX (2c) / EX (2c) | 1c | Iterativo (34c) |
| `pipe5_from_rv32imb_zicond_gemini4_hydrogen_1` | 10 | Pipeline 5 est. | Inline `cpu.vhd` | Seletores + muxes em `cpu.vhd` | Mux em `cpu.vhd` | 1c | EX (2c) / EX (2c) | 1c | Iterativo (34c) |

## Detalhamento por CPU

### `rv32imb_zicond_luna6_1` (3 blocos · microbenchmarks `OK`)

- **Microarquitetura:** Monociclo (CPI nominal = 1,0; sem estágios de pipeline)
- **Registradores de pipeline:** Nenhum (combinacional até borda de escrita)
- **Forwarding EX:** Não aplicável (monociclo)
- **Bypass WB→ID:** Não aplicável (monociclo)
- **Load-Use Hazard:** Não aplicável (monociclo)
- **Branch (BEQ):** Resolvido no próprio ciclo (0 bolhas)
- **Jump (JAL):** Resolvido no próprio ciclo (0 bolhas)
- **Multiplicação (MUL):** 1 ciclo em EX (combinacional/DSP)
- **Divisão/Resto (DIV/REM):** Combinacional (1.0 ciclo/op, 4 operadores `/` ou `rem`)
- **Arquivos VHDL:** `cpu.vhd, execute_unit.vhd, register_file.vhd`

### `pipe5_from_rv32imb_zicond_luna6_1` (12 blocos · microbenchmarks `OK`)

- **Microarquitetura:** Pipeline clássico de 5 estágios (IF/ID/EX/MEM/WB, fill=3 ciclos até MEM, CPI nominal = 1,0)
- **Registradores de pipeline:** Entidades dedicadas (ex_mem_reg.vhd, id_ex_reg.vhd, if_id_reg.vhd, mem_wb_reg.vhd)
- **Forwarding EX:** Completo (0 stalls em EX/MEM→EX rs1/rs2, MEM/WB→EX com prioridade EX/MEM>MEM/WB e Store-data) · Muxes de dados EX integrados dentro de `forwarding_unit.vhd`
- **Bypass WB→ID:** Ativo (0 stalls) · Bypass interno write-first em `register_file.vhd`
- **Load-Use Hazard:** Stall de 1.0 ciclo/hazard (`hazard_control.vhd`)
- **Branch (BEQ):** Resolvido em EX (predict-not-taken, flush IF/ID+ID/EX); store especulativo bloqueado
- **Jump (JAL):** Resolvido em EX (2 bolhas)
- **Multiplicação (MUL):** 1 ciclo em EX (combinacional/DSP)
- **Divisão/Resto (DIV/REM):** FSM iterativa multiciclo (34 ciclos/op, 0 `/` ou `rem` combinacionais, em `iterative_divider.vhd`)
- **Arquivos VHDL:** `cpu.vhd, decode_unit.vhd, ex_mem_reg.vhd, execute_unit.vhd, forwarding_unit.vhd, hazard_control.vhd, id_ex_reg.vhd, if_id_reg.vhd, iterative_divider.vhd, mem_wb_reg.vhd, memory_stage.vhd, register_file.vhd`

### `pipe5_from_rv32imb_zicond_gpt61_terra_1` (9 blocos · microbenchmarks `OK`)

- **Microarquitetura:** Pipeline clássico de 5 estágios (IF/ID/EX/MEM/WB, fill=3 ciclos até MEM, CPI nominal = 1,0)
- **Registradores de pipeline:** Registradores declarados inline em cpu.vhd
- **Forwarding EX:** Completo (0 stalls em EX/MEM→EX rs1/rs2, MEM/WB→EX com prioridade EX/MEM>MEM/WB e Store-data) · Muxes de dados ID+EX unificados dentro de `forwarding_unit.vhd`
- **Bypass WB→ID:** Ativo (0 stalls) · Bypass externo no bloco unificado `forwarding_unit.vhd`
- **Load-Use Hazard:** Stall de 1.0 ciclo/hazard (`hazard_control.vhd`)
- **Branch (BEQ):** Resolvido em EX (predict-not-taken, flush IF/ID+ID/EX); store especulativo bloqueado
- **Jump (JAL):** Resolvido em EX (2 bolhas)
- **Multiplicação (MUL):** 1 ciclo em EX (combinacional/DSP)
- **Divisão/Resto (DIV/REM):** FSM iterativa multiciclo (34 ciclos/op, 0 `/` ou `rem` combinacionais, em `iterative_divider.vhd`)
- **Arquivos VHDL:** `cpu.vhd, execute_control.vhd, forwarding_unit.vhd, hazard_control.vhd, instruction_decoder.vhd, integer_alu.vhd, iterative_divider.vhd, load_formatter.vhd, register_file.vhd`

### `pipe5_from_rv32imb_zicond_gemini4_hydrogen_1` (10 blocos · microbenchmarks `OK`)

- **Microarquitetura:** Pipeline clássico de 5 estágios (IF/ID/EX/MEM/WB, fill=3 ciclos até MEM, CPI nominal = 1,0)
- **Registradores de pipeline:** Registradores declarados inline em cpu.vhd
- **Forwarding EX:** Completo (0 stalls em EX/MEM→EX rs1/rs2, MEM/WB→EX com prioridade EX/MEM>MEM/WB e Store-data) · Estilo Patterson & Hennessy: seletores em `forwarding_unit.vhd` + muxes 32b em `cpu.vhd`
- **Bypass WB→ID:** Ativo (0 stalls) · Sinal de bypass em `forwarding_unit.vhd` + mux em `cpu.vhd`
- **Load-Use Hazard:** Stall de 1.0 ciclo/hazard (`hazard_unit.vhd`)
- **Branch (BEQ):** Resolvido em EX (predict-not-taken, flush IF/ID+ID/EX); store especulativo bloqueado
- **Jump (JAL):** Resolvido em EX (2 bolhas)
- **Multiplicação (MUL):** 1 ciclo em EX (combinacional/DSP)
- **Divisão/Resto (DIV/REM):** FSM iterativa multiciclo (34 ciclos/op, 0 `/` ou `rem` combinacionais, em `div_unit.vhd`)
- **Arquivos VHDL:** `alu.vhd, branch_unit.vhd, control_unit.vhd, cpu.vhd, div_unit.vhd, forwarding_unit.vhd, hazard_unit.vhd, imm_gen.vhd, lsu.vhd, reg_file.vhd`

