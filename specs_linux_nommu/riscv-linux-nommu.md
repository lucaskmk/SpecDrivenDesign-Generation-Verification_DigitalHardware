# Linux NOMMU M-Mode System & Interrupt Specification (RV32IMAFCB + Zicsr)

This document specifies the exact M-mode privileged architecture, interrupt
handling, trap protocol, and system instructions required to boot a real
Linux NOMMU kernel (`CONFIG_MMU=n`, `CONFIG_RISCV_M_MODE=y`) on top of the
5-stage pipelined SpecHDL CPU.

## 1. Additional Top-Level Interrupt Ports (`entity cpu`)

Add three optional interrupt inputs to `entity cpu` with default `'0'` so all
existing `spec-riscv-test` and ACT4 testbenches remain 100% compatible:

```vhdl
irq_timer    : in std_logic := '0'; -- CLINT mtime >= mtimecmp (MTIP, cause 7)
irq_software : in std_logic := '0'; -- CLINT msip              (MSIP, cause 3)
irq_external : in std_logic := '0'; -- External IRQ (e.g. UART)(MEIP, cause 11)
```

## 2. System & Fence Instructions

| Instruction | Encoding | Required Behavior |
|---|---|---|
| `ECALL` | `0x00000073` | Synchronous trap with `mcause = 11` (`0x0000000B`) from M-mode or `mcause = 8` (`0x00000008`) from U-mode, `mepc = PC`, `mtval = 0` |
| `EBREAK` | `0x00100073` | Synchronous trap with `mcause = 3` (0x00000003), `mepc = PC`, `mtval = PC` |
| `MRET` | `0x30200073` | `mstatus.MIE <= mstatus.MPIE`, `mstatus.MPIE <= '1'`, `priv_mode <= mstatus.MPP`, `mstatus.MPP <= "00"` (U-mode, lowest implemented), flush pipeline, `PC <= mepc` |
| `WFI` | `0x10500073` | Execute as legal `NOP` (advances PC; never traps as illegal) |
| `FENCE` | `opcode=0001111, funct3=000` | Execute as legal `NOP` (advances PC) |
| `FENCE.I` | `opcode=0001111, funct3=001` | Flush IF/ID/EX pipeline stages and resume at `PC + 4` |

## 3. Machine-Mode CSRs (Linux NOMMU Required Set)

All CSRs from `riscv-zicsr.md` remain required, plus the following M-mode
interrupt and Linux early-boot CSRs:

| Address | Name | Access | Behavior |
|---|---|---|---|
| `0x300` | `mstatus` | RW | Bit 3 = `MIE`, Bit 7 = `MPIE`, Bits 12:11 = `MPP` (WARL: `"00"` = U-mode, `"11"` = M-mode; other encodings clamped to `"00"`), Bits 14:13 = `FS` (RW if FPU present). Reset: `MIE=0, MPIE=0, MPP="11"`, `priv_mode=M`. |
| `0x301` | `misa` | RO/WARL | `0x40001125` (RV32 + I + M + A + F + C). Writes ignored. |
| `0x304` | `mie` | RW | Bit 3 = `MSIE`, Bit 7 = `MTIE`, Bit 11 = `MEIE`. Other bits 0. Reset: `0`. |
| `0x305` | `mtvec` | RW | Bits 31:2 = `BASE`, Bits 1:0 = `MODE` (`00` Direct, `01` Vectored; `10`/`11` masked to `00`). Reset: `0`. |
| `0x340` | `mscratch` | RW | 32-bit scratch register. Reset: `0`. |
| `0x341` | `mepc` | RW | 32-bit exception PC (`mepc(0)` always `'0'` for IALIGN=16). Reset: `0`. |
| `0x342` | `mcause` | RW | Bit 31 = Interrupt flag, Bits 30:0 = Exception/Interrupt code. Reset: `0`. |
| `0x343` | `mtval` | RW | Faulting instruction bits / bad address / 0. Reset: `0`. |
| `0x344` | `mip` | RO | Bit 3 = `irq_software`, Bit 7 = `irq_timer`, Bit 11 = `irq_external`. Other bits 0. Writes ignored. |
| `0xB00`/`0xB80` | `mcycle`/`mcycleh` | RW | 64-bit cycle counter incrementing every clock cycle. |
| `0xB02`/`0xB82` | `minstret`/`minstreth` | RW | 64-bit retired instruction counter. |
| `0xC00`/`0xC80` | `cycle`/`cycleh` | RO | Read-only mirror of `mcycle`/`mcycleh`. |
| `0xC02`/`0xC82` | `instret`/`instreth` | RO | Read-only mirror of `minstret`/`minstreth`. |
| `0xF11`–`0xF14` | `mvendorid`/`marchid`/`mimpid`/`mhartid` | RO | Return `0x00000000`. |

