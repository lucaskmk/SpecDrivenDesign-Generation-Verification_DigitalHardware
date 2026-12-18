#!/usr/bin/env python3
"""Build bare-metal EEMBC CoreMark ELFs for SpecHDL RISC-V profiles and verify on Sail."""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

REPO = Path("/home/soc/spec-riscv")
PORT_DIR = Path(__file__).resolve().parent
COREMARK_SRC = REPO / ".venv" / "opt" / "coremark"
OUT_ELFS = REPO / "out" / "coremark" / "elfs"
GCC = REPO / ".venv" / "bin" / "riscv64-unknown-elf-gcc"
OBJDUMP = REPO / ".venv" / "bin" / "riscv64-unknown-elf-objdump"
SAIL = REPO / ".venv" / "bin" / "sail_riscv_sim"

PROFILES = {
    "rv32i": {
        "march": "rv32i",
        "sail_cfg": REPO / "spec-riscv-test" / "act4" / "rv32i" / "sail.json",
    },
    "rv32im": {
        "march": "rv32im",
        "sail_cfg": REPO / "spec-riscv-test" / "act4" / "rv32im" / "sail.json",
    },
    "rv32imb_zicond": {
        "march": "rv32im_zba_zbb_zbs_zicond",
        "sail_cfg": REPO / "spec-riscv-test" / "act4" / "rv32imb_zicond" / "sail.json",
    },
    "rv32imcb_zicond": {
        "march": "rv32imc_zba_zbb_zbs_zicond",
        "sail_cfg": REPO / "spec-riscv-test" / "act4" / "rv32imcb_zicond_zicsr" / "sail.json",
    },
}

COREMARK_C_FILES = [
    "core_list_join.c",
    "core_main.c",
    "core_matrix.c",
    "core_state.c",
    "core_util.c",
]


def build_profile(profile: str, iterations: int, opt: str) -> dict:
    spec = PROFILES[profile]
    OUT_ELFS.mkdir(parents=True, exist_ok=True)
    elf = OUT_ELFS / f"coremark_{profile}_iter{iterations}.elf"

    cflags = [
        f"-march={spec['march']}",
        "-mabi=ilp32",
        "-mcmodel=medlow",
        opt,
        "-fno-common",
        "-funroll-loops",
        "-finline-functions",
        "-falign-functions=4",
        "-ffreestanding",
        "-nostartfiles",
        "-nostdlib",
        f"-DITERATIONS={iterations}",
        "-DPERFORMANCE_RUN=1",
        "-DTOTAL_DATA_SIZE=2000",
        "-DMEM_METHOD=MEM_STATIC",
        "-DSEED_METHOD=SEED_VOLATILE",
        "-DMAIN_HAS_NOARGC=1",
        "-DHAS_FLOAT=0",
        "-DHAS_TIME_H=0",
        "-DUSE_CLOCK=0",
        "-DHAS_STDIO=0",
        "-DHAS_PRINTF=0",
        f'-DFLAGS_STR="{opt} -march={spec["march"]} -funroll-loops"',
        f"-I{PORT_DIR}",
        f"-I{COREMARK_SRC}",
        f"-T{PORT_DIR / 'link.ld'}",
    ]
    sources = [str(PORT_DIR / "crt0.S"), str(PORT_DIR / "core_portme.c")] + [
        str(COREMARK_SRC / f) for f in COREMARK_C_FILES
    ]
    cmd = [str(GCC), *cflags, *sources, "-lgcc", "-o", str(elf)]
    subprocess.run(cmd, check=True)

    # Check zero CSR instructions in generated binary
    dis = subprocess.check_output([str(OBJDUMP), "-d", str(elf)], text=True)
    csr_hits = [ln for ln in dis.splitlines() if any(k in ln for k in ("\tcsr", "\tecall", "\tebreak", "\tmret"))]

    # Verify execution on Sail reference model
    sail_ok = False
    sail_out = ""
    if SAIL.exists() and spec["sail_cfg"].exists():
        proc = subprocess.run(
            [str(SAIL), "--config", str(spec["sail_cfg"]), str(elf)],
            capture_output=True,
            text=True,
            timeout=60,
        )
        sail_ok = proc.returncode == 0
        sail_out = (proc.stdout + proc.stderr).strip()

    size_bytes = elf.stat().st_size
    return {
        "profile": profile,
        "march": spec["march"],
        "iterations": iterations,
        "opt": opt,
        "elf": str(elf),
        "size_bytes": size_bytes,
        "csr_instructions": len(csr_hits),
        "sail_passed": sail_ok,
        "sail_output": sail_out[-200:],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Build bare-metal CoreMark ELFs for SpecHDL")
    parser.add_argument("--profiles", default="rv32i,rv32im,rv32imb_zicond")
    parser.add_argument("--iterations", type=int, default=1)
    parser.add_argument("--opt", default="-O2")
    args = parser.parse_args()

    results = []
    for p in [x.strip() for x in args.profiles.split(",") if x.strip()]:
        info = build_profile(p, args.iterations, args.opt)
        results.append(info)
        print(
            f"{p:16s} | size={info['size_bytes']:6d}B | csr={info['csr_instructions']} | "
            f"sail={'PASS' if info['sail_passed'] else 'FAIL'} | {info['elf']}"
        )
        if not info["sail_passed"]:
            print("  SAIL OUTPUT:", info["sail_output"], file=sys.stderr)
            return 1
    (OUT_ELFS / "manifest.json").write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
