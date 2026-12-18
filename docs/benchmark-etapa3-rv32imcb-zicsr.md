# Benchmark Etapa 3 — `RV32IMCB + Zicond + Zicsr` (112 instruções, CoreMark + Quartus 25.1)

Avaliação completa das **3 CPUs aprovadas na Etapa 3** (evoluídas via `rvgen gerar --evoluir-de` da Etapa 2, com `48/48` `spec-riscv-test` + `110/110` ACT4 oficial: `I`, `M`, `Zca`, `Zba`, `Zbb`, `Zbs`, `Zicond`, `Zicsr`).

---

## 1. Impacto da Extensão `C` (`Zca`) no Tamanho do Binário CoreMark (`-O2`)

| Perfil ISA (`-march=...`) | `.text` (bytes) | `.data` | `.bss` | Total | Redução `.text` vs. `RV32I` | Redução `.text` vs. `RV32IMB+Zicond` | Ciclos CoreMark (monociclo) | CoreMark/MHz |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `rv32i` | 21.400 B | 44 B | 2.056 B | 23.500 B | — | — | 712.321 | 1,4039 |
| `rv32im` | 20.580 B | 44 B | 2.048 B | 22.672 B | -3,8% | — | 279.945 | 3,5721 |
| `rv32imb_zicond` | 20.552 B | 44 B | 2.056 B | 22.652 B | -4,0% | — | 276.011 | 3,6230 |
| **`rv32imcb_zicond`** (`C`/`Zca`) | **17.072 B** | 44 B | 2.048 B | **19.164 B** | **-20,2%** | **-16,9%** | **276.011** | **3,6230** |

Todas as 3 CPUs da Etapa 3 executaram `coremark_rv32imcb_zicond_iter1.elf` em exatamente **`276.011` ciclos** com os **5/5 CRCs oficiais** (`0xe9f5 / 0xe714 / 0x1fd7 / 0x8e3a / 0xe714`).

---

## 2. Síntese FPGA — Quartus Prime Lite `25.1std.0.1129` (Cyclone V `5CEBA4F23C7` @ 50 MHz)

| CPU Etapa 3 (`RV32IMCB+Zicond+Zicsr`) | Modelo | Custo Evolução | Blocos | ALMs (% / Δ vs. E2) | Regs (Δ vs. E2) | DSPs | Fmax (85 °C) | Potência Total (Din.) | CoreMark @ Fmax |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `rv32imcb_zicsr_from_..._gpt61_terra_1` | `openai/gpt-6.1-terra` | `$1,33` | 5 | 5.503 (30% · +623) | 1.311 (+288) | 9 | **10,08 MHz** | 660,0 mW (428,3) | **36,52** |
| `rv32imcb_zicsr_from_..._luna6_1` | `openai/gpt-6-luna` | **`$0,21`** | 5 | 5.412 (29% · +534) | 1.310 (+287) | 9 | 9,83 MHz | **526,9 mW (312,5)** | **35,61** |
| `rv32imcb_zicsr_from_..._gemini4_hydrogen_1` | `google/gemini-4-hydrogen` | `$8,14` | 9 | **5.209 (28% · +549)** | 1.312 (+289) | 9 | 9,21 MHz | 742,9 mW (498,2) | **33,37** |

---

## 3. Panorama Completo das 4 Etapas (`gpt-6-luna` como linha evolutiva de referência)

| Etapa | ISA & Microarquitetura | Insts. | ACT4 | Custo | `.text` CoreMark | CPI | ALMs | Regs | Fmax | **CoreMark @ Fmax** |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **Etapa 1** | `RV32I` monociclo | 37 | 39/39 | `$0,15` | 21.400 B | 1,000 | 1.238 | 1.024 | 56,82 MHz | 79,77 |
| **Etapa 2** | `RV32IMB+Zicond` monociclo | 76 | 78/78 | `$0,15` | 20.552 B | 1,000 | 4.878 | 1.023 | 10,23 MHz | 37,06 |
| **Etapa 3** | `RV32IMCB+Zicond+Zicsr` monociclo *(evoluída da E2)* | **112** | **110/110** | `$0,21` | **17.072 B (-20%)** | 1,000 | 5.412 | 1.310 | 9,83 MHz | 35,61 |
| **Etapa 4** | `RV32IMB+Zicond` **pipeline 5 est. + div iter.** *(evoluída da E2)* | 76 | 78/78 | `$0,55` | 20.552 B | **1,304** | **2.726** | 1.569 | **59,29 MHz** | **164,70** |

### Achados principais da Etapa 3
1. **Custo de área previsível e enxuto para `C + Zicsr/M-mode`:** adicionar **+36 instruções** (descompressor `RV32C` 16→32 bits + banco de CSRs M-mode + tratamento síncrono de exceções) custou apenas **`+534` a `+623` ALMs (+11%–13%)** e exatamente **`+287` a `+289` Flip-Flops** (correspondendo ao banco de CSRs: `mstatus`, `mtvec`, `mscratch`, `mepc`, `mcause`, `mtval`, `mcycle[63:0]` e `minstret[63:0]`), em troca de **-16,9% no tamanho do código `.text`** no CoreMark (`-20,2%` sobre `RV32I`).
2. **Impacto quase nulo na `Fmax`:** a frequência permaneceu estável em `9,21–10,08 MHz` (`Δ ≤ 0,4 MHz` vs. Etapa 2), confirmando que o descompressor `C` e o banco `Zicsr` não degradam o caminho crítico — que continua dominado exclusivamente pela divisão combinacional de 32 bits na arquitetura monociclo.
