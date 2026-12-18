# RV32F — referência de implementação

Fonte: RISC-V Unprivileged ISA, extensão "F" para ponto flutuante de precisão
simples (IEEE 754-2008 binary32), versão 2.2 (RISC-V International, CC-BY-4.0).

Este arquivo define as 26 instruções do perfil `RV32F` e complementa
`riscv-rv32i.md` (e `riscv-zicsr.md`, necessário para acesso completo a `fcsr`,
`fflags` e `frm`). Instruções de precisão dupla (`D`) e conversões de 64 bits
(`.L`/`.LU`) estão fora de escopo.

> Status no repositório: especificação de referência pronta para novas iterações;
> o `riscv-tests` oficial já inclui `rv32uf`, mas a habilitação no `rvgen` exige
> cadastrar o perfil em `rvgen/contrato.py`, `rvgen/riscv_asm.py`, `Zicsr`
> mínimo e o `spec-riscv-test`. Por causa da complexidade aritmética de `FDIV.S`,
> `FSQRT.S` e `FMADD.S`, recomenda-se microarquitetura **multiciclo** ou
> **pipeline** para síntese FPGA.

## Estado arquitetural adicional

- **Banco de ponto flutuante:** 32 registradores `f0` a `f31`, de 32 bits cada
  (`FLEN = 32`). **Atenção:** diferente de `x0`, o registrador **`f0` é um
  registrador comum gravável** (não é fixo em zero!). No reset assíncrono
  (`rst = '1'`), todos os `f0..f31` zeram (`0x00000000`).
- **CSRs de ponto flutuante** (via `Zicsr`, zerados no reset):
  - `0x001` `fflags` (bits `[4:0]`): `NV` (bit 4, Invalid), `DZ` (bit 3, Divide
    by Zero), `OF` (bit 2, Overflow), `UF` (bit 1, Underflow), `NX` (bit 0, Inexact).
    Flags são **cumulativas** (operações fazem `OR` nas flags; só escritas em
    CSR as limpam).
  - `0x002` `frm` (bits `[2:0]`): modo de arredondamento dinâmico.
  - `0x003` `fcsr` (`bits[7:5] = frm`, `bits[4:0] = fflags`, bits `[31:8] = 0`).

### Modos de arredondamento (`rm = instr[14:12]` ou `frm`)

| Código | Mnemônico | Regra IEEE 754-2008 |
|---:|---|---|
| `000` | `RNE` | Round to Nearest, ties to Even |
| `001` | `RTZ` | Round towards Zero (truncamento) |
| `010` | `RDN` | Round Down (para `-∞`) |
| `011` | `RUP` | Round Up (para `+∞`) |
| `100` | `RMM` | Round to Nearest, ties to Max Magnitude |
| `111` | `DYN` | Usa `frm` (inválido dentro do próprio `frm`) |

## Formato IEEE 754 binary32

```text
bit 31 = sinal (s)    bits [30:23] = expoente enviesado (e, bias = 127)
bits [22:0] = fração (f)
```

- `e = 0, f = 0`: `+0.0` (`0x00000000`) ou `-0.0` (`0x80000000`).
- `e = 0, f ≠ 0`: número **subnormal** `(-1)^s × 0.f × 2^(-126)`.
- `1 ≤ e ≤ 254`: número **normal** `(-1)^s × 1.f × 2^(e - 127)`.
- `e = 255, f = 0`: `+∞` (`0x7F800000`) ou `-∞` (`0xFF800000`).
- `e = 255, f ≠ 0`: **NaN** (`f[22] = 1` → quiet NaN / `qNaN`; `f[22] = 0` → signaling NaN / `sNaN`).
- **qNaN canônico obrigatório do RISC-V:** **`0x7FC00000`** (`s = 0`, `e = 255`, `f = 0x400000`). Toda operação aritmética que gera um NaN deve produzir exatamente `0x7FC00000` (sem propagar payload).

## Codificação (26 instruções em RV32F)

### Loads e stores (`FLW`, `FSW`)

| Instrução | Formato | `opcode` | `funct3` | Efeito |
|---|---|---:|---:|---|
| `FLW` | I-type | `0x07` (`0000111`) | `0x2` | `f[rd] <- mem[x[rs1] + I]` (32 bits, sem flags) |
| `FSW` | S-type | `0x27` (`0100111`) | `0x2` | `mem[x[rs1] + S] <- f[rs2]` (32 bits, sem flags) |

### Fused Multiply-Add (formato R4-type: `rs3[31:27] | fmt[26:25]=00 | rs2 | rs1 | rm | rd | opcode`)

