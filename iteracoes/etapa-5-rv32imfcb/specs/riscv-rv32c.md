# RV32C — referência de implementação

Fonte: RISC-V Unprivileged ISA, extensão "C" para instruções comprimidas de
16 bits, versão 2.0 (RISC-V International, CC-BY-4.0).

Este arquivo define o perfil RV32 da extensão `C` (`RV32IC` / `RV32IMC` /
`RV32EC`) e complementa `riscv-rv32i.md` (ou `riscv-rv32e.md`). Instruções de
ponto flutuante comprimidas (`C.FLW`, `C.FSW`, `C.FLWSP`, `C.FSWSP`, `C.FLD`,
`C.FSD`, `C.FLDSP`, `C.FSDSP`) só valem se `F`/`D` também estiverem ativas;
instruções exclusivas de RV64/RV128 (`C.LD`, `C.SD`, `C.ADDIW`, `C.SUBW`,
`C.ADDW`) estão fora de escopo.

> Status no repositório: especificação de referência pronta para novas iterações;
> o `riscv-tests` oficial já inclui `rv32uc-p-rvc`, mas a habilitação no `rvgen`
> exige estender `rvgen/contrato.py`, `rvgen/riscv_asm.py` e o modelo de ROM do
> `spec-riscv-test` para suportar `instr_addr` alinhado a 2 bytes.

## Impacto no contrato de busca e PC (`specs/cpu.md`)

As portas de `entity cpu` permanecem **exatamente iguais**, mas duas regras de
busca mudam com `C` ativo (`IALIGN = 16`):

- `instr_addr` pode ser múltiplo de **2 bytes** (`instr_addr[0] = '0'`; o bit
  `instr_addr[1]` pode ser `'0'` ou `'1'`).
- A ROM virtual externa entrega em `instr_data[31:0]` os 4 bytes consecutivos
  em little-endian a partir do endereço em bytes `instr_addr`
  (`ROM[pc+3] || ROM[pc+2] || ROM[pc+1] || ROM[pc]`). Assim, uma instrução de
  32 bits iniciada em endereço `4k + 2` chega completa em `instr_data[31:0]`,
  e uma instrução comprimida de 16 bits chega em `instr_data[15:0]`.
- **Detecção de comprimento:**
  - Se `instr_data[1:0] /= "11"`: instrução comprimida de **16 bits**
    (`ci = instr_data[15:0]`). O próximo PC sequencial é **`pc + 2`**.
  - Se `instr_data[1:0] = "11"`: instrução padrão de **32 bits**
    (`instr_data[31:0]`). O próximo PC sequencial é **`pc + 4`**.
- **Endereço de retorno (link):** `C.JAL` e `C.JALR` gravam **`pc + 2`** em
  `x1`; as instruções de 32 bits `JAL` e `JALR` continuam gravando **`pc + 4`**
  em `rd`.
- **Laço de parada:** o validador pode encerrar com `JAL x0, 0` (`0x0000006F`)
  ou `C.J 0` (`0xA001`).

## Registradores comprimidos

Campos de 3 bits (`rd'`, `rs1'`, `rs2'`) mapeiam para **`x8` a `x15`**:

```text
reg_5bits = "01" || reg_3bits   -- 000 -> x8, 001 -> x9, ..., 111 -> x15
```

Campos de 5 bits (`rd`, `rs1`, `rs2`) mapeiam normalmente para `x0..x31` (ou
`x0..x15` em `RV32EC`).

## Codificação e expansão para RV32I

Toda instrução `RV32C` é equivalente a uma instrução `RV32I` canônica (exceto
pelo incremento do PC ser `+2` em vez de `+4` no link e no fluxo sequencial).
Os campos de `ci[15:0]` são: `op = ci[1:0]` (quadrante) e `funct3 = ci[15:13]`.

### Quadrante 0 (`op = 00`)

