#!/usr/bin/env python3
"""Generate and compile a Quartus 19.1 Standard project for DE5a-Net with any SpecHDL CPU."""
from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

REPO = Path("/home/soc/spec-riscv")
FPGA_DIR = REPO / "fpga_de5a"
RTL_DIR = FPGA_DIR / "rtl"
QUARTUS_ROOT = Path("/home/soc/intelFPGA_standard/19.1std/quartus")

QSF_PINOUT = """# ============================================================
# Terasic DE5a-Net (Intel Arria 10 10AX115N2F45E1SG) Pinout
# ============================================================
set_global_assignment -name FAMILY "Arria 10"
set_global_assignment -name DEVICE 10AX115N2F45E1SG
set_global_assignment -name TOP_LEVEL_ENTITY de5a_spechdl_top
set_global_assignment -name VHDL_INPUT_VERSION VHDL_2008
set_global_assignment -name NUM_PARALLEL_PROCESSORS ALL
set_global_assignment -name PROJECT_OUTPUT_DIRECTORY output_files

# CLOCK (50 MHz)
set_instance_assignment -name IO_STANDARD "1.8 V" -to CLK_50_B3D
set_location_assignment PIN_AN7 -to CLK_50_B3D

# RESET
set_instance_assignment -name IO_STANDARD "1.8 V" -to CPU_RESET_n
set_location_assignment PIN_AP24 -to CPU_RESET_n

# LED (Active-Low)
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

# HEX0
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

# HEX1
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


def quartus19_env() -> dict[str, str]:
    env = os.environ.copy()
    qroot = str(QUARTUS_ROOT)
    env["QUARTUS_ROOTDIR"] = qroot
    env["PATH"] = f"{qroot}/bin:{env.get('PATH', '')}"
    perl_paths = [
        f"{qroot}/linux64/perl/lib/5.28.1",
        f"{qroot}/linux64/perl/lib/5.28.1/x86_64-linux",
        f"{qroot}/linux64/perl/lib/site_perl/5.28.1",
        f"{qroot}/linux64/perl/lib/site_perl/5.28.1/x86_64-linux",
    ]
    existing_perl = env.get("PERL5LIB", "")
    env["PERL5LIB"] = ":".join(perl_paths + ([existing_perl] if existing_perl else []))
    return env


def build_project(cpu_dir: Path, mif_path: Path, work_dir: Path, clk_div_log2: int, no_compile: bool) -> None:
    src_dir = cpu_dir / "src"
    if not src_dir.is_dir():
        raise FileNotFoundError(f"CPU src directory not found: {src_dir}")
    cpu_vhds = sorted(src_dir.glob("*.vhd"))
    if not cpu_vhds:
        raise FileNotFoundError(f"No .vhd files found in {src_dir}")
    if not mif_path.is_file():
        raise FileNotFoundError(f"MIF file not found: {mif_path}")

    work_dir.mkdir(parents=True, exist_ok=True)
    shutil.copy2(mif_path, work_dir / "program_rom.mif")

    div_factor = 1 << clk_div_log2
    sdc_text = f"""create_clock -name clk_50 -period 20.000 [get_ports {{CLK_50_B3D}}]
create_generated_clock -name clk_cpu -source [get_ports {{CLK_50_B3D}}] -divide_by {div_factor} [get_registers {{clk_cpu}}]
derive_clock_uncertainty

