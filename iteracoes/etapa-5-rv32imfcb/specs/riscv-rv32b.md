# RV32B (`Zba`, `Zbb`, `Zbs`) — referência de implementação

Fonte: RISC-V Unprivileged ISA, extensões de manipulação de bits `Zba`, `Zbb` e
`Zbs`, versão 1.0.0 (RISC-V International, CC-BY-4.0).

Este arquivo define o perfil RV32 das três extensões básicas de manipulação de
bits e complementa `riscv-rv32i.md` (e `riscv-rv32m.md`, quando presente).
Instruções exclusivas de RV64 (`add.uw`, `sh*add.uw`, `slli.uw`, `clzw`, `ctzw`,
`cpopw`, `rolw`, `rorw`, `roriw`) estão fora de escopo.

> Status no repositório: especificação de referência pronta para novas iterações;
> para gerar e julgar automaticamente no `rvgen`, ainda é necessário cadastrar o
> perfil em `rvgen/contrato.py`, `rvgen/riscv_asm.py` e no juiz (`spec-riscv-test`
> / `riscv-arch-test` ACT4).

## Codificação

Todas as instruções usam os opcodes já existentes no RV32I: `OP` (`0x33`,
`0110011`) ou `OP-IMM` (`0x13`, `0010011`).

### `Zba` — geração de endereços (3 instruções, R-type, `opcode = 0x33`)

| Instrução | `funct3` | `funct7` | Resultado em `rd` |
|---|---:|---:|---|
| `SH1ADD` | `0x2` | `0x10` | `(rs1 << 1) + rs2` |
| `SH2ADD` | `0x4` | `0x10` | `(rs1 << 2) + rs2` |
| `SH3ADD` | `0x6` | `0x10` | `(rs1 << 3) + rs2` |

### `Zbb` — manipulação básica de bits (18 instruções em RV32)

#### Operações R-type (`opcode = 0x33`)

| Instrução | `funct3` | `funct7` | `rs2` | Resultado em `rd` |
|---|---:|---:|---:|---|
| `ANDN` | `0x7` | `0x20` | `rs2` | `rs1 AND (NOT rs2)` |
| `ORN` | `0x6` | `0x20` | `rs2` | `rs1 OR (NOT rs2)` |
| `XNOR` | `0x4` | `0x20` | `rs2` | `NOT (rs1 XOR rs2)` |
| `MIN` | `0x4` | `0x05` | `rs2` | mínimo com sinal entre `rs1` e `rs2` |
| `MINU` | `0x5` | `0x05` | `rs2` | mínimo sem sinal entre `rs1` e `rs2` |
| `MAX` | `0x6` | `0x05` | `rs2` | máximo com sinal entre `rs1` e `rs2` |
| `MAXU` | `0x7` | `0x05` | `rs2` | máximo sem sinal entre `rs1` e `rs2` |
| `ZEXT.H` | `0x4` | `0x04` | `0x00` | zero-extend de `rs1[15:0]` para 32 bits |
| `ROL` | `0x1` | `0x30` | `rs2` | rotação à esquerda de `rs1` por `rs2[4:0]` |
| `ROR` | `0x5` | `0x30` | `rs2` | rotação à direita de `rs1` por `rs2[4:0]` |

#### Operações OP-IMM (`opcode = 0x13`)

| Instrução | `funct3` | `instr[31:25]` | `instr[24:20]` | Resultado em `rd` |
|---|---:|---:|---:|---|
| `CLZ` | `0x1` | `0x30` | `0x00` | quantidade de zeros à esquerda de `rs1` (`0..32`) |
| `CTZ` | `0x1` | `0x30` | `0x01` | quantidade de zeros à direita de `rs1` (`0..32`) |
| `CPOP` | `0x1` | `0x30` | `0x02` | quantidade de bits `1` em `rs1` (`0..32`) |
| `SEXT.B` | `0x1` | `0x30` | `0x04` | sign-extend de `rs1[7:0]` para 32 bits |
| `SEXT.H` | `0x1` | `0x30` | `0x05` | sign-extend de `rs1[15:0]` para 32 bits |
| `RORI` | `0x5` | `0x30` | `shamt` | rotação à direita de `rs1` por `shamt` (`0..31`) |
| `ORC.B` | `0x5` | `0x14` | `0x07` | para cada byte de `rs1`, `0xFF` se byte ≠ 0, senão `0x00` |
| `REV8` | `0x5` | `0x34` | `0x18` | inverte a ordem dos 4 bytes de `rs1` |

Atenção às codificações específicas de **RV32** (diferentes de RV64):
- `ZEXT.H` em RV32 usa `opcode = 0x33`, `funct7 = 0x04`, `rs2 = 0x00`, `funct3 = 0x4`.
- `REV8` em RV32 usa `imm[11:0] = 0x698` (`instr[31:25] = 0x34`, `instr[24:20] = 0x18`), não `0x6B8`.

### `Zbs` — operações de bit único (8 instruções em RV32)

Índice do bit: `idx = rs2[4:0]` nas formas R-type (`opcode = 0x33`) e
`idx = instr[24:20]` nas formas imediatas (`opcode = 0x13`).

