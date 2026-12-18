# CoreMark bare-metal para SpecHDL (sem CSRs)

Port bare-metal do **EEMBC CoreMark** compatível com [`specs/cpu.md`](../../specs/cpu.md)
(reset em `0x00000000`, ROM/RAM virtuais, sem CSRs nem syscalls), mantendo os
5 arquivos fonte oficiais do CoreMark (`.venv/opt/coremark/core_*.c`) **intocados**.

## Como funciona

- [`crt0.S`](crt0.S) inicializa a pilha (`__stack_top`), zera `.bss` e chama `main()`.
- [`core_portme.c`](core_portme.c) grava `1` em `coremark_mark` no `start_time()` e `2` no `stop_time()`; o testbench [`tb_coremark.py`](tb_coremark.py) mede os ciclos exatos entre esses dois marcadores (`elapsed_cycles = stop_cycle - start_cycle`), captura os 5 CRCs oficiais (`seedcrc`, `crclist`, `crcmatrix`, `crcstate`, `crcfinal`) e valida `tohost == 1` (`Correct operation validated`).
- Métrica reportada (simulação RTL, ciclos exatos):
  - `CoreMark/MHz = (ITERATIONS × 1_000_000) / elapsed_cycles`
  - `CoreMark @ Fmax = CoreMark/MHz × Fmax_Quartus_MHz`

## Comandos

```bash
# 1. Compilar os ELFs (rv32i, rv32im, rv32imb_zicond) e validar no Sail 0.17.1
python benchmarks/coremark/build.py --profiles rv32i,rv32im,rv32imb_zicond --iterations 1 --opt=-O2

# 2. Rodar sobre uma CPU VHDL no GHDL + Cocotb
python benchmarks/coremark/run_coremark.py \
  --cpu experimentos/rv32imb_zicond_luna6_1 \
  --elf out/coremark/elfs/coremark_rv32imb_zicond_iter1.elf \
  --out out/coremark/rv32imb_zicond_luna6_1
```
