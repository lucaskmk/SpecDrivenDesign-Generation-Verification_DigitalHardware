# Especificação da CPU RISC-V

- RV32IMB_Zicond pipeline

Nota: A ISA obrigatória é a mesma da Etapa 2 — **RV32I** (`riscv-rv32i.md`),
**M** (`riscv-rv32m.md`), **B** (`Zba`, `Zbb`, `Zbs` em `riscv-rv32b.md`) e
**Zicond** (`riscv-zicond.md`) — 76 instruções no total — porém evoluída de
monociclo para **pipeline clássico de 5 estágios (`IF / ID / EX / MEM / WB`)
com divisor/resto iterativo multiciclo**, projetada para alta frequência (`Fmax`)
em FPGA sem divisão combinacional no caminho crítico.
Não são exigidos: FENCE, ECALL, EBREAK, CSRs, interrupções ou acessos
desalinhados.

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
portas são livres (incluindo hierarquia multinível até o limite de blocos
configurado), desde que `src/cpu.vhd` implemente exatamente esta entidade.

O validador (`spec-riscv-test` + `spec-riscv-act` + CoreMark) fornece ROM e RAM
virtuais assíncronas pelas portas acima.

## Microarquitetura obrigatória: Pipeline de 5 estágios

Organize o datapath em 5 estágios separados por registradores de pipeline
(`IF/ID`, `ID/EX`, `EX/MEM`, `MEM/WB`):

1. **IF (Instruction Fetch):**
   - `instr_addr` expõe o PC corrente do estágio `IF`.
   - `instr_data` entrega de forma assíncrona a instrução de 32 bits em `instr_addr`.
   - Na borda de subida de `clk` (quando sem stall), `IF/ID` registra `pc` e `instr_data`,
     e `PC` avança para `pc + 4` (salvo redirecionamento por desvio/salto).
2. **ID (Instruction Decode & Register Read):**
   - Decodifica a instrução em `IF/ID`, gera o imediato e lê `rs1`/`rs2` do banco de registradores.
   - **Bypass WB→ID obrigatório:** se `MEM/WB` escreve em `rd /= x0` no mesmo ciclo em que `ID`
     lê `rs1` ou `rs2` com o mesmo índice, `ID` deve receber o novo dado que está sendo escrito
     por `WB` (write-first / bypass interno).
   - Detecta *load-use hazard* entre `ID/EX` e `IF/ID`.
3. **EX (Execute, Branch/Jump & Iterative Div/Rem):**
   - Executa operações ALU (`RV32I`, `Zba`, `Zbb`, `Zbs`, `Zicond`), multiplicações (`MUL*`),
     cálculo de endereço efetivo (`rs1 + imm`), avaliação de branches e cálculo de alvo de
     `JAL` / `JALR` (com `JALR` zerando o bit 0 do alvo).
   - **Divisor/Resto iterativo multiciclo (OBRIGATÓRIO):** `DIV`, `DIVU`, `REM` e `REMU`
     **NÃO** devem usar operadores combinacionais `/` ou `rem` de 32 bits no estágio `EX`.
     Devem ser implementados por uma **unidade sequencial iterativa** (ex.: algoritmo
     restoring/non-restoring bit-a-bit de 32 ciclos) que opera com sinal `div_busy`/`div_done`
     e cumpre exatamente todos os casos especiais de `riscv-rv32m.md` (divisão por zero,
     overflow `0x80000000 / -1` e sinais de quociente/resto).
   - **Multiplicação (`MUL`, `MULH`, `MULHSU`, `MULHU`):** pode executar em 1 ciclo no estágio `EX`
     (ou em unidade registrada com stall de 1 ciclo), usando multiplicação padrão `numeric_std`
     para inferência eficiente de DSPs em FPGA.
4. **MEM (Memory Access):**
   - As portas `data_addr`, `data_write`, `data_width` e `data_write_data` são dirigidas pelo
     estágio `MEM` (a partir dos registradores `EX/MEM`, mantendo o caminho de memória registrado).
   - `data_width` é `"00"` (byte), `"01"` (halfword) e `"10"` (word).
   - `data_addr` é o endereço efetivo em **bytes**, sem mascarar os 2 bits baixos.
   - Leituras são assíncronas: `data_read_data` contém a palavra de 32 bits alinhada em
     `data_addr & 0xFFFFFFFC` (little-endian). O estágio `MEM` seleciona byte/halfword pelos
     bits `data_addr(1 downto 0)` e aplica extensão de sinal (`LB`/`LH`) ou zero (`LBU`/`LHU`),
     registrando o valor final em `MEM/WB`.
   - Para `SB`/`SH`/`SW` válidos em `MEM`, `data_write = '1'` e `data_write_data` contém o
     valor encaminhado de `rs2`. Para qualquer outra instrução — e para qualquer bolha/NOP —
     `data_write` deve ser `'0'`.
