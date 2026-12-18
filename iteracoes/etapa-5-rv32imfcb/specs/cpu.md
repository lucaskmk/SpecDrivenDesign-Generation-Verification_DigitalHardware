# Especificação da CPU RISC-V

- RV32IMFCB_Zicond_Zicsr pipeline

Nota: A ISA obrigatória evolui a CPU da Etapa 4 (76 instruções inteiras + M/B/Zicond)
adicionando:
- **Extensão `F` (`RV32F` IEEE 754-2008 binary32)** conforme `riscv-rv32f.md`
  (26 instruções, banco `f0..f31` de 32 bits onde `f0` é gravável, CSRs `fflags`,
  `frm`, `fcsr` e arredondamento exato `RNE`/`RTZ`/`RDN`/`RUP`/`RMM` com bits G/R/S
  e suporte completo a subnormais e qNaN canônico `0x7FC00000`);
- **Extensão `C` (`Zca` + `Zcf`, 16 bits, `IALIGN = 16`)** conforme `riscv-rv32c.md`
  (27 instruções inteiras `Zca` + 4 instruções comprimidas de ponto flutuante `Zcf`:
  `C.FLW`, `C.FSW`, `C.FLWSP`, `C.FSWSP`);
- **Extensão `Zicsr` + M-mode mínimo** conforme `riscv-zicsr.md` (6 instruções `CSRR*`
  + `ECALL`, `EBREAK`, `MRET`, CSRs de modo M, `mstatus.FS`, `fcsr`/`frm`/`fflags` e
  exceções síncronas precisas).

Total: **142 instruções** (`I` + `M` + `F` + `C/Zca+Zcf` + `Zba` + `Zbb` + `Zbs` + `Zicond` + `Zicsr` + M-mode)
em **pipeline de 5 estágios (`IF / ID / EX / MEM / WB`) com unidades iterativas multiciclo**.

**Atenção a NOPs/HINTs arquiteturais (NÃO geram trap de instrução ilegal):**
- `FENCE` (`opcode = 0001111`, `funct3 = 000`, incluindo `FENCE.TSO` e HINTs com
  `fm`/`rs1`/`rd` não nulos) deve executar como **NOP** (`pc <- pc + 4`, sem trap);
- Codificações HINT de `RV32I` e `RV32C` (ex.: `C.NOP` com `imm /= 0`,
  `C.ADDI`/`C.LI`/`C.LUI`/`C.SLLI`/`C.MV`/`C.ADD` com `rd = x0`, `C.SRLI`/`C.SRAI`/`C.SLLI`
  com `shamt = 0` e `ci(12) = '0'`, `C.ADDI` com `imm = 0`) devem executar como **NOP**.
Não são exigidos: interrupções assíncronas externas/temporizador, modos S/U, PMP ou
ponto flutuante de precisão dupla (`D`).

O arquivo obrigatório é `src/cpu.vhd`, com esta entidade exata:

```vhdl
entity cpu is
    port(
        clk : in std_logic;
        rst : in std_logic;
        instr_addr : out std_logic_vector(31 downto 0);
        instr_data : in std_logic_vector(31 downto 0);
        data_addr : out std_logic_vector(31 downto 0);
        data_write : out std_logic;
        data_width : out std_logic_vector(1 downto 0);
        data_write_data : out std_logic_vector(31 downto 0);
        data_read_data : in std_logic_vector(31 downto 0)
    );
end cpu;
```

## Contrato do top-level

Esta é a única interface externa da CPU. Não crie `cpu_top`, generics de ROM,
nem instancie ROM ou RAM dentro da CPU. Blocos internos, seus nomes e suas
portas são livres (incluindo hierarquia multinível até o limite configurado de
blocos), desde que `src/cpu.vhd` implemente exatamente esta entidade.

O validador (`spec-riscv-test` + `spec-riscv-act` 194 ELFs + CoreMark + Quartus 25.1)
fornece ROM e RAM virtuais assíncronas pelas portas acima.

## Microarquitetura: Pipeline de 5 estágios (`IF / ID / EX / MEM / WB`)

Mantenha a arquitetura de **pipeline de 5 estágios** (`IF/ID`, `ID/EX`, `EX/MEM`, `MEM/WB`)
com forwarding, hazards, divisor inteiro iterativo e agora descompressão `RV32C`,
`Zicsr` e unidade de ponto flutuante `RV32F`:

### 1. Busca (`IF`) e Extensão `C` (`Zca` + `Zcf`, `IALIGN = 16`)
- `instr_addr` pode ser múltiplo de **2 bytes** (`instr_addr(0) = '0'`; `instr_addr(1)`
  pode ser `'0'` ou `'1'`).
- `instr_data(31 downto 0)` entrega assincronamente os 4 bytes consecutivos a partir de
  `instr_addr`: `ROM[pc+3] || ROM[pc+2] || ROM[pc+1] || ROM[pc]`.
- Se `instr_data(1 downto 0) /= "11"`, a instrução é comprimida de **16 bits**
  (`instr_data(15 downto 0)`), é expandida por um **descompressor combinacional**
  (cobrindo `Zca` e `Zcf`) para a instrução canônica de 32 bits, e o avanço sequencial /
  endereço de link (`C.JAL`, `C.JALR`) é **`pc + 2`**.
- Se `instr_data(1 downto 0) = "11"`, a instrução é de **32 bits** e o avanço sequencial /
  link (`JAL`, `JALR`) é **`pc + 4`**.
- `mepc(0) = '0'`, com `mepc(1)` preservado (WARL para `IALIGN = 16`).

### 2. Banco de Registradores FP (`f0..f31`) e Hazards de Ponto Flutuante
- Além do banco inteiro (`x0..x31`, com `x0 = 0`), implemente um **banco de ponto
  flutuante** `f0..f31` (32 × 32 bits, com **3 portas de leitura** `fs1`, `fs2`, `fs3`
  para `FMADD.S`/`FMSUB.S`/`FNMSUB.S`/`FNMADD.S` e 1 porta de escrita `fd`, com
  **bypass WB→ID**). **Atenção:** `f0` é um registrador gravável comum (NÃO é fixo em zero!).
- **Forwarding e Load-Use para `f0..f31`:** trate dependências RAW em `fs1`, `fs2` e `fs3`
  (inclusive dado de `FSW`/`C.FSW`/`C.FSWSP`) com forwarding `EX/MEM → EX` e `MEM/WB → EX`
  (ou stall equivalente), e stall de 1 ciclo em *load-use* após `FLW`/`C.FLW`/`C.FLWSP`.
  **Nunca** suprima forwarding ou escrita quando `fd = f0`!

### 3. Unidade de Ponto Flutuante (`RV32F`, IEEE 754 binary32)
- Implemente **exclusivamente em `ieee.std_logic_1164` e `ieee.numeric_std`** (sem
  `ieee.float_pkg` e sem tipo `real`).
- **Operações iterativas multiciclo (OBRIGATÓRIO para síntese FPGA):**
  - `DIV`/`DIVU`/`REM`/`REMU` (inteiros) **e** `FDIV.S`/`FSQRT.S` (ponto flutuante)
    **NÃO** devem usar `/` ou `rem` combinacionais de largura total no estágio `EX`;
    implemente-os em unidades sequenciais iterativas com sinal `busy`/`done` que aplicam
    **stall** em `PC`, `IF/ID` e `ID/EX` (inserindo bolha em `EX/MEM`) até a conclusão.
  - `FADD.S`, `FSUB.S`, `FMUL.S`, `FMADD.S`, `FMSUB.S`, `FNMSUB.S`, `FNMADD.S` podem
    executar em 1 ciclo no estágio `EX` ou em unidade sequencial/multiciclo com stall,
    desde que **um único arredondamento exato** ocorra em `FMADD*`/`FMSUB*`/`FNMSUB*`/`FNMADD*`
    com bits G/R/S completos e suporte a subnormais.
- **`fcsr` / `frm` / `fflags`:**
  - Cada instrução FP aritmética/conversão/comparação que altera flags faz `OR` das 5 flags
    (`NV`, `DZ`, `OF`, `UF`, `NX`) em `fflags` **somente quando a instrução é válida** (não
    descartada por flush/trap).
  - Modo de arredondamento: se `instr[14:12] = "111"` (`DYN`), use `frm`; se o modo efetivo
    for inválido (`"101"`, `"110"`, ou `"111"` em `frm`), gere trap de instrução ilegal
    (`mcause = 2`).
  - `FSGNJ*`, `FMV.X.W`, `FMV.W.X`, `FCLASS.S`, `FLW`, `FSW`, `C.FLW*`, `C.FSW*` nunca
    alteram `fflags` e nunca canonicalizam NaNs.

