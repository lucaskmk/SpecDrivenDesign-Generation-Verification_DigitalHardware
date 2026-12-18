# Auditoria Determinística de Microarquitetura de Pipeline

Ferramenta sem IA para verificar se uma CPU RISC-V gerada realmente implementa
as estratégias microarquiteturais declaradas (pipeline de 5 estágios, muxes de
forwarding, bypass `WB→ID`, *load-use stall*, *branch/jump flush* com supressão
de escrita especulativa e divisor iterativo multiciclo).

## O que ela executa

1. **11 microbenchmarks de ciclo em Cocotb** ([`tb_pipe_audit.py`](tb_pipe_audit.py))
   operando exclusivamente pelas 9 portas públicas de `entity cpu`:
   - `indep_16` — latência de preenchimento até `MEM` (`fill_to_MEM`) e CPI nominal;
   - `fwd_ex_rs1_16` / `fwd_ex_rs2_16` — forwarding `EX/MEM → EX` em `rs1` e `rs2`;
   - `fwd_mem_wb_prio_8` — forwarding `MEM/WB → EX` + prioridade `EX/MEM > MEM/WB`;
   - `bypass_wb_id_8` — bypass `WB → ID` (RAW a distância 2);
   - `fwd_store_data` — forwarding do dado `rs2` para `SW`;
   - `load_use_8` — ciclos de stall por *load-use hazard* (`LW → ADD`);
   - `branch_flush_8` / `jal_flush_8` — penalidade de flush e supressão de `SW` especulativo em `0x1004`;
   - `mul_4` — latência em ciclos por `MUL`;
   - `div_rem_4` — latência em ciclos por `DIV`/`REM` (combinacional vs. FSM iterativa).
2. **Auditoria estática de RTL** ([`audit_pipeline.py`](audit_pipeline.py)):
   - classifica posicionamento de registradores de pipeline, muxes de forwarding e bypass `WB→ID`;
   - detecta operadores combinacionais `/` ou `rem`/`mod` em `src/*.vhd`.

## Uso

```bash
.venv/bin/python benchmarks/pipeline_audit/audit_pipeline.py \
  experimentos/rv32imb_zicond_luna6_1 \
  experimentos/pipe5_from_rv32imb_zicond_luna6_1 \
  experimentos/pipe5_from_rv32imb_zicond_gpt61_terra_1 \
  experimentos/pipe5_from_rv32imb_zicond_gemini4_hydrogen_1 \
  --markdown docs/auditoria-estrategias-pipeline.md
```

Relatórios salvos para o artigo:
- [`docs/auditoria-estrategias-pipeline.md`](../../docs/auditoria-estrategias-pipeline.md)
- [`docs/auditoria-estrategias-pipeline.json`](../../docs/auditoria-estrategias-pipeline.json)
