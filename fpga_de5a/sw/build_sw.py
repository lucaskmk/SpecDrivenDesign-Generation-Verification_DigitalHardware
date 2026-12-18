#!/usr/bin/env python3
"""Build CoreMark ELFs and Quartus MIFs for the DE5a-Net Golden Top-Level."""
from __future__ import annotations

import argparse
import subprocess
from pathlib import Path

from elf2mif import elf_to_mif

REPO = Path("/home/soc/spec-riscv")
SW_DIR = Path(__file__).resolve().parent
OUT_DIR = SW_DIR / "out"
COREMARK_PORT = REPO / "benchmarks" / "coremark"
COREMARK_SRC = REPO / ".venv" / "opt" / "coremark"
GCC = REPO / ".venv" / "bin" / "riscv64-unknown-elf-gcc"
SIZE = REPO / ".venv" / "bin" / "riscv64-unknown-elf-size"

PROFILES = {
    "rv32i": "rv32i",
    "rv32im": "rv32im",
    "rv32imb_zicond": "rv32im_zba_zbb_zbs_zicond",
    "rv32imcb_zicond": "rv32imc_zba_zbb_zbs_zicond",
}

COREMARK_C_FILES = [
    "core_list_join.c",
    "core_main.c",
    "core_matrix.c",
    "core_state.c",
    "core_util.c",
]


def build_one(profile: str, iterations: int, opt: str = "-O2") -> tuple[Path, Path]:
    march = PROFILES[profile]
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    stem = f"coremark_{profile}_iter{iterations}"
    elf = OUT_DIR / f"{stem}.elf"
    mif = OUT_DIR / f"{stem}.mif"

    cmd = [
        str(GCC),
        f"-march={march}",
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
        f'-DFLAGS_STR="{opt} -march={march} -funroll-loops"',
        f"-I{COREMARK_PORT}",
        f"-I{COREMARK_SRC}",
        f"-T{SW_DIR / 'link_fpga.ld'}",
        str(SW_DIR / "crt0_fpga.S"),
        str(SW_DIR / "core_portme_fpga.c"),
        *[str(COREMARK_SRC / f) for f in COREMARK_C_FILES],
        "-lgcc",
        "-o",
        str(elf),
    ]
    subprocess.run(cmd, check=True)
    nbytes = elf_to_mif(elf, mif)
    sz = subprocess.run([str(SIZE), str(elf)], check=True, capture_output=True, text=True).stdout.strip().splitlines()[-1]
    print(f"[{stem}] {sz}  | ROM MIF: {nbytes} B -> {mif.name}")
    return elf, mif


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--profiles", nargs="+", default=["rv32i", "rv32imb_zicond", "rv32imcb_zicond"])
    ap.add_argument("--iterations", nargs="+", type=int, default=[1, 100])
    args = ap.parse_args()
    for prof in args.profiles:
        for it in args.iterations:
            build_one(prof, it)


if __name__ == "__main__":
    main()
