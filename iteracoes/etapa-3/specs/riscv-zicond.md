# Zicond — referência de implementação

Fonte: RISC-V Unprivileged ISA, extensão `Zicond` (Integer Conditional
Operations), versão 1.0.0 (RISC-V International, CC-BY-4.0).

Este arquivo complementa `riscv-rv32i.md` (ou `riscv-rv32e.md`). Adiciona
operações condicionais de zeragem sem desvio (*branchless*), sem criar estado
arquitetural nem alterar a interface externa de `entity cpu` em `specs/cpu.md`.

> Status no repositório: especificação de referência pronta para novas iterações;
> para gerar e julgar automaticamente no `rvgen`, ainda é necessário cadastrar o
> perfil em `rvgen/contrato.py`, `rvgen/riscv_asm.py` e no juiz (`spec-riscv-test`
> / `riscv-arch-test` ACT4).

## Codificação

Ambas as instruções são R-type, com `opcode = 0110011` (`0x33`, o mesmo do OP
do RV32I) e `funct7 = 0000111` (`0x07`).

| Instrução | `funct3` | `funct7` | Regra para `rd` |
|---|---:|---:|---|
| `CZERO.EQZ` | `0x5` | `0x07` | `0x00000000` se `rs2 = 0`; senão `rs1` |
| `CZERO.NEZ` | `0x7` | `0x07` | `0x00000000` se `rs2 ≠ 0`; senão `rs1` |

## Regras gerais

- A condição testa **todos os 32 bits** de `rs2` contra `0x00000000`, sem
  interpretação de sinal.
- Quando a condição é falsa, `rs1` é copiado integralmente para `rd`.
- Nenhuma instrução `Zicond` altera o `pc` (próximo `pc = pc + 4`), gera
  exceção ou cria estado extra.
- `rd = x0` continua sendo ignorado.
- No contrato monociclo, ambas completam em um ciclo.

## Casos especiais obrigatórios

- `rs2 = 0x00000000`: `CZERO.EQZ` produz `0`, `CZERO.NEZ` produz `rs1`.
- `rs2 = 0x80000000` (apenas o bit de sinal é 1): é **diferente de zero**;
  `CZERO.EQZ` devolve `rs1` e `CZERO.NEZ` devolve `0`.
- `rs1 = 0x00000000`: ambas devolvem `0` independentemente de `rs2`.
- `rd = rs1` ou `rd = rs2`: a leitura dos operandos ocorre antes da escrita na
  borda de subida do clock.
- `rd = x0`: escrita ignorada, `x0` permanece zero.

## Exemplos para conferir

| Instrução | `rs1` | `rs2` | `rd` |
|---|---|---|---|
| `CZERO.EQZ` | `0x12345678` | `0x00000000` | `0x00000000` |
| `CZERO.EQZ` | `0x12345678` | `0x00000001` | `0x12345678` |
| `CZERO.EQZ` | `0xDEADBEEF` | `0x80000000` | `0xDEADBEEF` |
| `CZERO.NEZ` | `0x12345678` | `0x00000000` | `0x12345678` |
| `CZERO.NEZ` | `0x12345678` | `0x00000001` | `0x00000000` |
| `CZERO.NEZ` | `0xDEADBEEF` | `0x80000000` | `0x00000000` |

## Notas para VHDL (`numeric_std`)

- O decodificador deve distinguir `funct7 = "0000111"` (`0x07`) de `0x00`, `0x01`
  e `0x20` antes de inspecionar `funct3 = "101"` (`0x5`, que no RV32I é `SRL`/`SRA`)
  e `funct3 = "111"` (`0x7`, que no RV32I é `AND`).
- Na ALU, a comparação direta `if rs2 = x"00000000" then ...` é combinacional,
  simples e não depende de conversão para `signed`/`unsigned`.
