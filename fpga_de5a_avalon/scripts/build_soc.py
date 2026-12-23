#!/usr/bin/env python3
"""Build DE5a-Net Quartus 19.1 project for the native Avalon-MM SoC."""
from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

REPO = Path("/home/soc/spec-riscv")
SOC_DIR = REPO / "fpga_de5a_avalon"
RTL_DIR = SOC_DIR / "rtl"
QIP_FILE = SOC_DIR / "ip" / "jtag_uart_sys" / "jtag_uart_sys.qip"
DDR4_QIP = SOC_DIR / "ip" / "ddr4b_sys" / "ddr4b_sys.qip"
SI_QIP = SOC_DIR / "ip" / "si5340_controller" / "si5440a_b.qip"
DDR4_PINS = SOC_DIR / "ip" / "ddr4b_pins.qsf"
QUARTUS_ROOT = Path("/home/soc/intelFPGA_standard/19.1std/quartus")

QSF_PINOUT = """# Terasic DE5a-Net (Intel Arria 10 10AX115N2F45E1SG) Pinout
set_global_assignment -name FAMILY "Arria 10"
set_global_assignment -name DEVICE 10AX115N2F45E1SG
set_global_assignment -name TOP_LEVEL_ENTITY de5a_avalon_top
set_global_assignment -name VHDL_INPUT_VERSION VHDL_2008
set_global_assignment -name NUM_PARALLEL_PROCESSORS ALL
set_global_assignment -name PROJECT_OUTPUT_DIRECTORY output_files

set_instance_assignment -name IO_STANDARD "1.8 V" -to CLK_50_B3D
set_location_assignment PIN_AN7 -to CLK_50_B3D
set_instance_assignment -name IO_STANDARD "1.8 V" -to CPU_RESET_n
set_location_assignment PIN_AP24 -to CPU_RESET_n

set_instance_assignment -name IO_STANDARD "1.8 V" -to LED[0]
set_instance_assignment -name IO_STANDARD "1.8 V" -to LED[1]
set_instance_assignment -name IO_STANDARD "1.8 V" -to LED[2]
set_instance_assignment -name IO_STANDARD "1.8 V" -to LED[3]
set_location_assignment PIN_T11 -to LED[0]
set_location_assignment PIN_R11 -to LED[1]
set_location_assignment PIN_N15 -to LED[2]
set_location_assignment PIN_M15 -to LED[3]

set_instance_assignment -name IO_STANDARD "1.8 V" -to LED_BRACKET[0]
set_instance_assignment -name IO_STANDARD "1.8 V" -to LED_BRACKET[1]
set_instance_assignment -name IO_STANDARD "1.8 V" -to LED_BRACKET[2]
set_instance_assignment -name IO_STANDARD "1.8 V" -to LED_BRACKET[3]
set_location_assignment PIN_AF10 -to LED_BRACKET[0]
set_location_assignment PIN_AF9 -to LED_BRACKET[1]
set_location_assignment PIN_Y13 -to LED_BRACKET[2]
set_location_assignment PIN_W11 -to LED_BRACKET[3]

set_instance_assignment -name IO_STANDARD "1.2 V" -to HEX0_D[0]
set_instance_assignment -name IO_STANDARD "1.2 V" -to HEX0_D[1]
set_instance_assignment -name IO_STANDARD "1.2 V" -to HEX0_D[2]
set_instance_assignment -name IO_STANDARD "1.2 V" -to HEX0_D[3]
set_instance_assignment -name IO_STANDARD "1.2 V" -to HEX0_D[4]
set_instance_assignment -name IO_STANDARD "1.2 V" -to HEX0_D[5]
set_instance_assignment -name IO_STANDARD "1.8 V" -to HEX0_D[6]
set_instance_assignment -name IO_STANDARD "1.8 V" -to HEX0_DP
set_location_assignment PIN_AW8 -to HEX0_D[0]
set_location_assignment PIN_AY8 -to HEX0_D[1]
set_location_assignment PIN_AY9 -to HEX0_D[2]
set_location_assignment PIN_BA9 -to HEX0_D[3]
set_location_assignment PIN_BB9 -to HEX0_D[4]
set_location_assignment PIN_BD10 -to HEX0_D[5]
set_location_assignment PIN_V10 -to HEX0_D[6]
set_location_assignment PIN_AG9 -to HEX0_DP

set_instance_assignment -name IO_STANDARD "1.2 V" -to HEX1_D[0]
set_instance_assignment -name IO_STANDARD "1.2 V" -to HEX1_D[1]
set_instance_assignment -name IO_STANDARD "1.2 V" -to HEX1_D[2]
set_instance_assignment -name IO_STANDARD "1.2 V" -to HEX1_D[3]
set_instance_assignment -name IO_STANDARD "1.2 V" -to HEX1_D[4]
set_instance_assignment -name IO_STANDARD "1.2 V" -to HEX1_D[5]
set_instance_assignment -name IO_STANDARD "1.2 V" -to HEX1_D[6]
set_instance_assignment -name IO_STANDARD "1.2 V" -to HEX1_DP
set_location_assignment PIN_AM32 -to HEX1_D[0]
set_location_assignment PIN_AN32 -to HEX1_D[1]
set_location_assignment PIN_AN31 -to HEX1_D[2]
set_location_assignment PIN_AP31 -to HEX1_D[3]
set_location_assignment PIN_BA35 -to HEX1_D[4]
set_location_assignment PIN_BD34 -to HEX1_D[5]
set_location_assignment PIN_AR31 -to HEX1_D[6]
set_location_assignment PIN_BC28 -to HEX1_DP
"""


