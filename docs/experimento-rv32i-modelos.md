# Síntese Experimental — Bateria RV32I Monociclo (15 Modelos, 21 Execuções)

Relatório consolidado das execuções instrumentadas em `specs/` (RV32I monociclo), realizadas em **14–15/12/2026** via OpenRouter (`--testes-componentes --gates-componentes --regressoes-componentes --max-casos-teste 4 --max-chamadas 150 --tentativas-revisao-semantica 10`), avaliadas por três camadas determinísticas sem IA:

1. **`spec-riscv-test`** (`riscv-tests` oficiais `rv32ui`, 40 programas)
2. **ACT4 (`riscv-arch-test`, ramo `act4`, Sail `0.17.1`)** — 39 ELFs oficiais auto-verificáveis de certificação RV32I
3. **Quartus Prime Lite `25.1std.0.1129`** — síntese, Fitter, Timing Analyzer (`Fmax` Slow 1100mV 85°C @ 50 MHz) e estimativa de potência em **Cyclone V `5CEBA4F23C7`** (`VHDL_2008`)

- **Escopo:** 15 modelos distintos (8 famílias), 21 execuções totais (incluindo retomadas e 2ª rodada pós-fix do bug de cascata documentado em `docs/bug-cascata-revisao-semantica.md`).
- **Custo total estimado (todas as 21 execuções):** **`$70.99`**.

---

## 1. Modelos que FUNCIONARAM (6/15 modelos — 4 famílias — 100% em todas as 3 camadas)

Todos os 6 aprovaram **40/40** no `spec-riscv-test`, **39/39** no **ACT4 oficial** (ciclo a ciclo compatível com o gabarito) e **100% compiláveis/roteáveis fechando 50 MHz** no Quartus 25.1:

| Modelo | Execução | Blocos | Chamadas LLM | Rev. Spec | Triagem (VHDL / TB) | Chamadas no Juiz | Tempo LLM | % Racioc. | Custo est. | `spec-riscv-test` | **ACT4** | **Fmax (Slow 85°C)** | **ALMs** | Regs |
|---|---|---:|---:|---:|:---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| *`cpus/rv32i_gabarito` (manual)* | referência | — | — | — | — | — | — | — | — | 40/40 | 39/39 | **63.08 MHz** | **1.204** | 1.023 |
| **`openai/gpt-6-luna`** | `rv32i_luna6_1` | 5/5 | 81 | 7 | 0 / 1 | 0 | 19.5 min | 62% | **$0.15** | **40/40** | **39/39** | 56.82 MHz | **1.238** | 1.024 |
| **`qwen/qwen4-35b-a3b`** | `rv32i_qwen4_35b_2` | 7/7 | 168 | 6 | 4 / 1 | **28** | 147.1 min | 84% | **$0.35** | **40/40** | **39/39** | 60.10 MHz | 1.395 | 1.023 |
| **`openai/gpt-6.1-terra`** | `rv32i_gpt61_terra_1` | **3/3** | **41** | **0** | **0 / 0** | 0 | **17.1 min** | 45% | **$0.65** | **40/40** | **39/39** | 58.41 MHz | 1.571 | 1.023 |
| **`google/gemini-4-hydrogen`** | `rv32i_gemini4_hydrogen_1` | 8/8 | 113 | 1 | 0 / 3 | 0 | 58.0 min | 75% | **$5.93** | **40/40** | **39/39** | 59.33 MHz | 1.335 | 1.023 |
| **`google/gemini-4-neon`** | `rv32i_gemini4_neon_1` | 8/8 | 105 | **0** | 0 / 1 | 0 | 124.9 min | 82% | **$16.76** | **40/40** | **39/39** | **60.19 MHz** | 1.318 | 1.024 |
| **`anthropic/claude-sonnet-5.5`** | `rv32i_sonnet55_1` | 8/8 | 202 *(116 pós-fix)* | 16 *(6 dep)* | 0 / 1 | 0 | 84.3 min | **38%** | **$17.66** *(~$7.70 pós-fix)* | **40/40** | **39/39** | 56.53 MHz | 1.263 | 1.024 |