### 4. CSRs, `mstatus.FS` e Exceções Precisas em Pipeline
- **Serialização de hazards CSR / FP:** garanta consistência estrita entre instruções CSR
  (`fsflagsi`/`frflags`/`fsrmi`/`fscsr`/`csrrw`/`csrrs`/`csrrc`/`csrrwi`/`csrrsi`/`csrrci`)
  e instruções FP/M-mode adjacentes no pipeline (por exemplo, fazer stall em `ID` quando uma
  instrução CSR entra enquanto há instruções válidas em `ID/EX` ou `EX/MEM`, drenando o
  pipeline antes de ler/escrever CSRs). Isso garante que `fsflagsi zero, 0` antes de `fadd.s`
  e `frflags t0` logo após `fadd.s` observem sempre os valores arquiteturais exatos!
- **`mstatus.FS` (`bits[14:13]`):** `mstatus` deve manter `FS` gravável (`"00"`, `"01"`,
  `"10"`, `"11"`). No reset assíncrono, `mstatus.FS = "01"` (Initial) ou `"00"` (Off); os
  testes ACT4 habilitam `mstatus.FS` no boot via `csrs mstatus, 0x6000`. Quando `mstatus.FS /= "00"`
  e uma instrução modifica `f0..f31` ou `fcsr`/`frm`/`fflags`, atualize `mstatus.FS <= "11"` (Dirty).
  Se `mstatus.FS = "00"` (Off), instruções FP e acessos a `fcsr`/`frm`/`fflags` disparam
  trap de instrução ilegal (`mcause = 2`).
- **Exceções síncronas precisas e `MRET`:**
  - `ECALL` (`mcause = 11`), `EBREAK`/`C.EBREAK` (`mcause = 3`), instrução ilegal (`mcause = 2`)
    e desalinhamento de load/store (`mcause = 4`/`6`) devem gravar `mepc`, `mcause`, `mtval`,
    atualizar `mstatus.MPIE`/`MIE`, redirecionar `PC` para `mtvec[31:2] || "00"` e **descartar
    (flush) todas as instruções mais jovens**, garantindo que `data_write = '0'` e `reg_write = '0'`
    para a instrução faltosa e todas as instruções descartadas.
  - `minstret` só incrementa para instruções válidas concluídas (não conta bolhas nem traps).

### 5. Dados (`MEM`)
- `data_width` é `"00"` (byte), `"01"` (halfword) e `"10"` (word). `FLW`/`FSW`/`C.FLW*`/`C.FSW*`
  usam `data_width = "10"` (word de 32 bits).
- `data_addr` é o endereço efetivo em bytes sem mascaramento. Leituras são assíncronas em
  `data_addr & 0xFFFFFFFC` (little-endian).
- Para qualquer instrução que não seja store (`SB`/`SH`/`SW`/`C.SW`/`C.SWSP`/`FSW`/`C.FSW`/`C.FSWSP`)
  — e para qualquer bolha/NOP ou instrução que sofre trap — `data_write` deve ser `'0'`.

## Reset e execução

`rst` é assíncrono e ativo em nível alto. Enquanto `rst = '1'`:
- `PC = 0x00000000`;
- todos os registradores `x0..x31` e `f0..f31` leem como `0x00000000`;
- todos os registradores de pipeline (`IF/ID`, `ID/EX`, `EX/MEM`, `MEM/WB`) são limpos para bolha NOP;
- unidades iterativas (`div` inteiro, `fdiv`/`fsqrt`) ficam ociosas (`busy = '0'`);
- CSRs zerados (`mstatus.MIE = 0`, `mstatus.MPP = "11"`, `mstatus.FS = "01"`, `fcsr = 0`,
  `mtvec = 0`, `mepc = 0`, `mcause = 0`, `mtval = 0`, `mscratch = 0`, `mcycle = 0`, `minstret = 0`);
- `data_write = '0'`, sem esperar borda de clock.

Programas terminam escrevendo em `tohost` (`SW` em `MEM`) e/ou em `halt: j halt` (`JAL x0, 0` ou `C.J 0`).