def q19_env() -> dict[str, str]:
    env = os.environ.copy()
    qroot = str(QUARTUS_ROOT)
    env["QUARTUS_ROOTDIR"] = qroot
    env["PATH"] = f"{qroot}/bin:{env.get('PATH', '')}"
    perl = [
        f"{qroot}/linux64/perl/lib/5.28.1",
        f"{qroot}/linux64/perl/lib/5.28.1/x86_64-linux",
        f"{qroot}/linux64/perl/lib/site_perl/5.28.1",
        f"{qroot}/linux64/perl/lib/site_perl/5.28.1/x86_64-linux",
    ]
    env["PERL5LIB"] = ":".join(perl + ([env["PERL5LIB"]] if env.get("PERL5LIB") else []))
    return env


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--cpu", type=Path, default=REPO / "experimentos" / "rv32i_luna6_avalon_1")
    ap.add_argument("--mif", type=Path, default=SOC_DIR / "sw" / "hello_soc.mif")
    ap.add_argument("--work-dir", type=Path, default=SOC_DIR / "build" / "rv32i_luna6_avalon_1")
    ap.add_argument("--top-vhd", type=Path, default=RTL_DIR / "de5a_avalon_top.vhd")
    args = ap.parse_args()

    cpu_dir = args.cpu.resolve()
    work_dir = args.work_dir.resolve()
    work_dir.mkdir(parents=True, exist_ok=True)
    shutil.copy2(args.mif.resolve(), work_dir / "program_rom.mif")

    sdc = """create_clock -name clk_50 -period 20.000 [get_ports {CLK_50_B3D}]
create_clock -name clk_50_si -period 20.000 [get_ports {CLK_50_B2J}]
create_clock -name ddr4b_refclk -period "300.000000 MHz" [get_ports {DDR4B_REFCLK_p}]
derive_pll_clocks
derive_clock_uncertainty
set_false_path -from [get_ports {CPU_RESET_n}]
set_false_path -to [get_ports {LED[*] LED_BRACKET[*] HEX0_D[*] HEX0_DP HEX1_D[*] HEX1_DP SI5340B_*}]
"""
    (work_dir / "de5a_avalon.sdc").write_text(sdc, encoding="utf-8")
    (work_dir / "de5a_avalon.qpf").write_text('QUARTUS_VERSION = "19.1"\nPROJECT_REVISION = "de5a_avalon"\n', encoding="utf-8")

    ddr4_pins_txt = DDR4_PINS.read_text(encoding="utf-8")
    qsf = [
        QSF_PINOUT,
        ddr4_pins_txt,
        'set_parameter -name INIT_FILE "\\"program_rom.mif\\""',
        "set_global_assignment -name SDC_FILE de5a_avalon.sdc",
        "set_global_assignment -name MIF_FILE program_rom.mif",
        f"set_global_assignment -name QIP_FILE {QIP_FILE.resolve()}",
        f"set_global_assignment -name QIP_FILE {DDR4_QIP.resolve()}",
        f"set_global_assignment -name VHDL_FILE {(RTL_DIR / 'clint_avalon.vhd').resolve()}",
        f"set_global_assignment -name VHDL_FILE {(RTL_DIR / 'plic_avalon.vhd').resolve()}",
        f"set_global_assignment -name VHDL_FILE {(RTL_DIR / 'avalon_m20k.vhd').resolve()}",
        f"set_global_assignment -name VHDL_FILE {args.top_vhd.resolve()}",
    ]
    for sv in sorted((SOC_DIR / "ip" / "si5340_controller").glob("*.v")):
        qsf.append(f"set_global_assignment -name VERILOG_FILE {sv.resolve()}")
    for vhd in sorted((cpu_dir / "src").glob("*.vhd")):
        qsf.append(f"set_global_assignment -name VHDL_FILE {vhd.resolve()}")
    (work_dir / "de5a_avalon.qsf").write_text("\n".join(qsf) + "\n", encoding="utf-8")

    log_path = work_dir / "compile.log"
    print(f"==> Compilando de5a_avalon ({cpu_dir.name}) no Quartus 19.1...")
    with log_path.open("w", encoding="utf-8") as logf:
        proc = subprocess.Popen(
            [str(QUARTUS_ROOT / "bin" / "quartus_sh"), "--flow", "compile", "de5a_avalon"],
            cwd=work_dir,
            env=q19_env(),
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
        )
        assert proc.stdout is not None
        for line in proc.stdout:
            logf.write(line)
            if any(k in line for k in ("Error", "was successful", "Fitter placement was successful")):
                sys.stdout.write(line)
        rc = proc.wait()
    if rc != 0:
        raise SystemExit(f"Quartus 19.1 falhou (exit {rc}). Veja {log_path}")
    print(f"==> SOF pronto: {work_dir / 'output_files' / 'de5a_avalon.sof'}")


if __name__ == "__main__":
    main()
