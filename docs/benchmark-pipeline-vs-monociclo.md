# Benchmark Comparativo — Monociclo vs. Pipeline 5 Estágios (CoreMark + Quartus 25.1)

Avaliação física e de desempenho real comparando a evolução controlada no SpecHDL:

- **Etapa 1 (`RV32I` monociclo, 37 instruções):** referência manual (`rv32i_gabarito`) + LLMs aprovadas.
- **Etapa 2 (`RV32IMB + Zicond` monociclo, 76 instruções):** divisão/resto combinacionais em 1 ciclo + referência manual `rv32im_gabarito`.
- **Etapa 4 (`RV32IMB + Zicond` pipeline 5 estágios + divisor iterativo, 76 instruções):** evoluída via `rvgen gerar --evoluir-de` diretamente das CPUs da Etapa 2, com arquitetura auditada deterministicamente em [`auditoria-estrategias-pipeline.md`](auditoria-estrategias-pipeline.md).

**Ambiente determinístico comum (sem IA):**
- **Conferência funcional:** `spec-riscv-test` (`48/48`) + **ACT4** (`78/78` ELFs oficiais: `I`, `M`, `Zba`, `Zbb`, `Zbs`, `Zicond`).
- **Benchmark C bare-metal:** EEMBC **CoreMark** (`PERFORMANCE_RUN=1`, `ITERATIONS=1`, GCC `15.2.0 -O2 -funroll-loops -finline-functions`), todos aprovados nos **5/5 CRCs oficiais** (`0xe9f5 / 0xe714 / 0x1fd7 / 0x8e3a / 0xe714`).
- **Síntese FPGA:** **Quartus Prime Lite `25.1std.0.1129`**, alvo **Cyclone V `5CEBA4F23C7`**, `VHDL_2008`, clock constraint `50 MHz` (Slow 1100 mV 85 °C).

---

## 1. Tabela Principal — Monociclo (Etapas 1 e 2) vs. Pipeline 5 Estágios (Etapa 4)

| Etapa / CPU | ISA & Microarq. | Custo LLM | Ciclos CoreMark | CPI | CoreMark/MHz | ALMs (%) | Regs (FFs) | DSPs | **Fmax (85 °C)** | Fechou 50 MHz? | Potência Total (Din.) | **CoreMark @ Fmax** |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|:---:|---:|---:|
| *E1 · `rv32i_gabarito` (manual)* | `RV32I` monociclo | — | 712.321 | 1,000 | 1,4039 | 1.204 (7%) | 1.023 | 0 | 63,08 MHz | Sim | — | **88,56** |
| *E2 · `rv32im_gabarito` (manual)* | `RV32IM` monociclo | — | 279.945 | 1,000 | 3,5721 | 4.039 (22%) | 1.023 | 3 | 10,21 MHz | Não | 500,9 mW (278,7) | **36,47** |
| E2 · `rv32imb_zicond_luna6_1` | `RV32IMB+Zicond` monociclo | `$0,15` | 276.011 | 1,000 | **3,6230** | 4.878 (26%) | 1.023 | 9 | 10,23 MHz | Não | 487,5 mW (276,3) | **37,06** |
| E2 · `rv32imb_zicond_gpt61_terra_1` | `RV32IMB+Zicond` monociclo | `$0,93` | 276.011 | 1,000 | **3,6230** | 4.880 (26%) | 1.023 | 9 | 10,08 MHz | Não | 481,2 mW (267,4) | **36,52** |
| E2 · `rv32imb_zicond_gemini4_hydrogen_1` | `RV32IMB+Zicond` monociclo | `$7,21` | 276.011 | 1,000 | **3,6230** | 4.660 (25%) | 1.023 | 9 | 9,38 MHz | Não | 781,4 mW (418,1) | **33,98** |
| **E4 · `pipe5_..._luna6_1`** | `RV32IMB+Zicond` **pipe 5 est.** | **`$0,55`** | **359.998** | **1,304** | **2,7778** | 2.726 (15%) | 1.569 | 9 | **59,29 MHz** | **Sim** (+2,93 ns) | 276,7 mW (55,7) | **164,70** |
| **E4 · `pipe5_..._gemini4_hydrogen_1`** | `RV32IMB+Zicond` **pipe 5 est.** | `$6,36` | **359.998** | **1,304** | **2,7778** | **2.294 (12%)** | 1.652 | 9 | **59,17 MHz** | **Sim** (+3,10 ns) | **257,1 mW (35,4)** | **164,36** |
| **E4 · `pipe5_..._gpt61_terra_1`** | `RV32IMB+Zicond` **pipe 5 est.** | `$2,62` | **359.998** | **1,304** | **2,7778** | 2.515 (14%) | 1.547 | 9 | **57,79 MHz** | **Sim** (+2,53 ns) | 262,6 mW (40,7) | **160,53** |