### Destaques dos aprovados
- **Zero-shot no juiz (5 de 6):** `gpt-6-luna`, `gpt-6.1-terra`, `gemini-4-hydrogen`, `gemini-4-neon` e `claude-sonnet-5.5` passaram **40/40 na primeira chamada do juiz** (`Jc = 0`) — os portões de contrato + testes de componente eliminaram todos os bugs antes da integração.
- **Execução mais limpa ("perfeita"):** **`openai/gpt-6.1-terra`** — apenas **41 chamadas**, **17.1 min**, **$0.65**, **0 revisões de spec**, **0 falhas de componente**, **0 chamadas no juiz**. Em contrapartida, a decomposição concentrada em 3 blocos gerou a maior área em FPGA (`1.571 ALMs`).
- **Melhor recuperação no juiz:** **`qwen/qwen4-35b-a3b`** (MoE aberto 35B/3B ativos) foi o único aprovado que precisou do laço de correção do juiz (`28` chamadas extras), corrigiu o próprio RTL, fechou `40/40` + `39/39` ACT4 e ainda alcançou **`60.10 MHz`** (2º maior Fmax entre LLMs, empatado com o `gemini-4-neon` que custou 48× mais!) por apenas **`$0.35`**.
- **Melhor custo-benefício absoluto:** **`openai/gpt-6-luna`** (**$0.15**, 19.5 min, menor área entre LLMs com `1.238 ALMs` — apenas +2.8% sobre o gabarito manual).
- **Retorno decrescente em modelos mais caros da mesma família:** `google/gemini-4-neon` ($16.76, 124.9 min, 82% raciocínio) custou **2.8× mais** e demorou **2.1× mais** que o irmão `google/gemini-4-hydrogen` ($5.93, 58 min) com ganho marginal de Fmax (+0.86 MHz).

---

## 2. Modelos que NÃO funcionaram (9/15 modelos)

### 2A. Chegaram ao juiz oficial, mas falharam em poucos testes (2 modelos)

| Modelo | Execução | Blocos | Chamadas | Tempo LLM | % Racioc. | Custo est. | Placar Juiz | Causa raiz |
|---|---|---:|---:|---:|---:|---:|---:|---|
| **`mistralai/mistral-large-4-0`** | `rv32i_mistral_large4_1` | **7/7** | 125 | 184.3 min | 92% | $3.57 | **38/40** | Falhou só `slt`/`slti` (controle mapeou SLT para código de OR); no laço do juiz entrou em loop de geração de `131.072` tokens (`length`) e a API retornou `HTTP 400`. |
| **`x-ai/grok-4.3`** | `rv32i_grok43_1` / `_2` | 5/5 (v1) · 2/5 (v2) | 99 · 40 | 24.0 · 8.0 min | 62% · 64% | $1.30 · $0.44 | **37/40** (v1) | Falhou `beq`/`blt`/`bltu`; esgotou 12 iterações no juiz (5 patches revertidos pelo portão anti-regressão). Na v2, falhou no formato do orquestrador (`immgen`). |

### 2B. Pararam antes do juiz por limitação do próprio modelo (2 modelos)

| Modelo | Execução | Blocos | Chamadas | Tempo LLM | % Racioc. | Custo est. | Causa raiz |
|---|---|---:|---:|---:|---:|---:|---|
| **`anthropic/claude-haiku-5.5`** | `rv32i_haiku55_1` / `_2` | 6/7 (v1) · 0/7 (v2) | 191 · 57 | 101.9 · 44.3 min | 52% · 50% | $1.30 · $0.55 | Mesmo após o fix do bug de cascata, esgotou as **10 tentativas** da revisão semântica de `cpu` tanto na retomada da v1 quanto do zero na v2 (hipercrítico consigo mesmo nos exemplos de `Test strategy`). |
| **`deepseek/deepseek-v4.1-flash`** | `rv32i_deepseek_v41_flash_1` / `_2` | 0/7 (v1) · 5/7 (v2) | 22 · 150 | 34.2 · 200.8 min | 90% · **95%** | $0.27 · $1.93 | Na v1, erro de formato no orquestrador; na v2 avançou até **5/7**, mas consumiu **95% da saída em raciocínio oculto** (3h20) e estourou o teto de 150 chamadas. |

### 2C. Interrompidos pelo teto mensal de `$50` da chave OpenRouter — não retomados por custo/lentidão (5 modelos)

