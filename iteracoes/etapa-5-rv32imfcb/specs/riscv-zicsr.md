# Zicsr + M-mode mínimo — referência de implementação

Fonte: RISC-V Unprivileged ISA (`Zicsr` v2.0) e RISC-V Privileged Architecture
v1.12, perfil **Machine-mode only (M-only)** (RISC-V International, CC-BY-4.0).

Este arquivo estende `riscv-rv32i.md` (ou `riscv-rv32e.md`) adicionando acesso
a registradores de controle e estado (CSRs), instruções de sistema (`ECALL`,
`EBREAK`, `MRET`) e tratamento síncrono de exceções em modo M. Interrupções
externas/temporizador assíncronas e modos S/U ficam fora de escopo deste perfil
mínimo (podendo ser acrescentados depois com portas de interrupção).

> Status no repositório: especificação de referência pronta para novas iterações;
> o `riscv-tests` oficial já inclui `rv32mi`, mas a habilitação no `rvgen` exige
> cadastrar o perfil em `rvgen/contrato.py`, `rvgen/riscv_asm.py` e no
> `spec-riscv-test`.

## Codificação (`opcode = 0x73`, `1110011` = SYSTEM)

### Instruções `Zicsr` (6 instruções)

Campo de endereço do CSR: `csr = instr[31:20]` (12 bits sem sinal).
Imediato sem sinal das formas `I`: `zimm = 27'b0 || instr[19:15]`.

| Instrução | `funct3` | Leitura do CSR | Escrita no CSR |
|---|---:|---|---|
| `CSRRW` | `0x1` | lê para `rd` (omitida se `rd = x0`) | escreve `rs1` |
| `CSRRS` | `0x2` | lê para `rd` | `CSR <- CSR OR rs1` (omitida se `rs1 = x0`) |
| `CSRRC` | `0x3` | lê para `rd` | `CSR <- CSR AND (NOT rs1)` (omitida se `rs1 = x0`) |
| `CSRRWI` | `0x5` | lê para `rd` (omitida se `rd = x0`) | escreve `zimm` |
| `CSRRSI` | `0x6` | lê para `rd` | `CSR <- CSR OR zimm` (omitida se `zimm = 0`) |
| `CSRRCI` | `0x7` | lê para `rd` | `CSR <- CSR AND (NOT zimm)` (omitida se `zimm = 0`) |

### Instruções de sistema e trap (`funct3 = 0x0`, `rs1 = 0`, `rd = 0`)

| Instrução | Palavra exata (`instr[31:0]`) | `funct12` | Efeito |
|---|---:|---:|---|
| `ECALL` | `0x00000073` | `0x000` | dispara trap síncrono com `mcause = 11` |
| `EBREAK` | `0x00100073` | `0x001` | dispara trap síncrono com `mcause = 3` |
| `MRET` | `0x30200073` | `0x302` | retorna do trap: `pc <- mepc`, `MIE <- MPIE`, `MPIE <- 1` |

## Mapa mínimo de CSRs (modo M)

Endereços com `csr[11:10] = "11"` são **somente leitura** (MRO/RO): qualquer
tentativa efetiva de escrita neles deve disparar exceção de instrução ilegal
(`mcause = 2`).

| Endereço | Nome | Acesso | Semântica e campos obrigatórios |
|---:|---|---|---|
| `0x001` | `fflags` | URW | Flags cumulativas IEEE-754 (`bits[4:0]` = `NV, DZ, OF, UF, NX`); bits `[31:5] = 0`. Espelho dos bits `[4:0]` de `fcsr`. |
| `0x002` | `frm` | URW | Modo de arredondamento dinâmico (`bits[2:0]`); bits `[31:3] = 0`. Espelho dos bits `[7:5]` de `fcsr`. |
| `0x003` | `fcsr` | URW | `bits[7:5] = frm`, `bits[4:0] = fflags`, bits `[31:8] = 0`. |
| `0x300` | `mstatus` | MRW | `MIE = bit 3`, `MPIE = bit 7`, `MPP = bits[12:11]` (fixo `"11"` em M-only), `FS = bits[14:13]` (WARL, aceita `"00"`, `"01"`, `"10"`, `"11"`; quando `F` modifica estado FP, passa para `"11"` se `FS /= "00"`). Demais bits retornam `0` (WARL). |
| `0x301` | `misa` | MRW (WARL) | `MXL = bits[31:30] = "01"` (32 bits) + bits das extensões ativas (`I`=bit 8, `E`=bit 4, `M`=bit 12, `A`=bit 0, `C`=bit 2, `F`=bit 5). Escritas podem ser ignoradas. |
| `0x305` | `mtvec` | MRW | `BASE = mtvec[31:2] || "00"`, `MODE = mtvec[1:0]`. Para exceções síncronas, o PC de trap é sempre `BASE`. |
| `0x340` | `mscratch` | MRW | Registrador de 32 bits de uso livre em modo M. |
| `0x341` | `mepc` | MRW | Endereço da instrução que causou o trap. `mepc[0] = 0`; sem extensão `C`, `mepc[1:0] = "00"` (WARL). |
| `0x342` | `mcause` | MRW | Bit 31 = `0` (exceção síncrona); bits `[30:0]` = código da causa. |
| `0x343` | `mtval` | MRW | Valor auxiliar do trap (endereço desalinhado, palavra da instrução ilegal ou `0`). |
| `0xB00` / `0xB80` | `mcycle` / `mcycleh` | MRW | Contador de 64 bits de ciclos de clock (incrementa 1 por borda de subida fora de reset; escrita explícita vence o incremento no mesmo ciclo). |
| `0xB02` / `0xB82` | `minstret` / `minstreth` | MRW | Contador de 64 bits de instruções concluídas (não conta instruções que sofreram trap). |
| `0xC00` / `0xC80` | `cycle` / `cycleh` | RO | Espelho somente leitura de `mcycle` / `mcycleh`. |
| `0xC02` / `0xC82` | `instret` / `instreth` | RO | Espelho somente leitura de `minstret` / `minstreth`. |
| `0xF14` | `mhartid` | MRO | Constante `0x00000000`. |

