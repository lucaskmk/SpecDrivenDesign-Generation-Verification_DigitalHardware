# Relatório de Otimização PPA (`rvgen otimizar` — objetivo: `coremark`)

- **Modelo:** `gpt-6-luna-RafaelCorsi`
- **Chamadas LLM:** `6` (`51,298` in + `11,436` out) · **Tempo:** `18.7 min`

## Comparativo Baseline vs. Otimizado

| Métrica | Baseline | Melhor Otimizado | Variação |
|---|---:|---:|---:|
| **Fmax (MHz)** | 58.93 | **58.93** | +0.0% |
| **Worst Setup Slack (ns)** | 3.03 | 3.03 | — |
| **ALMs** | 1523 | **1523** | +0.0% |
| **Registradores** | 1023 | 1023 | +0.0% |
| **Blocos DSP** | 0 | 0 | — |
| **Latches inferidos** | 0 | **0** | — |
| **Potência total (mW)** | 231.42 | 231.42 | +0.0% |
| **CoreMark/MHz** | 1.4039 | 1.4039 | +0.0% |
| **CoreMark @ Fmax** | 82.73 | **82.73** | +0.0% |

## Histórico de Rodadas

| Rodada | Status | Arquivos | Fmax (MHz) | ALMs | Latches | CoreMark @ Fmax | Estratégia / Motivo |
|---:|---|---|---:|---:|---:|---:|---|
| 1 | **rollback_ppa** | `src/register_file.vhd` | 57.22 | 1786 | 0 | 80.33 | Replace the register file’s dynamically indexed asynchronous — CoreMark@Fmax nao melhorou (82.73 -> 80.33; Fmax 58.93 -> 57.22 MHz) |
| 2 | **rollback_spec_riscv_test** | `src/alu_branch_unit.vhd` | — | — | — | — | Flatten the ALU into a one-hot operation decode with a share — spec-riscv-test regrediu (nao compilou) |
| 3 | **rollback_ppa** | `src/register_file.vhd` | 58.93 | 1523 | 0 | 82.73 | Replace the dynamically indexed register-file reads with a t — CoreMark@Fmax nao melhorou (82.73 -> 82.73; Fmax 58.93 -> 58.93 MHz) |