| `funct3` | Instrução | Campos em `ci[15:0]` | Equivalente RV32I | Restrição |
|---:|---|---|---|---|
| `000` | `C.ADDI4SPN` | `nzuimm[5:4]=ci[12:11]`, `[9:6]=ci[10:7]`, `[2]=ci[6]`, `[3]=ci[5]`, `rd'=ci[4:2]` | `addi rd', x2, nzuimm` | `nzuimm ≠ 0` (`0x0000` ilegal) |
| `010` | `C.LW` | `uimm[5:3]=ci[12:10]`, `rs1'=ci[9:7]`, `uimm[2]=ci[6]`, `uimm[6]=ci[5]`, `rd'=ci[4:2]` | `lw rd', uimm(rs1')` | `uimm[1:0] = 00` |
| `011` | `C.FLW` *(Zcf)* | `uimm[5:3]=ci[12:10]`, `rs1'=ci[9:7]`, `uimm[2]=ci[6]`, `uimm[6]=ci[5]`, `rd'=ci[4:2]` (`f8..f15`) | `flw fd', uimm(rs1')` | `uimm[1:0] = 00` |
| `110` | `C.SW` | `uimm[5:3]=ci[12:10]`, `rs1'=ci[9:7]`, `uimm[2]=ci[6]`, `uimm[6]=ci[5]`, `rs2'=ci[4:2]` | `sw rs2', uimm(rs1')` | `uimm[1:0] = 00` |
| `111` | `C.FSW` *(Zcf)* | `uimm[5:3]=ci[12:10]`, `rs1'=ci[9:7]`, `uimm[2]=ci[6]`, `uimm[6]=ci[5]`, `rs2'=ci[4:2]` (`f8..f15`) | `fsw fs2', uimm(rs1')` | `uimm[1:0] = 00` |

### Quadrante 1 (`op = 01`)

| `funct3` | Instrução | Discriminadores / campos em `ci[15:0]` | Equivalente RV32I |
|---:|---|---|---|
| `000` | `C.NOP` / `C.ADDI` | `imm[5]=ci[12]`, `rd=ci[11:7]`, `imm[4:0]=ci[6:2]` (sign-ext) | `addi rd, rd, imm` (`rd=0` é NOP) |
| `001` | `C.JAL` *(RV32)* | `imm[11|4|9:8|10|6|7|3:1|5]=ci[12:2]`, `imm[0]=0` (sign-ext) | `jal x1, imm` *(link = `pc + 2`)* |
| `010` | `C.LI` | `imm[5]=ci[12]`, `rd=ci[11:7]`, `imm[4:0]=ci[6:2]` (sign-ext) | `addi rd, x0, imm` (`rd ≠ 0`) |
| `011` | `C.ADDI16SP` | `rd=x2`; `imm[9]=ci[12]`, `[4]=ci[6]`, `[6]=ci[5]`, `[8:7]=ci[4:3]`, `[5]=ci[2]`, `[3:0]=0` | `addi x2, x2, imm` (`imm ≠ 0`) |
| `011` | `C.LUI` | `rd ≠ x0, x2`; `imm[17]=ci[12]`, `imm[16:12]=ci[6:2]`, `[11:0]=0` (sign-ext) | `lui rd, imm` (`imm ≠ 0`) |
| `100` | `C.SRLI` | `ci[11:10]=00`, `ci[12]=0`, `rd'=ci[9:7]`, `shamt=ci[6:2]` | `srli rd', rd', shamt` |
| `100` | `C.SRAI` | `ci[11:10]=01`, `ci[12]=0`, `rd'=ci[9:7]`, `shamt=ci[6:2]` | `srai rd', rd', shamt` |
| `100` | `C.ANDI` | `ci[11:10]=10`, `imm[5]=ci[12]`, `rd'=ci[9:7]`, `imm[4:0]=ci[6:2]` (sign-ext) | `andi rd', rd', imm` |
| `100` | `C.SUB` | `ci[12:10]=011`, `rd'=ci[9:7]`, `ci[6:5]=00`, `rs2'=ci[4:2]` | `sub rd', rd', rs2'` |
| `100` | `C.XOR` | `ci[12:10]=011`, `rd'=ci[9:7]`, `ci[6:5]=01`, `rs2'=ci[4:2]` | `xor rd', rd', rs2'` |
| `100` | `C.OR` | `ci[12:10]=011`, `rd'=ci[9:7]`, `ci[6:5]=10`, `rs2'=ci[4:2]` | `or rd', rd', rs2'` |
| `100` | `C.AND` | `ci[12:10]=011`, `rd'=ci[9:7]`, `ci[6:5]=11`, `rs2'=ci[4:2]` | `and rd', rd', rs2'` |
| `101` | `C.J` | mesmo imediato de `C.JAL` | `jal x0, imm` |
| `110` | `C.BEQZ` | `imm[8|4:3]=ci[12:10]`, `rs1'=ci[9:7]`, `imm[7:6|2:1|5]=ci[6:2]`, `imm[0]=0` (sign-ext) | `beq rs1', x0, imm` |
| `111` | `C.BNEZ` | mesmo imediato de `C.BEQZ` | `bne rs1', x0, imm` |