Executam com **um único arredondamento** ao final (produto exato antes da soma):

| Instrução | `opcode` | Operação em `f[rd]` |
|---|---:|---|
| `FMADD.S` | `0x43` (`1000011`) | `+(f[rs1] × f[rs2]) + f[rs3]` |
| `FMSUB.S` | `0x47` (`1000111`) | `+(f[rs1] × f[rs2]) - f[rs3]` |
| `FNMSUB.S` | `0x4B` (`1001011`) | `-(f[rs1] × f[rs2]) + f[rs3]` |
| `FNMADD.S` | `0x4F` (`1001111`) | `-(f[rs1] × f[rs2]) - f[rs3]` |

### Operações `OP-FP` (`opcode = 0x53`, `1010011`; `fmt = instr[26:25] = 00`)

| Instrução | `funct7` | `rs2` | `funct3` | Destino | Operação |
|---|---:|---:|---:|---|---|
| `FADD.S` | `0x00` | `rs2` | `rm` | `f[rd]` | `f[rs1] + f[rs2]` |
| `FSUB.S` | `0x04` | `rs2` | `rm` | `f[rd]` | `f[rs1] - f[rs2]` |
| `FMUL.S` | `0x08` | `rs2` | `rm` | `f[rd]` | `f[rs1] × f[rs2]` |
| `FDIV.S` | `0x0C` | `rs2` | `rm` | `f[rd]` | `f[rs1] / f[rs2]` |
| `FSQRT.S` | `0x2C` | `0x00` | `rm` | `f[rd]` | `sqrt(f[rs1])` |
| `FSGNJ.S` | `0x10` | `rs2` | `0x0` | `f[rd]` | sinal de `f[rs2]`, magnitude de `f[rs1]` |
| `FSGNJN.S` | `0x10` | `rs2` | `0x1` | `f[rd]` | sinal invertido de `f[rs2]`, magnitude de `f[rs1]` |
| `FSGNJX.S` | `0x10` | `rs2` | `0x2` | `f[rd]` | sinal `s1 XOR s2`, magnitude de `f[rs1]` |
| `FMIN.S` | `0x14` | `rs2` | `0x0` | `f[rd]` | menor entre `f[rs1]` e `f[rs2]` (IEEE 754-2008 `minNum`) |
| `FMAX.S` | `0x14` | `rs2` | `0x1` | `f[rd]` | maior entre `f[rs1]` e `f[rs2]` (IEEE 754-2008 `maxNum`) |
| `FEQ.S` | `0x50` | `rs2` | `0x2` | **`x[rd]`** | `1` se `f[rs1] == f[rs2]`, senão `0` (`-0.0 == +0.0`) |
| `FLT.S` | `0x50` | `rs2` | `0x1` | **`x[rd]`** | `1` se `f[rs1] < f[rs2]`, senão `0` |
| `FLE.S` | `0x50` | `rs2` | `0x0` | **`x[rd]`** | `1` se `f[rs1] <= f[rs2]`, senão `0` |
| `FCVT.W.S` | `0x60` | `0x00` | `rm` | **`x[rd]`** | converte float para inteiro signed de 32 bits |
| `FCVT.WU.S` | `0x60` | `0x01` | `rm` | **`x[rd]`** | converte float para inteiro unsigned de 32 bits |
| `FCVT.S.W` | `0x68` | `0x00` | `rm` | `f[rd]` | converte inteiro signed `x[rs1]` para float |
| `FCVT.S.WU` | `0x68` | `0x01` | `rm` | `f[rd]` | converte inteiro unsigned `x[rs1]` para float |
| `FMV.X.W` | `0x70` | `0x00` | `0x0` | **`x[rd]`** | cópia bruta de 32 bits `f[rs1] -> x[rd]` (sem flags) |
| `FMV.W.X` | `0x78` | `0x00` | `0x0` | `f[rd]` | cópia bruta de 32 bits `x[rs1] -> f[rd]` (sem flags) |
| `FCLASS.S` | `0x70` | `0x00` | `0x1` | **`x[rd]`** | máscara one-hot de 10 bits classificando `f[rs1]` |

### Máscara de `FCLASS.S` (exatamente 1 bit ligado em `x[rd][9:0]`)

| Bit | Classe | Bit | Classe |
|---:|---|---:|---|
| `0` | `-∞` | `5` | `+subnormal` |
| `1` | `-normal` | `6` | `+normal` |
| `2` | `-subnormal` | `7` | `+∞` |
| `3` | `-0.0` | `8` | `sNaN` |
| `4` | `+0.0` | `9` | `qNaN` |

