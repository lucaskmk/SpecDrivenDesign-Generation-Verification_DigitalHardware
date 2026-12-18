# Validacao em Silicio — Terasic DE5a-Net (Arria 10 `10AX115N2F45E1SG`)

- **Atualizado em:** 2026-12-17 23:31:49
- **Total testadas:** 23 | **PASS:** 22 | **HW_FAIL:** 0 | **COMPILE_FAIL:** 1
- **Clock:** Memória M20K @ `50 MHz`, CPU @ `6,25 MHz` (divisor síncrono `÷8`, `0` PLLs)

| # | Etapa | CPU | Perfil MIF | Status | Ciclos HW | CoreMark/MHz | ALMs | Regs | DSPs | Slack `clk_cpu` | Tempo |
|---:|---|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| 1 | Etapa 5 (Pipe5 RV32IMFCB+FPU) | `pipe5_rv32imfcb_from_pipe5_gemini4_hydrogen_1` | `rv32imcb_zicond` | **PASS** | 359,998 | 2.7778 | 7,235 | 4,132 | 10 | +10.94 ns | 497s |
| 2 | Etapa 5 (Pipe5 RV32IMFCB+FPU) | `pipe5_rv32imfcb_from_pipe5_gpt61_terra_1` | `rv32imcb_zicond` | **PASS** | 359,998 | 2.7778 | 10,118 | 4,123 | 10 | +10.73 ns | 578s |
| 3 | Etapa 4 (Pipe5 RV32IMB) | `pipe5_from_rv32imb_zicond_gemini4_hydrogen_1` | `rv32imb_zicond` | **PASS** | 359,998 | 2.7778 | 2,753 | 2,212 | 9 | +13.83 ns | 407s |
| 4 | Etapa 4 (Pipe5 RV32IMB) | `pipe5_from_rv32imb_zicond_gpt61_terra_1` | `rv32imb_zicond` | **PASS** | 359,998 | 2.7778 | 3,070 | 2,217 | 9 | +13.88 ns | 405s |
| 5 | Etapa 4 (Pipe5 RV32IMB) | `pipe5_from_rv32imb_zicond_luna6_1` | `rv32imb_zicond` | **PASS** | 359,998 | 2.7778 | 3,131 | 2,178 | 9 | +14.21 ns | 412s |
| 6 | Etapa 3 (RV32IMCB+Zicsr) | `rv32imcb_zicsr_from_rv32imb_zicond_gemini4_hydrogen_1` | `rv32imcb_zicond` | **PASS** | 276,011 | 3.6230 | 5,735 | 2,173 | 9 | -36.44 ns | 614s |
| 7 | Etapa 3 (RV32IMCB+Zicsr) | `rv32imcb_zicsr_from_rv32imb_zicond_gpt61_terra_1` | `rv32imcb_zicond` | **PASS** | 276,011 | 3.6230 | 6,102 | 2,084 | 9 | -31.79 ns | 566s |
| 8 | Etapa 3 (RV32IMCB+Zicsr) | `rv32imcb_zicsr_from_rv32imb_zicond_luna6_1` | `rv32imcb_zicond` | **PASS** | 276,011 | 3.6230 | 5,984 | 2,141 | 9 | -31.07 ns | 585s |
| 9 | Etapa 2 (RV32IMB+Zicond) | `rv32imb_zicond_gemini4_hydrogen_1` | `rv32imb_zicond` | **PASS** | 276,011 | 3.6230 | 5,244 | 1,855 | 9 | -34.42 ns | 586s |
| 10 | Etapa 2 (RV32IMB+Zicond) | `rv32imb_zicond_gpt61_terra_1` | `rv32imb_zicond` | **PASS** | 276,011 | 3.6230 | 5,420 | 1,806 | 9 | -29.56 ns | 546s |
| 11 | Etapa 2 (RV32IMB+Zicond) | `rv32imb_zicond_luna6_1` | `rv32imb_zicond` | **PASS** | 276,011 | 3.6230 | 5,498 | 1,823 | 9 | -29.38 ns | 530s |
| 12 | Etapa 2 (RV32IMB+Zicond) | `rv32imb_zicond_qwen4_35b_1` | `rv32imb_zicond` | **PASS** | 276,011 | 3.6230 | 5,618 | 1,823 | 18 | -30.83 ns | 552s |
| 13 | Etapa 1 (RV32I) | `rv32i_gemini4_hydrogen_1` | `rv32i` | **PASS** | 712,322 | 1.4039 | 1,947 | 1,620 | 0 | +6.21 ns | 379s |
| 14 | Etapa 1 (RV32I) | `rv32i_gemini4_neon_1` | `rv32i` | **PASS** | 712,322 | 1.4039 | 1,966 | 1,629 | 0 | +6.71 ns | 381s |
| 15 | Etapa 1 (RV32I) | `rv32i_gpt61_terra_1` | `rv32i` | **PASS** | 712,322 | 1.4039 | 2,061 | 1,628 | 0 | +7.17 ns | 380s |
| 16 | Etapa 1 (RV32I) | `rv32i_luna6_1` | `rv32i` | **PASS** | 712,322 | 1.4039 | 1,734 | 1,625 | 0 | +6.76 ns | 380s |
| 17 | Etapa 1 (RV32I) | `rv32i_qwen4_35b_2` | `rv32i` | **PASS** | 712,322 | 1.4039 | 1,815 | 1,626 | 0 | +8.01 ns | 381s |
| 18 | Etapa 1 (RV32I) | `rv32i_sonnet55_1` | `rv32i` | **PASS** | 712,322 | 1.4039 | 1,857 | 1,624 | 0 | +6.40 ns | 380s |
| 19 | Hibrido (RV32I) | `hibrido_n2a_rv32i_luna6_rtl_tb_deepseek_v41_flash_1` | `rv32i` | **PASS** | 712,322 | 1.4039 | 1,756 | 1,611 | 0 | +8.29 ns | 371s |
| 20 | Hibrido (RV32I) | `hibrido_n2a_rv32i_luna6_rtl_tb_qwen4_35b_1` | `rv32i` | **PASS** | 712,322 | 1.4039 | 1,657 | 1,627 | 0 | +6.66 ns | 375s |
| 21 | Hibrido (RV32I) | `hibrido_n2b_rv32i_luna6_rtl_tbfull_qwen4_35b_1` | `rv32i` | **PASS** | 712,322 | 1.4039 | 1,788 | 1,661 | 0 | +6.54 ns | 381s |
| 22 | Hibrido (RV32I) | `hibrido_rv32i_orq_luna6_rtl_deepseek_v41_flash_1` | `rv32i` | **PASS** | 712,322 | 1.4039 | 2,045 | 1,613 | 0 | +8.12 ns | 380s |
| 23 | Hibrido (RV32I) | `hibrido_rv32i_orq_luna6_rtl_qwen4_35b_1` | `rv32i` | **COMPILE_FAIL** | - | - | - | - | - | - | 14s |

## Detalhes de falhas
- **`hibrido_rv32i_orq_luna6_rtl_qwen4_35b_1`** (COMPILE_FAIL): Error (10327): VHDL error at alu.vhd(80): can't determine definition of operator ""sra"" -- found 0 possible definitions File: /home/soc/spec-riscv/experimentos/hibrido_rv32i_orq_luna6_rtl_qwen4_35b_1/src/alu.vhd Line: 80 | Error (10411): VHDL Type Conversion error at alu.vhd(79): can't determine type of object or expression near text or symbol "std_logic_vector" File: /home/soc/spec-riscv/experimentos/hibrido_rv32i_orq_luna6_rtl_qwen4_35b_1/src/alu.vhd Line: 79 | Error: Quartus Prime Analysis & Synthesis was unsuccessful. 2 errors, 0 warnings
