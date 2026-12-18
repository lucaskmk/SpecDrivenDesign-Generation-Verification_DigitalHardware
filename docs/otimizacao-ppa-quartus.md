# Etapa de Otimização PPA Guiada por Quartus STA + CoreMark (`rvgen otimizar`)

## Visão Geral

O comando `rvgen otimizar` adiciona uma etapa dedicada de **otimização física PPA
(*Performance, Power, Area*)** após a CPU estar funcionalmente certificada. Em vez
de otimizar "no escuro", o agente recebe um pacote determinístico extraído
diretamente do **Quartus Prime Lite 25.1** e do **CoreMark**, propõe transformações
microarquiteturais atômicas (1 a 4 arquivos VHDL simultaneamente) e só aceita
alterações que **melhorem objetivamente a métrica alvo sem nenhuma regressão
funcional**.

A CPU original nunca é sobrescrita por padrão: o `rvgen otimizar` copia os fontes
para `<cpu>_opt` (ou `--saida PASTA`) para preservar a comparação antes/depois.

---

## Telemetria Determinística Fornecida à IA

Extraída automaticamente em [`rvgen/quartus.py`](../rvgen/quartus.py) e formatada
por [`rvgen/otimizacao.py`](../rvgen/otimizacao.py):

1. **Top-8 Caminhos Críticos de Setup (`quartus_sta`, *Slow 1100mV 85C*):**
   - `slack_ns`, `data_delay_ns`, profundidade lógica (`logic_levels`), cadeia de
     entidades atravessadas e par `from_node -> to_node`.
2. **Utilização de Recursos por Entidade (`padrao.fit.rpt`):**
   - `ALMs (self)`, `ALUTs`, `Registers`, `DSPs` e `M10K` ordenados por peso
     para evidenciar gargalos de área.
3. **Alertas Estruturais de Síntese e STA (`compile.log` + `fmax.log`):**
   - **Latches inferidos** (`Warning 10631`, `Info 13166`, `Warning 332060`),
     loops combinacionais (`332126`) e alertas de fechamento de timing (`332148`).
4. **Potência (`padrao.pow.rpt`):**
   - Potência total (`total_mw`) e dinâmica do núcleo (`core_dynamic_mw`).
5. **Desempenho Real (`CoreMark`):**
   - `CoreMark/MHz` (ciclos reais) e **`CoreMark @ Fmax = CoreMark/MHz × Fmax`**,
     impedindo otimizações artificiais que sobem `Fmax` inserindo stalls.

---

## Fluxo *Hill-Climbing* com Rollback Automático

Para cada rodada `1..N`:

1. **Planejamento estruturado (JSON):** a IA escolhe 1 transformação concreta
   (ex.: eliminar latches inferidos, pipelinar `fpu_fma` em 2–3 estágios com stall
   apenas em instruções FP, quebrar muxes críticos de forwarding) e lista de 1 a 4
   arquivos alvo (`target_files`).
2. **Reescrita atômica:** tira snapshot completo de `src/*.vhd` e reescreve cada
   arquivo alvo preservando as portas de `entity cpu` e sincronizando portas
   internas entre arquivos irmãos na mesma rodada.
3. **Portões obrigatórios (qualquer falha dispara rollback total):**
   - `spec-riscv-test` (`48/48`)
   - `ACT4` (`194/194`, quando `--act-elfs` é informado)
   - `Quartus Prime Lite 25.1` (Fit + STA + Top-8 Critical Paths + Power)
   - `CoreMark` (`5/5 CRCs`, quando `--coremark-elf` é informado)
4. **Critério de aceite (`--objetivo`):**
   - `coremark` *(padrão quando `--coremark-elf` é passado)*: maximiza
     `CoreMark @ Fmax` (+0,5%), ou empate com eliminação de latches / redução de
     ALMs ≥ 5%.
   - `fmax`: maximiza `Fmax (MHz)` sem regredir `CoreMark @ Fmax` em mais de 2%.
   - `area`: reduz `ALMs` (≥ 2%) mantendo `Fmax ≥ 85%` do melhor atual.
   - `eficiencia`: maximiza `CoreMark@Fmax / mW` (ou `Fmax / mW`).

---

## Exemplo de Uso (Hydrogen Etapa 5)

```bash
RVGEN_SPECS_DIR=iteracoes/etapa-5-rv32imfcb/specs \
python -m rvgen otimizar experimentos/pipe5_rv32imfcb_from_pipe5_gemini4_hydrogen_1 \
  --saida experimentos/pipe5_rv32imfcb_hydrogen_opt1 \
  --provedor openrouter --modelo google/gemini-4-hydrogen \
  --objetivo coremark \
  --iteracoes 4 \
  --act-elfs .venv/opt/riscv-arch-test/work/spechdl_rv32imfcb_zicond_zicsr/elfs \
  --act-extensoes I,M,F,Zca,Zcf,Zba,Zbb,Zbs,Zicond,Zicsr \
  --coremark-elf out/coremark/elfs/coremark_rv32imcb_zicond_iter1.elf
```

## Artefatos Gerados

Dentro de `<destino>/.rvgen/otimizacao-<timestamp>/otimizacao/`:
- `historico.json`: telemetria completa do baseline e de todas as rodadas (aceitas e rejeitadas) + consumo de tokens.
- `relatorio.md`: tabela comparativa pronta para o paper (`Baseline` vs. `Otimizado` com ganhos percentuais).
- `checkpoint-itXX/`: cópia dos `src/*.vhd` de cada melhoria aceita.