---

## 2. Ganhos Diretos da Evolução Monociclo (Etapa 2) → Pipeline 5 Estágios (Etapa 4)

| Modelo | Δ `Fmax` | Δ `ALMs` (Área) | Δ `Regs` (FFs) | Δ Potência Dinâmica | Δ `CoreMark @ Fmax` |
|---|---:|---:|---:|---:|---:|
| `openai/gpt-6-luna` | **5,80×** (`10,23 → 59,29 MHz`) | **-44,1%** (`4.878 → 2.726`) | **+546 FFs** (`1.023 → 1.569`) | **-79,8%** (`276,3 → 55,7 mW`) | **4,44×** (`37,06 → 164,70`) |
| `openai/gpt-6.1-terra` | **5,73×** (`10,08 → 57,79 MHz`) | **-48,5%** (`4.880 → 2.515`) | **+524 FFs** (`1.023 → 1.547`) | **-84,8%** (`267,4 → 40,7 mW`) | **4,40×** (`36,52 → 160,53`) |
| `google/gemini-4-hydrogen` | **6,31×** (`9,38 → 59,17 MHz`) | **-50,8%** (`4.660 → 2.294`) | **+629 FFs** (`1.023 → 1.652`) | **-91,5%** (`418,1 → 35,4 mW`) | **4,84×** (`33,98 → 164,36`) |

---

## 3. Achados Principais para o Artigo

1. **Superação completa do gargalo da Etapa 2 (`Fmax` + Área + Potência ao mesmo tempo):** evoluir `RV32IMB+Zicond` de monociclo para pipeline de 5 estágios com divisor iterativo (34 ciclos) não só multiplicou a **`Fmax` em ~6×** (`~10 MHz → ~59 MHz`, fechando timing de `50 MHz` com folga positiva de `+2,5` a `+3,1 ns` em todas as 3 CPUs), como **cortou a área de lógica pela metade (-44% a -51% ALMs)** e **reduziu a potência dinâmica de núcleo em 80% a 92%** pela remoção do divisor combinacional de 32 bits.
2. **Equivalência ciclo a ciclo no CoreMark sob 3 arquiteturas VHDL distintas:** apesar de os 3 modelos terem adotado 3 estratégias distintas de posicionamento de registradores de pipeline e muxes de forwarding (`auditoria-estrategias-pipeline.md`), todos executaram o CoreMark completo em **exatamente `359.998` ciclos** (`CPI = 1,304`, `2,7778 CoreMark/MHz`), confirmando a aderência exata ao contrato de hazards (`0` stalls em forwarding, `1` ciclo em *load-use*, `2` ciclos em *branch/JAL*, `34` ciclos em `DIV/REM`).
3. **Throughput real (`CoreMark @ Fmax`) quase 2× acima do gabarito manual `RV32I`:** `pipe5_luna6` (`164,70` CoreMark, gerado por **`$0,55`**) e `pipe5_gemini4_hydrogen` (`164,36` CoreMark, menor área com `2.294 ALMs` e menor potência com `257,1 mW`) atingem **1,86×** o desempenho efetivo do `rv32i_gabarito` manual (`88,56`) e **4,4×–4,8×** o desempenho da própria Etapa 2 monociclo (`34–37`).
4. **Diferenças físicas entre estratégias das LLMs:** a abordagem clássica Patterson & Hennessy do `gemini-4-hydrogen` (seletores em `forwarding_unit` + muxes no `cpu.vhd`) alcançou a **menor área (`2.294 ALMs`, 12%)** e **menor potência dinâmica (`35,4 mW`)**, enquanto a decomposição mais modular do `gpt-6-luna` (12 blocos com 4 entidades dedicadas de registradores de pipeline) obteve a **maior `Fmax` (`59,29 MHz`)** e o **menor custo de geração (`$0,55`)**.
