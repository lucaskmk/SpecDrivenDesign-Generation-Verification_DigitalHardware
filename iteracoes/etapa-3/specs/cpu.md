# Especificação da CPU RISC-V

- RV32IMCB_Zicond_Zicsr single cycle

Nota: A ISA obrigatória evolui `RV32IMB_Zicond` (76 instruções) adicionando:
- **Extensão `C` (`Zca`, 16 bits)** conforme `riscv-rv32c.md` (27 instruções comprimidas);
- **Extensão `Zicsr` + M-mode mínimo** conforme `riscv-zicsr.md` (6 instruções `CSRR*` + `ECALL`, `EBREAK`, `MRET`, CSRs de modo M e tratamento síncrono de exceções).

Total: **112 instruções** (`I` + `M` + `C/Zca` + `Zba` + `Zbb` + `Zbs` + `Zicond` + `Zicsr` + M-mode).
Não são exigidos: interrupções assíncronas externas/temporizador, modos S/U, PMP ou ponto flutuante (`F`/`D`).
**Atenção a NOPs/HINTs arquiteturais (não geram trap de instrução ilegal):**
- `FENCE` (`opcode = 0001111`, `funct3 = 000`, incluindo variantes `FENCE.TSO` e HINTs com `fm`/`rs1`/`rd` não nulos) deve executar como **NOP** (`pc <- pc + 4`, sem trap);
- Codificações HINT de `RV32I` e `RV32C` (ex.: `C.NOP` com `imm /= 0`, `C.ADDI`/`C.LI`/`C.LUI`/`C.SLLI`/`C.MV`/`C.ADD` com `rd = x0`, `C.SRLI`/`C.SRAI`/`C.SLLI` com `shamt = 0` e `ci(12) = '0'`, `C.ADDI` com `imm = 0`) devem executar como **NOP** (sem trap).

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
portas são livres, desde que `src/cpu.vhd` implemente exatamente esta entidade.

O validador (`spec-riscv-test` + `spec-riscv-act` no `rvgen`) fornece ROM e RAM
virtuais pelas portas acima.

### Busca e PC (`IALIGN = 16` com extensão `C`)

- `instr_addr` deve expor sempre o PC da instrução corrente e pode ser múltiplo
  de **2 bytes** (`instr_addr(0) = '0'`; `instr_addr(1)` pode ser `'0'` ou `'1'`).
- `instr_data(31 downto 0)` é uma leitura assíncrona dos **4 bytes consecutivos**
  em little-endian a partir do endereço em bytes `instr_addr`:
  `ROM[pc+3] || ROM[pc+2] || ROM[pc+1] || ROM[pc]`.
- Se `instr_data(1 downto 0) /= "11"`, a instrução é comprimida de **16 bits**
  (`instr_data(15 downto 0)`) e o incremento sequencial / endereço de link é **`pc + 2`**.
- Se `instr_data(1 downto 0) = "11"`, a instrução é padrão de **32 bits**
  (`instr_data(31 downto 0)`) e o incremento sequencial / endereço de link é **`pc + 4`**.
- Fora de reset, uma instrução completa por borda de subida.
- Prioridade do próximo PC: **trap síncrono (`mtvec[31:2] || "00"`) > `MRET` (`mepc`) > `JAL`/`JALR`/`C.JAL`/`C.J`/`C.JR`/`C.JALR` > branch tomada (`B*`/`C.BEQZ`/`C.BNEZ`) > `pc + (2 ou 4)`**.
- `JAL x0, 0` (`0x0000006F`) ou `C.J 0` (`0xA001`) mantém o mesmo PC em bordas
  sucessivas (laço de parada detectado pelo validador).

### Dados

- `data_width` é `"00"` para byte, `"01"` para meia palavra e `"10"` para palavra.
- `data_addr` é sempre o endereço efetivo em **bytes**, sem mascarar seus bits
  baixos. Para loads ele é `rs1 + I`; para stores é `rs1 + S`.
- Leituras são assíncronas. `data_read_data` contém a palavra de 32 bits cujo
  endereço-base é `data_addr & 0xFFFFFFFC`.
- A palavra é little-endian: offsets `00`, `01`, `10`, `11` selecionam,
  respectivamente, os bits `7:0`, `15:8`, `23:16`, `31:24` de `data_read_data`.
  Para meia palavra, offset `00` usa bits `15:0` e offset `10` usa bits `31:16`.
- A CPU seleciona a parte lida e faz extensão de sinal para `LB` e `LH`; `LBU`
  e `LHU` fazem extensão com zero.
- Para `SB`, `SH`, `SW`, `C.SW` e `C.SWSP` (quando sem trap), `data_write` deve
  ser `'1'` no ciclo da instrução e `data_write_data` deve conter `rs2` (o
  validador usa os 8, 16 ou 32 bits baixos conforme `data_width`).
- Para qualquer instrução que não seja store — e em qualquer ciclo que dispare
  trap síncrono — `data_write` deve ser `'0'`.

### CSRs e exceções síncronas (M-mode mínimo)

- Implemente o mapa mínimo de CSRs e regras de trap/MRET descritos em
  `riscv-zicsr.md` (`mstatus`, `misa`, `mtvec`, `mscratch`, `mepc`, `mcause`,
  `mtval`, `mcycle`/`mcycleh`, `minstret`/`minstreth`, `cycle`/`cycleh`,
  `instret`/`instreth`, `mhartid`).
- Com extensão `C` ativa, `mepc(0) = '0'` e `mepc(1)` é preservado (WARL para `IALIGN = 16`).

## Reset e execução

`rst` é assíncrono e ativo em nível alto. Enquanto `rst = '1'`, o PC deve ser
`0x00000000`, todos os registradores de propósito geral devem ler como zero,
`data_write = '0'` e os CSRs assumem seus valores de reset (`mstatus.MIE = 0`,
`mstatus.MPP = "11"`, `mtvec = 0`, `mepc = 0`, `mcause = 0`, `mtval = 0`,
`mscratch = 0`, `mcycle = 0`, `minstret = 0`), sem esperar borda de clock.

Programas terminam em `halt: j halt` (`JAL x0, 0` ou `C.J 0`).