**Linux Early-Boot Optional CSR Tolerance Rule:**
Reads to unimplemented standard M-mode optional CSRs probed by Linux
(`medeleg 0x302`, `mideleg 0x303`, `mcounteren 0x306`, `mcountinhibit 0x320`,
`mstatush 0x310`, `menvcfg 0x30A`, `pmpcfg0..3 0x3A0..0x3A3`,
`pmpaddr0..15 0x3B0..0x3BF`, `mhpmcounter*`, `mhpmevent*`, `mconfigptr 0xF15`,
`tselect 0x7A0`, `tdata1 0x7A1`) MUST return `0x00000000` and ignore writes
WITHOUT raising an illegal-instruction exception.

## 4. Trap & Asynchronous Interrupt Protocol (5-Stage Pipeline)

1. **Pending Interrupt Condition:**
   ```text
   mei_pend = mstatus.MIE and mie(11) and irq_external
   msi_pend = mstatus.MIE and mie(3)  and irq_software
   mti_pend = mstatus.MIE and mie(7)  and irq_timer
   irq_take = mei_pend or msi_pend or mti_pend
   ```
   Priority order: `MEI (cause=11)` > `MSI (cause=3)` > `MTI (cause=7)`.

2. **Taking a Trap (Exception or Interrupt):**
   - Only take asynchronous interrupts at a clean instruction boundary (e.g. when
     no multi-cycle DIV/FP/AMO stall is mid-flight, or commit the older
     instructions in MEM/WB and flush IF/ID/EX).
   - `mepc <= trap_pc` (for synchronous exceptions: PC of the faulting
     instruction; for interrupts: PC of the next instruction that would have
     executed).
   - `mcause <= ('1' & cause_code)` for interrupts, `('0' & cause_code)` for
     synchronous exceptions (`2` = illegal instruction, `3` = EBREAK, `11` = ECALL).
   - `mtval <= faulting_instruction` on illegal instruction, `0` on interrupts/ECALL.
   - `mstatus.MPIE <= mstatus.MIE`; `mstatus.MIE <= '0'`; `mstatus.MPP <= "11"`.
   - **Target PC:**
     - Direct mode (`mtvec(1 downto 0) = "00"`) or synchronous exception:
       `PC <= mtvec(31 downto 2) & "00"`.
     - Vectored mode (`mtvec(1 downto 0) = "01"`) and asynchronous interrupt:
       `PC <= std_logic_vector(unsigned(mtvec(31 downto 2) & "00") + shift_left(unsigned(cause), 2))`.
   - Flush IF/ID and ID/EX (and EX/MEM if trap is detected in MEM), cancel any
     younger store (`data_write <= '0'`), and **clear the RV32A reservation
     (`res_valid <= '0'`)**.

3. **Returning from Trap (`MRET`):**
   - `mstatus.MIE <= mstatus.MPIE`; `mstatus.MPIE <= '1'`; `mstatus.MPP <= "11"`.
   - Flush younger pipeline stages and set `PC <= mepc(31 downto 1) & '0'`.

## 5. RV32A (`LR.W` / `SC.W` / `AMO*.W`) in the 5-Stage Pipeline

- Implement all 11 RV32A instructions from `riscv-rv32a.md` cleanly using a
  2-cycle MEM-stage stall for `AMO*.W`:
  - **Cycle 1 (MEM read):** drive `data_addr = rs1`, `data_write = '0'`,
    `data_width = "10"`, capture `old_val <= data_read_data`, stall IF/ID/EX.
  - **Cycle 2 (MEM write):** compute `new_val = amo_op(old_val, rs2)`, drive
    `data_addr = rs1`, `data_write = '1'`, `data_width = "10"`,
    `data_write_data = new_val`, forward `old_val` to WB (`rd <= old_val`),
    release stall, and clear `res_valid <= '0'`.
- This 2-cycle AMO state machine avoids any combinational loop between
  `data_read_data` and `data_write_data`, synthesizes cleanly in Quartus,
  and works identically in GHDL, Verilator, and DE5a-Net M20K RAM.