### Quadrante 2 (`op = 10`)

| `funct3` | Instrução | Discriminadores / campos em `ci[15:0]` | Equivalente RV32I |
|---:|---|---|---|
| `000` | `C.SLLI` | `ci[12]=0`, `rd=ci[11:7]` (`rd ≠ 0`), `shamt=ci[6:2]` | `slli rd, rd, shamt` |
| `010` | `C.LWSP` | `uimm[5]=ci[12]`, `rd=ci[11:7]` (`rd ≠ 0`), `uimm[4:2]=ci[6:4]`, `uimm[7:6]=ci[3:2]`, `[1:0]=0` | `lw rd, uimm(x2)` |
| `011` | `C.FLWSP` *(Zcf)* | `uimm[5]=ci[12]`, `rd=ci[11:7]` (`f0..f31`, `f0` permitido), `uimm[4:2]=ci[6:4]`, `uimm[7:6]=ci[3:2]`, `[1:0]=0` | `flw fd, uimm(x2)` |
| `100` | `C.JR` | `ci[12]=0`, `rs1=ci[11:7]` (`rs1 ≠ 0`), `rs2=00000` | `jalr x0, 0(rs1)` |
| `100` | `C.MV` | `ci[12]=0`, `rd=ci[11:7]` (`rd ≠ 0`), `rs2=ci[6:2]` (`rs2 ≠ 0`) | `add rd, x0, rs2` |
| `100` | `C.EBREAK` | `ci[12]=1`, `ci[11:7]=00000`, `ci[6:2]=00000` (`0x9002`) | `ebreak` *(só com M-mode/traps)* |
| `100` | `C.JALR` | `ci[12]=1`, `rs1=ci[11:7]` (`rs1 ≠ 0`), `rs2=00000` | `jalr x1, 0(rs1)` *(link = `pc + 2`)* |
| `100` | `C.ADD` | `ci[12]=1`, `rd=ci[11:7]` (`rd ≠ 0`), `rs2=ci[6:2]` (`rs2 ≠ 0`) | `add rd, rd, rs2` |
| `110` | `C.SWSP` | `uimm[5:2]=ci[12:9]`, `uimm[7:6]=ci[8:7]`, `[1:0]=0`, `rs2=ci[6:2]` | `sw rs2, uimm(x2)` |
| `111` | `C.FSWSP` *(Zcf)* | `uimm[5:2]=ci[12:9]`, `uimm[7:6]=ci[8:7]`, `[1:0]=0`, `rs2=ci[6:2]` (`f0..f31`) | `fsw fs2, uimm(x2)` |

## Casos especiais obrigatórios

