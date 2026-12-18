# ACT4 (`riscv-arch-test`) como última camada de verificação

Esta pasta guarda a configuração de alvo (*DUT config*) do framework **ACT4**
(`github.com/riscv/riscv-arch-test`, ramo `act4`) para CPUs que seguem
[`specs/cpu.md`](../../specs/cpu.md).

O `spec-riscv-test` continua sendo o juiz rápido e primário do `rvgen`; o
**ACT4** (`spec-riscv-act`) atua como **última camada determinística** (sem IA),
executada depois que a CPU já passou no `spec-riscv-test`, reaproveitando o
mesmo testbench Cocotb ([`tb_riscv.py`](../spec_riscv_test/tb_riscv.py)).

## Política de compilação e reuso de ELFs (guia para agentes)

Os ELFs auto-verificáveis do ACT4 são compilados **uma vez por perfil
arquitetural (ISA/UDB)** — **nunca** uma vez por CPU gerada ou por modelo de LLM.

- **Mesmo perfil, várias CPUs/LLMs → 100% reutilizável:** os ELFs de um perfil
  (por exemplo `spechdl_rv32i`, com 39 ELFs em `work/spechdl_rv32i/elfs/`)
  validam qualquer CPU daquele perfil (gabarito ou qualquer LLM/rodada) sem
  recompilar.
- **Extensões aditivas não-privilegiadas (`I`, `M`, `Zba/Zbb/Zbs`, `Zicond`) →
  reutilizáveis por subpasta:** o ACT4 organiza os binários por extensão
  (`elfs/rv32i/I/`, `elfs/rv32i/M/`, etc.) e `spec-riscv-act --extensions ...`
  filtra somente as extensões implementadas pela CPU. Assim, os ELFs de `I`
  também servem para CPUs RV32IM, RV32IB ou RV32I+Zicond.
- **Quando é obrigatório criar/compilar um perfil ACT4 separado:**
  - **`RV32E`**: altera a base para 16 registradores (`x0..x15`); ELFs de
    `RV32I` usam `x16..x31` e não rodam em `RV32E`.
  - **`RV32C`**: altera o alinhamento de PC/desvios (2 bytes em vez de 4) e
    gera instruções comprimidas de 16 bits.
  - **`Zicsr` / `Sm` (modo privilegiado)** e **`RV32F`** (que depende de
    `fcsr`/`mstatus.FS`): alteram o código de boot/traps
    (`STANDARD_SM_SUPPORTED`) e o conjunto de testes gerados pelo UDB/Sail.

### Regras de contrato para perfis não-privilegiados (sem CSR)

- Em `spechdl_<perfil>.yaml`: `Sm 1.11.0` é declarado apenas porque o UDB exige
  `Sm` para expressar `MXLEN: 32`.
- Em `test_config_<perfil>.yaml`: manter `include_priv_tests: False` e apontar
  `dut_include_dir` para o subdiretório do perfil (ex.: `rv32i/`, `rv32im/`)
  contendo `sail.json` compatível com o perfil e `rvmodel_macros.h`.
- Em [`rvmodel_macros.h`](rvmodel_macros.h): **não** definir
  `STANDARD_SM_SUPPORTED` (evita emitir prólogo/handler com CSRs). A terminação
  usa `tohost` (`1` = PASS, `3` = FAIL) e o linker script [`link.ld`](link.ld)
  posiciona `rvtest_entry_point` em `0x00000000`.

## Estrutura dos arquivos

- `test_config_rv32i.yaml` / `test_config_rv32im.yaml`: entrada para `CONFIG_FILES=` do ACT4.
- `spechdl_rv32i.yaml` / `spechdl_rv32im.yaml`: configuração UDB completa do perfil.
- `rv32i/sail.json` / `rv32im/sail.json`: configuração do modelo de referência Sail `0.17.1` (validável com `sail_riscv_sim --config <arquivo> --validate-config`).
- `rvmodel_macros.h` e `link.ld`: macros de modelo (`tohost`) e mapa de memória compartilhados.

## 1. Gerar os ELFs auto-verificáveis do ACT4 (uma vez por perfil)

No ambiente local do repositório, `sail_riscv_sim` (`0.17.1`), `riscv64-unknown-elf-gcc`
(`15.2.0`), `riscv-arch-test` (ramo `act4`) e os pacotes `act`/`testgen`/`covergroupgen`
ficam em `.venv/` e `.venv/opt/`. Para compilar um perfil:

```bash
# Perfil RV32I (gera work/spechdl_rv32i/elfs/ com 39 ELFs)
VIRTUAL_ENV=$PWD/.venv PATH="$PWD/.venv/bin:$PATH" \
  make -C .venv/opt/riscv-arch-test UV= MISE= \
  EXTENSIONS=I \
  CONFIG_FILES=$PWD/spec-riscv-test/act4/test_config_rv32i.yaml \
  elfs

# Perfil RV32IM (gera work/spechdl_rv32im/elfs/)
VIRTUAL_ENV=$PWD/.venv PATH="$PWD/.venv/bin:$PATH" \
  make -C .venv/opt/riscv-arch-test UV= MISE= \
  EXTENSIONS=I,M \
  CONFIG_FILES=$PWD/spec-riscv-test/act4/test_config_rv32im.yaml \
  elfs

# Perfil RV32IMB + Zicond (Etapa 2: gera work/spechdl_rv32imb_zicond/elfs/ com 78 ELFs)
VIRTUAL_ENV=$PWD/.venv PATH="$PWD/.venv/bin:$PATH" \
  make -C .venv/opt/riscv-arch-test UV= MISE= \
  EXTENSIONS=I,M,Zba,Zbb,Zbs,Zicond \
  CONFIG_FILES=$PWD/spec-riscv-test/act4/test_config_rv32imb_zicond.yaml \
  elfs

# Perfil RV32IMCB + Zicond + Zicsr (Etapa 3: gera work/spechdl_rv32imcb_zicond_zicsr/elfs/ com 110 ELFs)
VIRTUAL_ENV=$PWD/.venv PATH="$PWD/.venv/bin:$PATH" \
  make -C .venv/opt/riscv-arch-test UV= MISE= \
  EXTENSIONS=I,M,Zca,Zba,Zbb,Zbs,Zicond,Zicsr \
  CONFIG_FILES=$PWD/spec-riscv-test/act4/test_config_rv32imcb_zicond_zicsr.yaml \
  elfs

# Perfil RV32IMFCB + Zicond + Zicsr (Etapa 5: gera work/spechdl_rv32imfcb_zicond_zicsr/elfs/ com 194 ELFs)
VIRTUAL_ENV=$PWD/.venv PATH="$PWD/.venv/bin:$PATH" \
  make -C .venv/opt/riscv-arch-test UV= MISE= \
  EXTENSIONS=I,M,F,Zca,Zcf,Zba,Zbb,Zbs,Zicond,Zicsr \
  CONFIG_FILES=$PWD/spec-riscv-test/act4/test_config_rv32imfcb_zicond_zicsr.yaml \
  elfs
```

Ao adicionar um novo perfil (ex.: `rv32e`, `rv32ic`, `rv32ib`, `rv32i_zicond`,
`rv32i_zicsr`), crie `test_config_<perfil>.yaml`, `spechdl_<perfil>.yaml` e
`<perfil>/sail.json` + `<perfil>/rvmodel_macros.h` seguindo o padrão acima e
compile uma única vez com `make ... elfs`.

## 2. Rodar o ACT4 isoladamente sobre qualquer CPU

```bash
spec-riscv-act \
  --cpu experimentos/rv32i_luna6_1 \
  --act-elfs .venv/opt/riscv-arch-test/work/spechdl_rv32i/elfs \
  --extensions I \
  --out out/act4/rv32i_luna6_1
```

Ou pelo `rvgen`:

```bash
python -m rvgen act experimentos/rv32i_luna6_1 \
  --act-elfs .venv/opt/riscv-arch-test/work/spechdl_rv32i/elfs \
  --extensoes I
```

Se houver arquivos de assinatura de referência (`.reference_output` ou `.sig`)
junto aos ELFs ou em `--reference-dir`, o `spec-riscv-act` também compara
`begin_signature`..`end_signature` palavra por palavra contra a referência Sail.

## 3. Ativar como última camada no `rvgen gerar` / `retomar`

```bash
python -m rvgen gerar minha_cpu \
  --provedor openrouter --modelo openai/gpt-6-luna \
  --testes-componentes --gates-componentes --regressoes-componentes \
  --act-elfs .venv/opt/riscv-arch-test/work/spechdl_rv32i/elfs \
  --act-extensoes I
```

Você também pode definir `RVGEN_ACT_ELFS=/caminho/dos/elfs` no ambiente ou
`.env` e passar apenas `--act`.

## 4. Realimentação no laço de correção (padrão; `--act-blind` desativa)

Por padrão, quando `--act` / `--act-elfs` está ativo no `rvgen gerar` ou `retomar`,
falhas do ACT4 são realimentadas no laço de correção (com extração automática de
`act_failure` de `begin_failure_scratch`, erros de runtime do `sim.log`, re-execução
focada rápida, portões de zero regressão e preservação do placar *blind*). Para rodar
apenas como camada cega ao final, passe `--act-blind`.

Veja a documentação completa em
[`docs/act4-realimentacao-no-loop.md`](../../docs/act4-realimentacao-no-loop.md).