| Modelo | Execução | Blocos | Chamadas | Tempo LLM | % Racioc. | Custo est. | Diagnóstico |
|---|---|---:|---:|---:|---:|---:|---|
| `qwen/qwen4-max` | `_1` (bug) / `_2` | 0/7 | 41 · 28 | 58.4 · 42.2 min | 47% · 48% | $2.29 · $1.67 | Na v2 aprovou todos os contratos sem cascata e ia iniciar o 1º VHDL quando acabou o saldo (estimativa +$5.84 para terminar). |
| `z-ai/glm-5.4` | `_1` (bug) / `_2` | 0/7 | 51 · 48 | 56.1 · 41.8 min | 85% · 89% | $3.76 · $4.30 | Na v2 passou dos contratos e estava no 1º bloco (`imm_gen`) quando acabou o saldo (estimativa +$8.15). |
| `moonshotai/kimi-k2.7-code` | `_1` | 0/8 | 40 | 122.5 min | **91%** | $2.69 | >2h preso em contratos com saídas truncadas e 91% raciocínio (estimativa +$8.55; não retomado). |
| `deepseek/deepseek-v4-pro-0813` | `_1` | 0/6 | 33 | 126.3 min | **97%** | $2.83 | >2h preso em contratos gastando **97%** da saída em raciocínio oculto (estimativa +$8.48; não retomado). |
| `minimax/minimax-m4` | `_1` | 0/8 | 23 | 122.2 min | 84% | $2.19 | >2h preso em contratos, lentíssimo (~5 min/chamada; estimativa +$12.08; não retomado). |

---

## 3. Achados Transversais para o Artigo

1. **Taxa de sucesso e diversidade de famílias:** **6 de 15 modelos** (40%, cobrindo **4 famílias**: OpenAI, Google, Anthropic e Qwen) geraram CPUs RV32I completas, **40/40** no `spec-riscv-test`, **39/39** no **ACT4 oficial** e **100% sintetizáveis em FPGA** (Cyclone V, 50 MHz).
2. **Preço não prediz sucesso nem qualidade de hardware:** os 3 modelos mais baratos aprovados (`gpt-6-luna` $0.15, `qwen4-35b-a3b` $0.35, `gpt-6.1-terra` $0.65) custaram juntos **$1.15** — **15× menos** que um único `claude-sonnet-5.5` ($17.66) ou `gemini-4-neon` ($16.76) — e atingiram **Fmax equivalente ou superior** (`qwen4-35b` fez 60.10 MHz vs 56.53 MHz do `sonnet-5.5`).
3. **Armadilha do raciocínio excessivo (`>85%` reasoning tokens):** modelos que gastaram 85–97% dos tokens de saída em raciocínio oculto (`deepseek-v4-pro` 97%, `deepseek-v4.1-flash` 95%, `mistral-large-4-0` 92%, `kimi-k2.7-code` 91%, `glm-5.4` 89%) sofreram com latência extrema (2–3h), truncamento (`finish_reason=length`) e baixo throughput por dólar — com a única exceção do `qwen4-35b-a3b` (84%), que ainda fechou por $0.35 graças ao preço mínimo ($0.02/$0.14).
4. **Decomposição enxuta reduz custo e risco de cascata:** `gpt-6.1-terra` (3 blocos) e `gpt-6-luna` (5 blocos) terminaram em 17–20 min; decomposições de 7–8 blocos multiplicaram revisões de contrato e expuseram o bug de cascata `revise_dependencia` (corrigido durante o estudo).
5. **Síntese FPGA (Quartus 25.1) valida qualidade real de RTL:** todas as 6 CPUs aprovadas no ACT4 sintetizaram sem nenhum erro no Quartus (mais estrito que GHDL), com exatamente `1.023–1.024` registradores, `1.238–1.571 ALMs` (+2.8% a +30.5% sobre o gabarito) e `Fmax` entre `56.53` e `60.19 MHz` (-4.6% a -10.4% abaixo dos `63.08 MHz` do gabarito escrito à mão).
6. **Elenco recomendado para as próximas variações (`RV32IMB+Zicond`, `RV32IMC+Zicsr`, pipeline):**
   - **Núcleo econômico (3 famílias, < $1.50/rodada total):** `openai/gpt-6-luna`, `openai/gpt-6.1-terra`, `qwen/qwen4-35b-a3b`
   - **Núcleo intermediário (2 famílias):** `google/gemini-4-hydrogen` e `anthropic/claude-sonnet-5.5` *(dispensando `gemini-4-neon` em favor do `hydrogen`, salvo testes pontuais de teto de dificuldade)*.