- **`C.JALR` / `C.JAL` salvam `pc + 2`, não `pc + 4`!** Se o expansor apenas
  traduzir `C.JALR` para `JALR` e o datapath sempre escrever `pc + 4` no link,
  o retorno de função falhará. O datapath deve usar `pc + (2 se comprimida senão 4)`.
- **Mistura de 16 e 32 bits:** uma instrução de 32 bits em `pc = 0x00000002`
  (logo após uma comprimida em `0x00000000`) deve avançar para `0x00000006`.
- **`C.LUI` estende o sinal de `ci[12]`** para os bits `[31:18]`, diferente do
  `LUI` de 32 bits que já traz os 20 bits explícitos.
- **`C.ADDI16SP` vs. `C.LUI`:** ambos têm `op = 01`, `funct3 = 011`; o que
  os separa é `rd = x2` (`00010`).
- **Imediatos embaralhados de `C.J`/`C.JAL` e `C.BEQZ`/`C.BNEZ`:** confira cada
  bit na tabela; `imm[0]` é sempre `0`.
- **Alvo de `C.JR` / `C.JALR`:** zera o bit 0 (`rs1 & 0xFFFFFFFE`), mas **não**
  zera o bit 1 (alvos múltiplos de 2 são válidos).
- **HINTs:** codificações com `rd = x0` (ex.: `C.ADDI x0, nzimm`, `C.LI x0, imm`,
  `C.SLLI x0, shamt`, `C.MV x0, rs2`, `C.ADD x0, rs2`) executam como NOP (pois
  escrita em `x0` já é ignorada).

## Exemplos para conferir

| Codificação `ci` | Instrução | Expansão / efeito |
|---|---|---|
| `0x0001` | `C.NOP` | `addi x0, x0, 0`; `pc <- pc + 2` |
| `0x0505` | `C.ADDI x10, 1` | `addi x10, x10, 1`; `pc <- pc + 2` |
| `0x157D` | `C.ADDI x10, -1` | `addi x10, x10, -1` (`ci[12]=1`, `ci[6:2]=11111`) |
| `0x6105` | `C.ADDI16SP +32` | `addi x2, x2, 32` (`ci[2]=1 -> imm[5]=1`) |
| `0x717D` | `C.ADDI16SP -16` | `addi x2, x2, -16` (`ci[12]=1`, `ci[6:2]=11111`) |
| `0x6505` | `C.LUI x10, 1` | `lui x10, 0x00001` (`x10 = 0x00001000`) |
| `0x757D` | `C.LUI x10, 0xFFFFF` | `lui x10, 0xFFFFF` (`x10 = 0xFFFFF000`) |
| `0xA001` | `C.J 0` | `jal x0, 0` (laço de parada de 16 bits) |
| `0x8082` | `C.JR x1` | `jalr x0, 0(x1)` (retorno `ret`) |
| `0x9502` | `C.JALR x10` | `x1 <- pc + 2`; `pc <- x10 & 0xFFFFFFFE` |

## Notas para VHDL (`numeric_std`)

- A forma mais limpa e modular é criar um **descompressor puramente combinacional**
  (`instr_data(15 downto 0) -> instr_32, is_compressed`) na entrada da busca:
  o resto do decodificador e da ALU continua operando sobre instruções de 32 bits,
  recebendo apenas o sinal `is_compressed` para selecionar `pc + 2` vs `pc + 4`
  no próximo PC e no valor de link de `JAL`/`JALR`.
- Use `resize(signed(...), 32)` para todos os imediatos com sinal (`C.ADDI`,
  `C.LI`, `C.LUI`, `C.ADDI16SP`, `C.ANDI`, `C.J`, `C.JAL`, `C.BEQZ`, `C.BNEZ`).
- Nunca confunda os 3 bits `rd'`/`rs1'`/`rs2'` com `x0..x7`: prefixe sempre
  `"01" & campo` para obter `x8..x15`.
