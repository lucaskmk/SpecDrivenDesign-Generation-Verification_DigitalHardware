# Especificação da CPU RISC-V (Etapa 6 — Linux NOMMU)

- RV32IMAFCB_ZICOND_ZICSR pipeline 5 estágios (IF, ID, EX, MEM, WB) pronta para Linux NOMMU em modo M

Esta especificação evolui a CPU pipeline 5 estágios da Etapa 5 (`RV32IMFCB_ZICOND_ZICSR`)
adicionando:
1. Extensão atômica **RV32A (`Zalrsc` + `Zaamo`)** — 11 instruções (`LR.W`, `SC.W`, `AMO*.W`) com máquina de estados de 2 ciclos no estágio MEM para `AMO*` (zero laço combinacional).
2. **Modo M completo para Linux NOMMU** (`ECALL`, `EBREAK`, `MRET`, `WFI`, `FENCE`, `FENCE.I`, `mie`, `mip`, `mstatus.MIE/MPIE/MPP`, `mtvec` Direct/Vectored, exceções síncronas e interrupções assíncronas `irq_timer`, `irq_software`, `irq_external`).

O arquivo obrigatório é `src/cpu.vhd`, com esta entidade exata:

```vhdl
entity cpu is
    port(
        clk             : in  std_logic;
        rst             : in  std_logic;
        instr_addr      : out std_logic_vector(31 downto 0);
        instr_data      : in  std_logic_vector(31 downto 0);
        data_addr       : out std_logic_vector(31 downto 0);
        data_write      : out std_logic;
        data_width      : out std_logic_vector(1 downto 0);
        data_write_data : out std_logic_vector(31 downto 0);
        data_read_data  : in  std_logic_vector(31 downto 0);
        irq_timer       : in  std_logic := '0';
        irq_software    : in  std_logic := '0';
        irq_external    : in  std_logic := '0'
    );
end cpu;
```

## Contrato do top-level

Esta é a única interface externa da CPU. Não crie `cpu_top`, generics de ROM,
nem instancie ROM ou RAM dentro da CPU. Os 3 pinos `irq_*` possuem valor
padrão `'0'` para manter 100% de compatibilidade com `spec-riscv-test` e `ACT4`.

### Pipeline 5 estágios (IF, ID, EX, MEM, WB)
- Estágios reais separados por registradores `IF/ID`, `ID/EX`, `EX/MEM`, `MEM/WB`.
- Forwarding completo EX→EX e MEM→EX para inteiros e ponto flutuante.
- Stall automático de 1 ciclo para load-use hazard, stall multi-ciclo para `DIV`/`REM`/`FDIV`/`FSQRT` e stall de 2 ciclos no estágio MEM para instruções `AMO*.W`.
- Suporte completo a `IALIGN = 16` (`RV32C`: `Zca` + `Zcf`), `RV32B` (`Zba`, `Zbb`, `Zbs`), `Zicond`, `RV32F` (IEEE-754), `RV32A` (`Zalrsc` + `Zaamo`) e `Zicsr` + Modo M completo (traps e interrupções).

### Busca, Dados e Reset
- `instr_addr` expõe o PC de busca; `instr_data` é leitura combinacional de 32 bits (suportando PC alinhado a 2 bytes para instruções comprimidas).
- `data_width`: `"00"` byte, `"01"` meia palavra, `"10"` palavra (32 bits).
- `data_read_data` retorna a palavra de 32 bits alinhada em `data_addr & 0xFFFFFFFC`.
- `data_write = '1'` confirma a escrita na borda de subida de `clk`.
- `rst` é assíncrono e ativo alto: zera PC (`0x00000000`), registradores, estado de pipeline, reserva `LR/SC` (`res_valid = '0'`), `mstatus.MIE = '0'` e `mie = 0`.
