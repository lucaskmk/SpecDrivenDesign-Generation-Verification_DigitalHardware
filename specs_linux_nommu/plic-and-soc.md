# Linux NOMMU SoC & Platform Integration Spec (DE5a-Net Avalon-MM)

Complementa as specs da CPU (`cpu.md`, `avalon-mm.md`, `riscv-rv32a.md`,
`riscv-linux-nommu.md`) com os requisitos de **SoC, interrupções externas e
sistema operacional** validados em silício com **Linux 6.18.7 NOMMU** na Terasic
DE5a-Net (`10AX115N2F45E1SG` @ `50 MHz`).

## 1. Mapa físico de memória (Avalon-MM, `50 MHz`)

| Faixa de endereço | Tamanho | Periférico | Notas |
|---|---:|---|---|
| `0x0000_0000 .. 0x0000_FFFF` | `64 KB` | `ROM_I` / `ROM_D` (M20K) | Bootloader mínimo (`boot_jtag.mif`, atualizável via `quartus_cdb --update_mif`). |
| `0x0001_0000 .. 0x0001_FFFF` | `64 KB` | `RAM0` (M20K) | Stack inicial do bootloader + scratchpad bare-metal. |
| `0x0200_0000 .. 0x0200_FFFF` | `64 KB` | **CLINT** (`riscv,clint0`) | `msip` (`+0x0000`), `mtimecmp` (`+0x4000`), `mtime` (`+0xBFF8`) @ `50 MHz`. |
| `0x0C00_0000 .. 0x0C3F_FFFF` | `4 MB` | **PLIC** (`riscv,plic0`) | Contexto 0 (hart 0 M-mode `MEIP`, cause `11`). Fonte `1` = `altera_jtaguart`. |
| `0x1000_0000 .. 0x1000_0007` | `8 B` | **`altera_avalon_jtag_uart`** | `DATA` (`+0x00`), `CONTROL` (`+0x04`). Console `ttyJ0` + `earlycon`. |
| `0x2000_0000 .. 0x2000_00FF` | `256 B` | `SYS_CTRL` | `CYCLE_LO/HI`, `MARK`, `TOHOST`, `DDR_STATUS` (`+0x10`: bit0=`cal_ok`, bit2=`si5340_done`). |
| `0x8000_0000 .. 0x8FFF_FFFF` | `256 MB` | **DDR4B** (`ddr4b_sys`) | Janela de 256 MB para o kernel Linux + initramfs + heap; árbitro 2:1 (`imm_*` + `dmm_*`). |

## 2. PLIC mínimo compatível com Linux (`riscv,plic0`)

Necessário porque drivers padrão do Linux (como `altera_jtaguart`) usam
`request_threaded_irq()`, que **rejeita** interrupções locais `per_cpu_devid`
ligadas diretamente ao `cpu0_intc` (`WARN_ON(irq_settings_is_per_cpu_devid)` em
`kernel/irq/manage.c`).

| Offset (base `0x0C00_0000`) | Registrador | Acesso | Descrição |
|---|---|---|---|
| `0x000004` | `priority[1]` | RW | Prioridade da fonte `1` (`irq_uart`), bits `2:0`. |
| `0x001000` | `pending[0]` | RO | Bit `1` = `irq_uart` pendente (`1` quando ativo). |
| `0x002000` | `enable[0][0]` | RW | Bit `1` = habilita fonte `1` para o contexto 0 (hart 0 M-mode). |
| `0x200000` | `threshold[0]` | RW | Limiar do contexto 0 (bits `2:0`). |
| `0x200004` | `claim/complete[0]` | RW | Leitura retorna `1` se `pending(1) & enable(1) & (prio(1) > threshold)` (e mascara até complete); escrita com `1` libera o claim. |

Saída para a CPU:
```text
irq_external <= '1' when (enable(1) = '1') and (claimed = '0') and
                         (irq_src1 = '1') and (prio1 > threshold)
                else '0';
```

## 3. Lições validadas no boot real do Linux 6.18.7 NOMMU

1. **`CONFIG_RISCV_M_MODE=y` exige M-mode + U-mode:** o kernel roda em M-mode, mas executa `/init` (BusyBox) em **U-mode** (`mstatus.MPP = "00"` antes do `mret`). `ECALL` deve gerar `mcause = 8` em U-mode e `11` em M-mode, e em U-mode as interrupções M-mode ficam globalmente habilitadas independente de `mstatus.MIE`.
2. **Alinhamento de FPU/ABI entre CPU, kernel e userspace:** como a CPU é **`RV32IMAFCB`** (**sem `D` double-precision**) e o `uClibc-ng` do Buildroot só suporta `ILP32` ou `ILP32D`, o Buildroot **deve** usar **`BR2_riscv_custom=y`**, **`BR2_RISCV_ABI_ILP32=y`** e desabilitar `RVD` (`# BR2_RISCV_ISA_RVD is not set`, `# BR2_RISCV_ISA_RVF is not set`). Com o padrão `ILP32D`, o BusyBox emite `fsd` (`0x02853c27`) e toma `SIGILL` (`mcause=2`).
3. **Carregamento rápido na DDR4B:** usar `altera_jtag_avalon_master` + `system-console` (`~1,75 s` para `3,98 MB` `Image` vs `~50–100 min` via `nios2-terminal`), deixando a `JTAG-UART` exclusivamente para o console `ttyJ0`.
4. **Device Tree obrigatório:** `clint@2000000` (`50 MHz`), `plic@c000000` (`riscv,ndev = <1>`), `serial@10000000` (`interrupts-extended = <&plic 1>`), `memory@80000000` (`256 MB`).
