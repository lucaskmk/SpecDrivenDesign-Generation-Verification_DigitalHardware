#!/usr/bin/env python3
"""Verify DE5a-Net Avalon-MM + DDR4B SoC (ISSP + RAM0 mailbox)."""
from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path

QUARTUS_STP = Path("/home/soc/intelFPGA_standard/19.1std/quartus/bin/quartus_stp")
TCL_SCRIPT = Path(__file__).resolve().parent / "verify_soc.tcl"
MAGIC = 0xA7A45A01


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--reset", action="store_true")
    args = ap.parse_args()

    env = os.environ.copy()
    env["QUARTUS_ROOTDIR"] = "/home/soc/intelFPGA_standard/19.1std/quartus"
    cmd = [str(QUARTUS_STP), "-t", str(TCL_SCRIPT)]
    if args.reset:
        cmd.append("reset")
    res = subprocess.run(cmd, env=env, capture_output=True, text=True)
    if res.returncode != 0:
        print(res.stdout)
        print(res.stderr, file=sys.stderr)
        return res.returncode

    kv = {}
    for line in res.stdout.splitlines():
        if "=" in line:
            k, v = line.split("=", 1)
            kv[k.strip()] = v.strip()

    probe_hex = kv.get("ISSP_PROBE", "")
    ram_hex = kv.get("RAM0_MAILBOX", "")
    status_word = int(probe_hex[0:8], 16)
    tohost_issp = int(probe_hex[8:16], 16)
    last_pc = int(probe_hex[16:24], 16)
    cycles_issp = int(probe_hex[24:32], 16)

    raw = [int(ram_hex[i * 8 : (i + 1) * 8], 16) for i in range(16)]
    words = raw if raw[0] == MAGIC else (list(reversed(raw)) if raw[15] == MAGIC else raw)

    (
        magic, tohost_ram, ram_ok, clint_ok,
        ddr_st, ddr_ok, ddr_tested, ddr_faddr, ddr_fgot,
        delta, cycles, uart_sent,
    ) = words[:12]

    passed = (
        magic == MAGIC
        and tohost_issp == 1
        and tohost_ram == 1
        and ram_ok == 1
        and clint_ok == 1
        and ddr_ok == 1
    )

    print("=" * 68)
    print(f"  DE5a-Net Avalon-MM + DDR4B SoC Verification ({kv.get('HW', '?')})")
    print("=" * 68)
    print(f"  ISSP status   : 0x{status_word:08X}  (pass={(status_word>>1)&1}, fail={(status_word>>2)&1}, run={status_word&1})")
    print(f"  ISSP tohost   : {tohost_issp} | last_pc=0x{last_pc:08X} | cycles={cycles_issp:,}")
    print(f"  Mailbox magic : 0x{magic:08X}  ({'OK' if magic == MAGIC else 'MISMATCH'})")
    print(f"  On-chip RAM   : {'PASS' if ram_ok == 1 else 'FAIL'}")
    print(f"  CLINT timer   : {'PASS' if clint_ok == 1 else 'FAIL'}  (delta={delta} ticks = 0x{delta:X})")
    print(f"  DDR4B status  : 0x{ddr_st:X}  (cal_ok={ddr_st&1}, cal_fail={(ddr_st>>1)&1}, si5340_done={(ddr_st>>2)&1})")
    print(f"  DDR4B memtest : {'PASS' if ddr_ok == 1 else 'FAIL'}  ({ddr_tested:,} words checked across 16 MB)")
    if not ddr_ok and ddr_faddr:
        print(f"  DDR4B fail    : addr=0x{ddr_faddr:08X} got=0x{ddr_fgot:08X}")
    print(f"  HW Cycles     : {cycles:,} (@ 50 MHz = {cycles / 50e6 * 1e3:.3f} ms)")
    print(f"  JTAG-UART TX  : {uart_sent} bytes enviados")
    print("=" * 68)
    print(f"  VEREDITO SoC  : {'PASS (VALIDADO EM SILICIO!)' if passed else 'FAIL'}")
    print("=" * 68)
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