## Códigos de exceção síncrona (`mcause`)

| Código | Causa | `mtval` sugerido |
|---:|---|---|
| `0` | Instruction address misaligned (alvo de salto/branch com bit 1 = 1 quando sem `C`) | endereço-alvo |
| `2` | Illegal instruction (opcode desconhecido, escrita em CSR RO, CSR inexistente) | `instr_data` |
| `3` | Breakpoint (`EBREAK`) | `pc` (ou `0`) |
| `4` | Load address misaligned (ex.: `LH` com bit 0 = 1, `LW` com bits `[1:0] /= "00"`) | `data_addr` |
| `6` | Store/AMO address misaligned (ex.: `SH` com bit 0 = 1, `SW` com bits `[1:0] /= "00"`) | `data_addr` |
| `11` | Environment call from M-mode (`ECALL`) | `0` |

## Regras gerais de atomicidade e traps

- **Atomicidade de CSR:** leitura e escrita acontecem na mesma instrução: `rd`
  recebe o valor **anterior** do CSR; se `rd = rs1`, o valor lido de `rs1` antes
  da borda é usado na escrita do CSR.
- **Efeitos colaterais suprimidos:** em `CSRRS`/`CSRRC` com `rs1 = x0` (ou
  `CSRRSI`/`CSRRCI` com `zimm = 0`), **nenhuma escrita** ocorre — portanto ler
  um CSR somente leitura (`cycle`, `mhartid`) com `CSRRS rd, csr, x0` é legal e
  **não** gera trap.
- **Entrada em trap síncrono:** na borda de subida da instrução que falha:
  1. `mepc <- pc` (endereço da instrução que causou a exceção);
  2. `mcause <- código da exceção` (bit 31 = `0`);
  3. `mtval <- valor auxiliar`;
  4. `mstatus.MPIE <- mstatus.MIE`, `mstatus.MIE <- 0`, `mstatus.MPP <- "11"`;
  5. `pc <- mtvec[31:2] || "00"`;
  6. **Nenhuma escrita** em `rd` nem na RAM (`data_write = '0'`) ocorre nesse ciclo.
- **Saída de trap (`MRET`):** `pc <- mepc`, `mstatus.MIE <- mstatus.MPIE`,
  `mstatus.MPIE <- 1`, `mstatus.MPP <- "11"`.
- **Reset assíncrono (`rst = '1'`):** `pc = 0`, `mstatus.MIE = 0`, `mstatus.MPP = "11"`,
  `mcause = 0`, `mepc = 0`, `mtvec = 0`, `mscratch = 0`, `mtval = 0`,
  `mcycle = 0`, `minstret = 0`.

## Exemplos para conferir

| Sequência | Resultado esperado |
|---|---|
| `CSRRW x1, mscratch, x2` (com `mscratch = 0x11`, `x2 = 0x22`) | `x1 = 0x00000011`, `mscratch = 0x00000022` |
| `CSRRS x3, mhartid, x0` | `x3 = 0x00000000`, sem trap (escrita omitida) |
| `CSRRWI x0, mhartid, 1` | trap com `mcause = 2` (escrita em CSR RO) |
| `ECALL` em `pc = 0x00000020` com `mtvec = 0x00000100` | `mepc = 0x00000020`, `mcause = 11`, próximo `pc = 0x00000100` |
| `MRET` após somar `4` em `mepc` (`mepc = 0x00000024`) | próximo `pc = 0x00000024`, `MIE` restaurado |

## Notas para VHDL (`numeric_std`)

- Mantenha a unidade de CSR em um bloco próprio (`csr_unit`) com leitura
  combinacional para o `rd` e atualização síncrona na borda de subida de `clk`
  (com reset assíncrono em `rst = '1'`).
- Prioridade na escrita do `pc`: **trap síncrono > `MRET` > `JAL`/`JALR` > branch tomada > `pc + 4`**.
- Quando um trap é detectado (inclusive desalinhamento de store), garanta
  combinacionalmente que `data_write <= '0'` e `reg_write <= '0'` para impedir
  efeitos colaterais parciais na RAM ou no banco de registradores.
- Em `mcycle`/`minstret` de 64 bits, use `unsigned(63 downto 0)` internamente e
  exponha `bits(31 downto 0)` e `bits(63 downto 32)` nos endereços baixo e alto.