5. **WB (Write Back):**
   - Escreve em `rd` (ignorando `rd = x0`) na borda de subida de `clk` quando `reg_write = '1'`.

## Hazards, Forwarding, Stall e Flush (obrigatórios)

- **Forwarding para `EX`:**
  - Encaminhe o resultado de `EX/MEM` (quando `ex_mem.reg_write = '1'`, `ex_mem.rd /= 0` e não é load)
    com **prioridade máxima**, e de `MEM/WB` (quando `mem_wb.reg_write = '1'` e `mem_wb.rd /= 0`)
    como segunda prioridade, para **ambos** os operandos `rs1` e `rs2` no estágio `EX`.
  - O forwarding deve alimentar ALU, operações B/Zicond, `MUL*`, divisor iterativo, comparador
    de branches, endereço-base de `JALR`/load/store **e** o dado de store (`rs2` que segue para `EX/MEM`).
- **Load-Use Hazard (stall de 1 ciclo):**
  - Quando a instrução em `ID/EX` é um load (`mem_read = '1'`, `id_ex.rd /= 0`) e a instrução
    em `IF/ID` lê `id_ex.rd` (em `rs1` ou `rs2`, respeitando quais registradores a instrução
    realmente usa — ou conservadoramente quando `rs1`/`rs2` coincide):
    congele `PC` e `IF/ID` por 1 ciclo e injete uma bolha NOP em `ID/EX`.
- **Divisor iterativo ocupado (`div_busy` stall):**
  - Enquanto uma instrução `DIV`/`DIVU`/`REM`/`REMU` em `ID/EX` não concluiu na unidade iterativa,
    congele `PC`, `IF/ID` e `ID/EX`, inserindo bolha NOP em `EX/MEM` (para que instruções já em
    `MEM`/`WB` drenem normalmente e nenhuma instrução espúria avance).
  - Quando `div_done = '1'`, o resultado entra em `EX/MEM` na borda de subida e o pipeline retoma.
  - Atenção: nunca dispare o divisor para uma instrução que esteja sendo descartada por flush ou
    para uma bolha NOP!
- **Control Hazard (flush em branch/JAL/JALR):**
  - Quando uma instrução válida em `EX` toma desvio ou salto (`branch_taken`, `JAL`, `JALR`),
    atualize `PC` para o endereço-alvo na borda de subida e descarte (**flush** → bolha NOP)
    as instruções especulativas em `IF/ID` e `ID/EX` (note: o próprio `JAL`/`JALR` segue
    normalmente para `EX/MEM` para gravar `pc + 4` em `rd`).
  - Se `JAL` for resolvido já em `ID`, basta dar flush em `IF/ID` (lembrando de nunca tomar
    decisão de desvio em `ID` quando houver stall pendente ou instrução em `EX` dando flush).
- **Prioridade entre eventos de controle na borda de subida:**
  1. `rst = '1'` (assíncrono);
  2. `div_busy` stall (`EX` ocupado: congela `PC`, `IF/ID`, `ID/EX`; bolha em `EX/MEM`);
  3. redirecionamento de controle (`branch`/`JAL`/`JALR` tomado em `EX`: atualiza `PC`, flush em `IF/ID` e `ID/EX`);
  4. `load-use` stall (`ID`: congela `PC` e `IF/ID`; bolha em `ID/EX`);
  5. avanço normal (`PC <= PC + 4`).

## Reset e execução

`rst` é assíncrono e ativo em nível alto. Enquanto `rst = '1'`:
- `PC` = `0x00000000` (`instr_addr = 0x00000000`);
- todos os registradores de propósito geral leem como zero;
- todos os registradores de pipeline (`IF/ID`, `ID/EX`, `EX/MEM`, `MEM/WB`) são limpos para bolha NOP (`reg_write = '0'`, `mem_write = '0'`, `mem_read = '0'`, `valid = '0'`);
- a unidade iterativa de divisão fica ociosa (`idle`, `div_busy = '0'`);
- `data_write = '0'`, sem esperar borda de clock.

Programas terminam escrevendo em `tohost` (`SW` em `MEM`) e/ou entrando em `halt: j halt` (`JAL x0, 0`).
Note que, em pipeline, escritas espúrias de instruções especulativas após um branch/jump nunca
podem atingir `data_write = '1'`.