set_false_path -from [get_ports {{CPU_RESET_n}}]
set_false_path -to [get_ports {{LED[*] LED_BRACKET[*] HEX0_D[*] HEX0_DP HEX1_D[*] HEX1_DP}}]
"""
    (work_dir / "de5a_spechdl.sdc").write_text(sdc_text, encoding="utf-8")

    qpf_text = 'QUARTUS_VERSION = "19.1"\nPROJECT_REVISION = "de5a_spechdl"\n'
    (work_dir / "de5a_spechdl.qpf").write_text(qpf_text, encoding="utf-8")

    rtl_files = [
        RTL_DIR / "rom_i_m20k.vhd",
        RTL_DIR / "rom_d_m20k.vhd",
        RTL_DIR / "ram_m20k.vhd",
        RTL_DIR / "issp_ctrl.vhd",
        RTL_DIR / "cpu_bus_bridge.vhd",
        RTL_DIR / "de5a_spechdl_top.vhd",
    ]
    qsf_lines = [
        QSF_PINOUT,
        f"set_parameter -name CLK_DIV_LOG2 {clk_div_log2}",
        'set_parameter -name INIT_FILE "\\"program_rom.mif\\""',
        "set_global_assignment -name SDC_FILE de5a_spechdl.sdc",
        "set_global_assignment -name MIF_FILE program_rom.mif",
        "",
        "# Golden Top-Level RTL",
    ]
    for f in rtl_files:
        qsf_lines.append(f"set_global_assignment -name VHDL_FILE {f.resolve()}")
    qsf_lines.append("")
    qsf_lines.append(f"# CPU Under Test ({cpu_dir.name})")
    for f in cpu_vhds:
        qsf_lines.append(f"set_global_assignment -name VHDL_FILE {f.resolve()}")

    (work_dir / "de5a_spechdl.qsf").write_text("\n".join(qsf_lines) + "\n", encoding="utf-8")
    print(f"==> Projeto Quartus 19.1 gerado em: {work_dir}")
    print(f"    CPU: {cpu_dir.name} ({len(cpu_vhds)} arquivos VHDL)")
    print(f"    ROM: {mif_path.name} -> program_rom.mif")
    print(f"    Clock CPU: 50 MHz / {div_factor} = {50.0 / div_factor:.2f} MHz")

    if no_compile:
        return

    cmd = [str(QUARTUS_ROOT / "bin" / "quartus_sh"), "--flow", "compile", "de5a_spechdl"]
    log_path = work_dir / "compile.log"
    print(f"==> Compilando no Quartus 19.1 (log em {log_path})...")
    with log_path.open("w", encoding="utf-8") as logf:
        proc = subprocess.Popen(
            cmd,
            cwd=work_dir,
            env=quartus19_env(),
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
        )
        assert proc.stdout is not None
        for line in proc.stdout:
            logf.write(line)
            if any(k in line for k in ("Error", "Warning (292", "Flow Status", "Total", "Fmax", "was successful")):
                sys.stdout.write(line)
        rc = proc.wait()
    if rc != 0:
        raise RuntimeError(f"Quartus 19.1 falhou (exit {rc}). Veja {log_path}")
    sof = work_dir / "output_files" / "de5a_spechdl.sof"
    print(f"==> Compilacao concluida! SOF: {sof}")


def main() -> None:
    ap = argparse.ArgumentParser(description="Build DE5a-Net Quartus 19.1 project for a SpecHDL CPU.")
    ap.add_argument("--cpu", type=Path, required=True, help="Path to CPU directory (e.g. experimentos/rv32i_gemini4_hydrogen_1)")
    ap.add_argument("--mif", type=Path, default=FPGA_DIR / "sw" / "out" / "coremark_rv32i_iter1.mif")
    ap.add_argument("--clk-div-log2", type=int, default=3, help="CPU clock divider power of 2 (3 => 6.25 MHz, 2 => 12.5 MHz)")
    ap.add_argument("--work-dir", type=Path, default=None)
    ap.add_argument("--no-compile", action="store_true")
    args = ap.parse_args()

    cpu_dir = args.cpu.resolve()
    work_dir = args.work_dir.resolve() if args.work_dir else (FPGA_DIR / "build" / cpu_dir.name)
    build_project(cpu_dir, args.mif.resolve(), work_dir, args.clk_div_log2, args.no_compile)


if __name__ == "__main__":
    main()