| Instrução | `opcode` | `funct3` | `instr[31:25]` | Resultado em `rd` |
|---|---:|---:|---:|---|
| `BCLR` / `BCLRI` | `0x33` / `0x13` | `0x1` | `0x24` | `rs1 AND NOT (1 << idx)` |
| `BEXT` / `BEXTI` | `0x33` / `0x13` | `0x5` | `0x24` | `(rs1 >> idx) AND 1` (`0` ou `1`) |
| `BINV` / `BINVI` | `0x33` / `0x13` | `0x1` | `0x34` | `rs1 XOR (1 << idx)` |
| `BSET` / `BSETI` | `0x33` / `0x13` | `0x1` | `0x14` | `rs1 OR (1 << idx)` |

## Regras gerais

- `XLEN = 32`; todos os resultados são reduzidos a 32 bits, sem exceções nem
  estado arquitetural adicional. `rd = x0` continua sendo ignorado.
- Nenhuma porta externa de `entity cpu` em `specs/cpu.md` muda.
- Em `SH1ADD`/`SH2ADD`/`SH3ADD`, o deslocamento de `rs1` descarta os bits altos
  além de 32 bits antes da soma modular com `rs2`.
- Em `ROL`, `ROR` e `RORI`, somente os 5 bits baixos da quantidade de rotação
  são usados (`shamt = 0..31`).
- Em `BEXT` e `BEXTI`, os bits `[31:1]` do resultado são sempre zero.
- No contrato monociclo, toda instrução completa em um ciclo.

## Casos especiais obrigatórios

- `CLZ(0x00000000) = 32` e `CLZ(0x80000000) = 0`.
- `CTZ(0x00000000) = 32` e `CTZ(0x00000001) = 0`.
- `CPOP(0x00000000) = 0` e `CPOP(0xFFFFFFFF) = 32`.
- `ROL`/`ROR`/`RORI` com deslocamento `0` devolvem exatamente `rs1` (cuidado com
  `32 - 0 = 32` em shifts).
- `MIN`/`MAX` com `0x80000000` (`-2^31`) e `0x7FFFFFFF` (`+2^31-1`) vs. `MINU`/`MAXU`.
- `SEXT.B`/`SEXT.H` ignoram os bits altos de `rs1` e estendem `rs1[7]` / `rs1[15]`.
- `ORC.B` opera de forma independente em cada um dos 4 bytes (`[7:0]`, `[15:8]`,
  `[23:16]`, `[31:24]`).

## Exemplos para conferir

| Instrução | `rs1` | `rs2` / `shamt` | `rd` |
|---|---|---|---|
| `SH2ADD` | `0x00000003` | `0x00000010` | `0x0000001C` |
| `ANDN` | `0xF0F000FF` | `0x00FF000F` | `0xF00000F0` |
| `XNOR` | `0xF0F0F0F0` | `0x0F0F0F0F` | `0x00000000` |
| `CLZ` | `0x00100000` | — | `0x0000000B` (11) |
| `CTZ` | `0x00100000` | — | `0x00000014` (20) |
| `CPOP` | `0xA5A5000F` | — | `0x0000000C` (12) |
| `MIN` | `0xFFFFFFFF` (-1) | `0x00000001` | `0xFFFFFFFF` (-1) |
| `MINU` | `0xFFFFFFFF` | `0x00000001` | `0x00000001` |
| `SEXT.B` | `0x12345680` | — | `0xFFFFFF80` |
| `ZEXT.H` | `0xFFFF8001` | — | `0x00008001` |
| `ROL` | `0x80000001` | `0x00000001` | `0x00000003` |
| `RORI` | `0x80000001` | `4` | `0x18000000` |
| `ORC.B` | `0x00010080` | — | `0x00FF00FF` |
| `REV8` | `0x12345678` | — | `0x78563412` |
| `BSET` | `0x00000000` | `0x0000001F` | `0x80000000` |
| `BCLR` | `0xFFFFFFFF` | `0x00000000` | `0xFFFFFFFE` |
| `BINV` | `0x00000005` | `0x00000002` | `0x00000001` |
| `BEXT` | `0x80000000` | `0x0000001F` | `0x00000001` |

## Notas para VHDL (`numeric_std`)

- Para `ROL` e `ROR`, use `rotate_left(unsigned(rs1), shamt)` e
  `rotate_right(unsigned(rs1), shamt)` de `ieee.numeric_std` — eles já tratam
  `shamt = 0` corretamente sem risco de deslocamento por 32 bits.
- Para `SEXT.B` e `SEXT.H`, use `std_logic_vector(resize(signed(rs1(7 downto 0)), 32))`
  e `resize(signed(rs1(15 downto 0)), 32)` (regra 2 de `specs/vhdl.md`).
- Para `CLZ`, `CTZ` e `CPOP`, um `for` combinacional com valor padrão inicial
  (`32` para `CLZ`/`CTZ`, `0` para `CPOP`) evita latches e sintetiza de forma
  limpa em VHDL-2008.
- Não confunda `OP-IMM` de `Zbb`/`Zbs` com `SLLI`/`SRLI`/`SRAI`: verifique
  `instr[31:25]` **e** `instr[24:20]` nas instruções unárias (`CLZ`, `CTZ`,
  `CPOP`, `SEXT.B`, `SEXT.H`, `ORC.B`, `REV8`).
