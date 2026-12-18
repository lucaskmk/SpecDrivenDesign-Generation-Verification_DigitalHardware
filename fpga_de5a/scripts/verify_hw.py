#!/usr/bin/env python3
"""Read ISSP telemetry + RAM0 CoreMark mailbox from DE5a-Net and verify CRCs."""
from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path

QUARTUS_STP = Path("/home/soc/intelFPGA_standard/19.1std/quartus/bin/quartus_stp")
TCL_SCRIPT = Path(__file__).resolve().parent / "verify_hw.tcl"

# Official EEMBC CoreMark PERFORMANCE_RUN CRCs (seed1=0, seed2=0, seed3=0x66)
EXPECTED_CRCS_ITER1 = {
    "seedcrc": 0xE9F5,
    "crclist": 0xE714,
    "crcmatrix": 0x1FD7,
    "crcstate": 0x8E3A,
    "crcfinal": 0xE714,
}


def run_verify(do_reset: bool, clk_mhz: float) -> int:
    env = os.environ.copy()
    env["QUARTUS_ROOTDIR"] = "/home/soc/intelFPGA_standard/19.1std/quartus"
    cmd = [str(QUARTUS_STP), "-t", str(TCL_SCRIPT)]
    if do_reset:
        cmd.append("reset")
    res = subprocess.run(cmd, env=env, capture_output=True, text=True)
    if res.returncode != 0:
        print(res.stdout)
        print(res.stderr, file=sys.stderr)
        return res.returncode

    kv: dict[str, str] = {}
    for line in res.stdout.splitlines():
        if "=" in line:
            k, v = line.split("=", 1)
            kv[k.strip()] = v.strip()

    probe_hex = kv.get("ISSP_PROBE", "")
    ram_hex = kv.get("RAM0_MAILBOX", "")
    if len(probe_hex) != 32:
        print(f"ERRO: ISSP_PROBE inesperado: {probe_hex!r}")
        print(res.stdout)
        return 1

    status_word = int(probe_hex[0:8], 16)
    tohost_issp = int(probe_hex[8:16], 16)
    last_pc = int(probe_hex[16:24], 16)
    hw_cycles_issp = int(probe_hex[24:32], 16)

    # quartus_stp returns words MSB-first (word 15 .. word 0) or LSB-first depending on version;
    # detect by locating MAILBOX_MAGIC (0xC0DE5A01) at index 0 or index 15!
    if len(ram_hex) != 16 * 8:
        print(f"ERRO: RAM0_MAILBOX tamanho inesperado ({len(ram_hex)} chars): {ram_hex!r}")
        return 1
    raw_words = [int(ram_hex[i * 8 : (i + 1) * 8], 16) for i in range(16)]
    if raw_words[0] == 0xC0DE5A01:
        words = raw_words
    elif raw_words[15] == 0xC0DE5A01:
        words = list(reversed(raw_words))
    else:
        words = raw_words

    magic = words[0]
    tohost_ram = words[1]
    iterations = words[2]
    cycles_lo = words[3]
    cycles_hi = words[4]
    cycles_64 = (cycles_hi << 32) | cycles_lo
    crcs = {
        "seedcrc": words[5],
        "crclist": words[6],
        "crcmatrix": words[7],
        "crcstate": words[8],
        "crcfinal": words[9],
    }
    validated = words[10]
    errors = words[11]

    print("=" * 68)
    print(f"  DE5a-Net Silicon Verification  ({kv.get('HW', '?')} / {kv.get('DEV', '?')})")
    print("=" * 68)
    print(f"  ISSP status   : 0x{status_word:08X}  (pass={(status_word>>1)&1}, fail={(status_word>>2)&1}, run={status_word&1})")
    print(f"  ISSP tohost   : {tohost_issp}   | last_pc = 0x{last_pc:08X} | hw_cycles = {hw_cycles_issp:,}")
    print(f"  Mailbox magic : 0x{magic:08X}  ({'OK' if magic == 0xC0DE5A01 else 'MISMATCH'})")
    print(f"  Iterations    : {iterations}")
    print(f"  HW Cycles     : {cycles_64:,} ciclos (@ {clk_mhz:.2f} MHz = {cycles_64 / (clk_mhz * 1e6):.4f} s)")
    if cycles_64 > 0 and iterations > 0:
        cm_per_mhz = (iterations * 1e6) / cycles_64
        cm_real = cm_per_mhz * clk_mhz
        print(f"  CoreMark/MHz  : {cm_per_mhz:.4f}  |  CoreMark real @ {clk_mhz:.2f} MHz: {cm_real:.2f}")
    print(f"  Validated     : {validated}  |  Errors: {errors}  |  tohost(RAM): {tohost_ram}")
    print("  CRCs:")
    all_crc_ok = True
    for name, val in crcs.items():
        if iterations == 1:
            exp = EXPECTED_CRCS_ITER1[name]
            ok = val == exp
            all_crc_ok = all_crc_ok and ok
            tag = "OK" if ok else f"FAIL (esp 0x{exp:04X})"
            print(f"    {name:10s} = 0x{val:04X}  [{tag}]")
        else:
            print(f"    {name:10s} = 0x{val:04X}")

    passed = (
        magic == 0xC0DE5A01
        and tohost_issp == 1
        and tohost_ram == 1
        and validated == 1
        and errors == 0
        and (all_crc_ok if iterations == 1 else True)
    )
    print("=" * 68)
    print(f"  VEREDITO HARDWARE: {'PASS (VALIDADO EM SILICIO!)' if passed else 'FAIL'}")
    print("=" * 68)
    return 0 if passed else 1


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--reset", action="store_true", help="Pulse jtag_rst via ISSP before polling")
    ap.add_argument("--clk-mhz", type=float, default=6.25, help="CPU clock frequency in MHz (default: 6.25)")
    args = ap.parse_args()
    sys.exit(run_verify(args.reset, args.clk_mhz))


if __name__ == "__main__":
    main()
