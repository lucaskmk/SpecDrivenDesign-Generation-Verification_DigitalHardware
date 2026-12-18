# RV32A (`Zalrsc` + `Zaamo`) — referência de implementação

Fonte: RISC-V Unprivileged ISA, extensão "A" para instruções atômicas
(`Zalrsc` + `Zaamo`), versão 2.1 (RISC-V International, CC-BY-4.0).

Este arquivo define as 11 instruções atômicas de 32 bits (`.W`) do perfil RV32A
e complementa `riscv-rv32i.md` (ou `riscv-rv32e.md`). Instruções de 64 bits
(`.D`) são exclusivas de RV64 e ficam fora de escopo.

> Status no repositório: especificação de referência pronta para novas iterações;
> o `riscv-tests` oficial já inclui `rv32ua`, mas a habilitação no `rvgen` exige
> cadastrar o perfil em `rvgen/contrato.py`, `rvgen/riscv_asm.py` e no
> `spec-riscv-test`.

## Codificação (`opcode = 0x2F`, `0101111` = AMO)

Todas as instruções RV32A têm formato R-type com `opcode = 0x2F` e
`funct3 = 0x2` (`010`, palavra de 32 bits):

```text
instr[31:27] = funct5    instr[26] = aq    instr[25] = rl
instr[24:20] = rs2       instr[19:15] = rs1
instr[14:12] = funct3 (010)    instr[11:7] = rd    instr[6:0] = 0101111
```

| Instrução | `funct5` | `rs2` | Operação atômica no endereço `addr = rs1` |
|---|---:|---:|---|
| `LR.W` | `0x02` (`00010`) | `00000` | `rd <- mem[addr]`; registra reserva em `addr` |
| `SC.W` | `0x03` (`00011`) | `rs2` | se reserva válida em `addr`: `mem[addr] <- rs2`, `rd <- 0`; senão `rd <- 1`; limpa reserva |
| `AMOSWAP.W` | `0x01` (`00001`) | `rs2` | `old <- mem[addr]`; `mem[addr] <- rs2`; `rd <- old` |
| `AMOADD.W` | `0x00` (`00000`) | `rs2` | `old <- mem[addr]`; `mem[addr] <- old + rs2`; `rd <- old` |
| `AMOXOR.W` | `0x04` (`00100`) | `rs2` | `old <- mem[addr]`; `mem[addr] <- old XOR rs2`; `rd <- old` |
| `AMOAND.W` | `0x0C` (`01100`) | `rs2` | `old <- mem[addr]`; `mem[addr] <- old AND rs2`; `rd <- old` |
| `AMOOR.W` | `0x08` (`01000`) | `rs2` | `old <- mem[addr]`; `mem[addr] <- old OR rs2`; `rd <- old` |
| `AMOMIN.W` | `0x10` (`10000`) | `rs2` | `old <- mem[addr]`; `mem[addr] <- min_signed(old, rs2)`; `rd <- old` |
| `AMOMAX.W` | `0x14` (`10100`) | `rs2` | `old <- mem[addr]`; `mem[addr] <- max_signed(old, rs2)`; `rd <- old` |
| `AMOMINU.W` | `0x18` (`11000`) | `rs2` | `old <- mem[addr]`; `mem[addr] <- min_unsigned(old, rs2)`; `rd <- old` |
| `AMOMAXU.W` | `0x1C` (`11100`) | `rs2` | `old <- mem[addr]`; `mem[addr] <- max_unsigned(old, rs2)`; `rd <- old` |

## Regras gerais

- **Endereço sem imediato:** diferente de `LW`/`SW`, em todas as instruções `A`
  o endereço efetivo é **exatamente `rs1`** (não há offset imediato) e deve ser
  alinhado a 4 bytes (`rs1[1:0] = "00"`).
- **Largura no barramento:** `data_width` é sempre `"10"` (palavra de 32 bits).
- **Bits `aq` e `rl` (`instr[26:25]`):** em execução em ordem de um único hart
  (contrato atual do SpecHDL), todas as combinações de `aq`/`rl` (`00`, `01`,
  `10`, `11`) são aceitas e executam normalmente sem necessidade de barreiras
  extras.
- **Ordem de leitura e escrita em `AMO*`:** `rd` recebe sempre o valor
  **anterior** que estava em memória (`old`), mesmo quando `rd = rs1` ou
  `rd = rs2`. Se `rd = x0`, a atualização em memória continua ocorrendo e apenas
  a escrita em `x0` é descartada.
