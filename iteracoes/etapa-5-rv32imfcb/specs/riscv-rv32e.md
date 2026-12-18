# RV32E — referência de implementação

Fonte: RISC-V Unprivileged ISA, base inteira embarcada `RV32E`, versão 2.0
(RISC-V International, CC-BY-4.0).

`RV32E` é uma **ISA base alternativa ao `RV32I`**, não uma extensão somada a
ele. Pode ser combinada com extensões padrão (`RV32EM`, `RV32EC`, `RV32EMC`,
`RV32EB`, etc.) usando a ABI `ilp32e`.

> Status no repositório: especificação de referência pronta para novas iterações;
> o `riscv-tests/isa/rv32ui` usa registradores acima de `x15`, portanto a
> validação oficial de `RV32E` requer `riscv-arch-test` (ACT4) ou suíte compilada
> com `-march=rv32e -mabi=ilp32e`, além do cadastro em `rvgen/contrato.py`.

## Diferenças em relação ao RV32I

Todas as instruções, formatos, imediatos, codificações, regras de busca, PC e
memória de `riscv-rv32i.md` continuam idênticos, **exceto pelo banco de
registradores**:

| Propriedade | RV32I | RV32E |
|---|---|---|
| Registradores inteiros | 32 (`x0` a `x31`) | **16 (`x0` a `x15`)** |
| Registrador fixo em zero | `x0` | `x0` |
| Largura de índice efetiva | 5 bits (`0..31`) | **4 bits úteis (`0..15`)**; bit 4 deve ser `0` |
| Índices `16..31` (`addr[4] = 1`) | válidos | **reservados / inexistentes** |

## Regras gerais e contrato de verificação

- A CPU **deve implementar fisicamente apenas 16 registradores** (`x0`–`x15`,
  ou 15 registradores graváveis `x1`–`x15` com `x0` constante em zero). Não
  implemente um banco de 32 registradores.
- Nenhuma porta externa de `entity cpu` em `specs/cpu.md` muda.
- Os campos `rd = instr[11:7]`, `rs1 = instr[19:15]` e `rs2 = instr[24:20]`
  continuam ocupando 5 bits na palavra da instrução.
- Em qualquer programa `RV32E` válido, o bit mais significativo de cada índice
  de registrador usado (`rd[4]`, `rs1[4]`, `rs2[4]`) é `0`.

## Comportamento para índices `16..31` (obrigatório para evitar bypass por RV32I)

Uma CPU com 32 registradores passaria silenciosamente em todos os programas
válidos de `RV32E`. Para tornar a restrição de 16 registradores verificável
pelas portas públicas da CPU:

- **Sem `Zicsr`/M-mode (perfil sem traps de `specs/cpu.md`):**
  - Qualquer leitura de `rs1` ou `rs2` com bit 4 igual a `'1'` (`16..31`) **deve
    retornar `0x00000000`**.
  - Qualquer escrita com `rd(4) = '1'` (`16..31`) **deve ser ignorada** (não
    pode criar estado nem sobrescrever `x0..x15` por aliasing/truncamento!).
- **Com `Zicsr`/M-mode ativo:**
  - Qualquer instrução que decodifique um operando de registrador ativo com
    índice `>= 16` deve disparar exceção síncrona de instrução ilegal
    (`mcause = 2`), sem alterar `x0..x15` nem a memória.

## Casos especiais obrigatórios

- `x0` sempre lê zero e ignora escritas.
- `x15` (`0x0F`, `01111`) é o maior registrador válido e funciona normalmente
  para leitura e escrita.
- **Sem aliasing:** escrever em `x16` (`10000`) ou `x17` (`10001`) **não** pode
  alterar `x0` ou `x1` (erro clássico ao indexar `regs(to_integer(unsigned(rd(3 downto 0))))`
  sem checar `rd(4) = '0'`).
- **Reset assíncrono:** com `rst = '1'`, `x0..x15` leem zero e `pc = 0x00000000`.

## Exemplos para conferir

| Cenário (sem traps) | Operação | Resultado esperado |
|---|---|---|
| Limite superior válido | `ADDI x15, x0, 42` seguido de `ADD x1, x15, x0` | `x15 = 42`, `x1 = 42` |
| Escrita fora da faixa | `ADDI x1, x0, 7` seguido de `ADDI x17, x0, 99` | `x1` continua `7` (sem aliasing!) |
| Leitura fora da faixa | `ADD x2, x17, x0` após tentativa de escrita em `x17` | `x2 = 0x00000000` |

## Notas para VHDL (`numeric_std`)

- Declare o banco com exatamente 16 posições (ou `1 to 15`), por exemplo:
  ```vhdl
  type reg_array_t is array (0 to 15) of std_logic_vector(31 downto 0);
  ```
- Na leitura e na escrita, **guarde o bit 4 na mesma condição** (regra 7 de
  `specs/vhdl.md`):
  ```vhdl
  if rd_addr(4) = '0' and rd_addr(3 downto 0) /= "0000" then
      regs(to_integer(unsigned(rd_addr(3 downto 0)))) <= rd_data;
  end if;
  ```
- Na síntese FPGA (Quartus), espera-se queda aproximada de metade nos
  registradores da CPU em relação ao `RV32I` (de ~1.023 para ~511 flip-flops
  no monociclo).