## Casos especiais obrigatórios

- **Sinal de zero e `FMIN`/`FMAX`:** `-0.0` é considerado menor que `+0.0` em
  `FMIN.S`/`FMAX.S` (mas `FEQ.S(-0.0, +0.0) = 1` e `FLT.S(-0.0, +0.0) = 0`).
- **NaNs em `FMIN`/`FMAX`:** se apenas um operando for NaN, devolve o outro
  operando (o numérico); se ambos forem NaN, devolve `0x7FC00000`. Seta `NV`
  somente se houver `sNaN`.
- **NaNs em comparações:** se qualquer operando for NaN, `FEQ`/`FLT`/`FLE`
  retornam `0`. `FEQ.S` seta `NV` só para `sNaN`; `FLT.S` e `FLE.S` setam `NV`
  para **qualquer** NaN (`qNaN` ou `sNaN`).
- **Saturação em `FCVT.W.S` / `FCVT.WU.S` (seta `NV`, não `OF`):**
  - `NaN` ou `> máximo` → `0x7FFFFFFF` (`.W`) ou `0xFFFFFFFF` (`.WU`).
  - `< mínimo` ou `-∞` → `0x80000000` (`.W`) ou `0x00000000` (`.WU`).
- **`FSGNJ*`, `FMV.*`, `FLW`, `FSW`, `FCLASS.S`:** nunca alteram `fflags` e
  nunca canonicalizam NaNs.
- **Arredondamento com guard/round/sticky (GRS):** `FADD`, `FSUB`, `FMUL`,
  `FDIV`, `FSQRT`, `FMADD*` e `FCVT*` devem preservar bits de guarda,
  arredondamento e *sticky* para atender `RNE`/`RTZ`/`RDN`/`RUP`/`RMM` e setar
  `NX` (inexact) com exatidão.
- **Subnormais:** não devem ser truncados a zero (*flush-to-zero* viola a ISA).
- **`FMA` com `0 × ∞ + NaN`:** seta `NV` e retorna `0x7FC00000` mesmo se `rs3`
  for `qNaN`.

## Exemplos para conferir (`rm = RNE`)

| Instrução | Operandos | Resultado | `fflags` |
|---|---|---|---|
| `FADD.S` | `0x3F800000` (1.0) + `0x40000000` (2.0) | `0x40400000` (3.0) | `0x00` |
| `FDIV.S` | `0x3F800000` (1.0) / `0x00000000` (+0.0) | `0x7F800000` (+∞) | `0x08` (`DZ`) |
| `FSQRT.S` | `0xBF800000` (-1.0) | `0x7FC00000` (`qNaN`) | `0x10` (`NV`) |
| `FMIN.S` | `0x80000000` (-0.0), `0x00000000` (+0.0) | `0x80000000` (-0.0) | `0x00` |
| `FMIN.S` | `0x7FC00001` (`qNaN`), `0x3F800000` (1.0) | `0x3F800000` (1.0) | `0x00` |
| `FCVT.W.S` | `0x7FC00000` (`qNaN`) | `0x7FFFFFFF` | `0x10` (`NV`) |
| `FCVT.WU.S` | `0xBF800000` (-1.0) | `0x00000000` | `0x10` (`NV`) |
| `FCLASS.S` | `0x80000000` (-0.0) | `0x00000008` (bit 3) | `0x00` |
| `FSGNJN.S` | `0x3F800000` (+1.0), `0x3F800000` (+1.0) | `0xBF800000` (-1.0) | `0x00` |

## Notas para VHDL (`numeric_std`)

- **Não use `ieee.float_pkg` nem tipos `real`:** a regra 1 de `specs/vhdl.md`
  restringe o código a `ieee.std_logic_1164` e `ieee.numeric_std` (e `real` não
  é sintetizável). Implemente unpack → operação inteira em significandos com
  bits `G/R/S` → normalização → arredondamento → pack.
- Separe a FPU em blocos dedicados (ex.: `fp_regfile`, `fpu_add_mul`, `fpu_div_sqrt`,
  `fpu_conv_cmp`) para que os testbenches Cocotb consigam validar cada subbloco
  isoladamente contra o `struct`/`math` do Python.
- Lembre-se de distinguir `f[rd]` de `x[rd]` (e `f[rs1]` de `x[rs1]`): um erro
  frequente é escrever o resultado de `FEQ`/`FLT`/`FLE`/`FCLASS`/`FCVT.W.S`/`FMV.X.W`
  no banco `f` em vez do banco `x` (ou permitir que `f0` fique preso em zero).