- **Estado da reserva (`LR.W` / `SC.W`):**
  - Dois registradores internos na CPU: `res_valid : std_logic` e
    `res_addr : std_logic_vector(31 downto 0)`.
  - Reset assíncrono (`rst = '1'`): `res_valid <= '0'`.
  - `LR.W`: grava `res_valid <= '1'` e `res_addr <= rs1` na borda de subida.
  - `SC.W`: tem sucesso se e somente se `res_valid = '1'` e `res_addr = rs1`.
    - Sucesso: `data_write = '1'`, `data_write_data = rs2`, `rd <- 0x00000000`.
    - Falha: `data_write = '0'` (RAM **não** é modificada), `rd <- 0x00000001`.
    - Em **ambos os casos**, `res_valid <= '0'` na borda de subida.
  - Qualquer escrita ordinária (`SB`, `SH`, `SW`) ou `AMO*` na palavra reservada
    (ou, de forma conservadora, qualquer store/AMO ou trap) deve invalidar a
    reserva (`res_valid <= '0'`).

## Interação com `specs/cpu.md` (monociclo vs. multiciclo)

- As portas de `entity cpu` não mudam.
- **Em monociclo:** como `data_read_data` é uma leitura combinacional assíncrona
  da RAM virtual em `data_addr = rs1` e a escrita ocorre na borda de subida
  quando `data_write = '1'`, uma `AMO*` pode ler `old = data_read_data`,
  calcular `new_val = op(old, rs2)`, dirigir `data_write_data <= new_val` e
  `data_write <= '1'`, e confirmar `rd <= old` e a escrita na RAM na mesma borda
  de subida — **desde que o testbench da RAM não crie laço combinacional entre
  `data_write_data` e `data_read_data`**.
- **Em multiciclo (recomendado para síntese e clareza de protocolo):** `AMO*`
  executa em dois ciclos de acesso: ciclo 1 lê `old` (`data_write = '0'`),
  ciclo 2 escreve `op(old, rs2)` (`data_write = '1'`) e grava `rd <= old`.

## Casos especiais obrigatórios

- `SC.W` sem `LR.W` prévio → `rd = 1`, memória inalterada.
- `SC.W` em endereço diferente do `LR.W` → `rd = 1`, memória inalterada, reserva
  limpa (um segundo `SC.W` no endereço original também falha!).
- `LR.W` seguido de `SC.W` no mesmo endereço, e depois **segundo `SC.W`** no
  mesmo endereço → o 1º retorna `0` e grava; o 2º retorna `1` e não grava.
- `LR.W` seguido de `SW` no mesmo endereço e depois `SC.W` → `SC.W` retorna `1`
  e não sobrescreve o valor do `SW`.
- `AMOMIN.W`/`AMOMAX.W` com `0x80000000` vs. `0x00000001` (com sinal) versus
  `AMOMINU.W`/`AMOMAXU.W` (sem sinal).
- `AMOSWAP.W x0, x2, (x1)`: atualiza a memória com `x2` e mantém `x0 = 0`.
- `AMOADD.W x1, x1, (x1)`: usa `x1` como endereço **e** operando **e** destino
  (lê memória em `x1`, soma o valor antigo de `x1`, grava a soma na memória e
  escreve o valor antigo da memória em `x1`).

## Exemplos para conferir

| Instrução | `mem[addr]` antes | `rs2` | `rd` | `mem[addr]` depois |
|---|---|---|---|---|
| `AMOSWAP.W` | `0x00000010` | `0x00000099` | `0x00000010` | `0x00000099` |
| `AMOADD.W` | `0xFFFFFFFF` | `0x00000002` | `0xFFFFFFFF` | `0x00000001` |
| `AMOAND.W` | `0x00FF00FF` | `0x0F0F0F0F` | `0x00FF00FF` | `0x000F000F` |
| `AMOMIN.W` | `0xFFFFFFFF` (-1) | `0x00000001` | `0xFFFFFFFF` | `0xFFFFFFFF` (-1) |
| `AMOMINU.W` | `0xFFFFFFFF` | `0x00000001` | `0xFFFFFFFF` | `0x00000001` |
| `LR.W` + `SC.W` (mesmo `addr`) | `0x12345678` | `0xCAFEBABE` | `0x00000000` | `0xCAFEBABE` |
| `SC.W` (sem reserva) | `0x12345678` | `0xCAFEBABE` | `0x00000001` | `0x12345678` |

## Notas para VHDL (`numeric_std`)

- Para `AMOMIN.W`/`AMOMAX.W`, compare `signed(old_val)` com `signed(rs2)`; para
  `AMOMINU.W`/`AMOMAXU.W`, compare `unsigned(old_val)` com `unsigned(rs2)`.
- Guarde a reserva em um processo síncrono com reset assíncrono em `rst = '1'`.
- Em `SC.W`, condicione `data_write` **combinacionalmente** ao sucesso da
  reserva (`is_sc_w and res_valid and (res_addr = rs1)`), para que um `SC.W`
  que falha jamais emita pulso de escrita na RAM.
