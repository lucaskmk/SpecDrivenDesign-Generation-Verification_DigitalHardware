#!/usr/bin/env python3
"""Run bare-metal CoreMark ELF on a SpecHDL VHDL CPU via GHDL + Cocotb."""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path

REPO = Path("/home/soc/spec-riscv")
BENCH_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(REPO / "spec-riscv-test"))

from cocotb_tools.runner import VHDL, get_runner  # noqa: E402
from spec_riscv_test.contract import sources_for, validate_top  # noqa: E402


def run_cpu(cpu_dir: Path, elf_path: Path, out_dir: Path, max_cycles: int, fmax_mhz: float | None = None) -> dict:
    cpu_dir = cpu_dir.resolve()
    elf_path = elf_path.resolve()
    out_dir = out_dir.resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    validate_top(cpu_dir)
    sources = sources_for(cpu_dir)

    report = out_dir / "report.json"
    cfg_path = out_dir / "config.json"
    cfg_path.write_text(
        json.dumps({"elf": str(elf_path), "report": str(report), "max_cycles": max_cycles}, indent=2),
        encoding="utf-8",
    )

    t0 = time.monotonic()
    runner = get_runner("ghdl")
    runner.build(
        sources=[VHDL(s) for s in sources],
        hdl_toplevel="cpu",
        build_dir=out_dir / "build",
        always=True,
        build_args=["--std=08"],
        log_file=out_dir / "compile.log",
    )
    env = dict(os.environ)
    extra_py = [str(BENCH_DIR), str(REPO / "spec-riscv-test")]
    if env.get("PYTHONPATH"):
        extra_py.append(env["PYTHONPATH"])
    env["PYTHONPATH"] = os.pathsep.join(extra_py)
    env["SPECHDL_COREMARK_CONFIG"] = str(cfg_path)
    try:
        runner.test(
            hdl_toplevel="cpu",
            hdl_toplevel_lang="vhdl",
            test_module="tb_coremark",
            build_dir=out_dir / "build",
            test_args=["--std=08"],
            extra_env=env,
            log_file=out_dir / "sim.log",
        )
    except BaseException:
        if not report.exists():
            raise
    elapsed_wall = round(time.monotonic() - t0, 1)
    data = json.loads(report.read_text(encoding="utf-8"))
    data["cpu"] = str(cpu_dir)
    data["wall_seconds"] = elapsed_wall
    if fmax_mhz is not None and data.get("coremark_per_mhz") is not None:
        data["fmax_mhz"] = fmax_mhz
        data["coremark_at_fmax"] = round(data["coremark_per_mhz"] * fmax_mhz, 2)
    report.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return data


def main() -> int:
    parser = argparse.ArgumentParser(description="Run CoreMark on a SpecHDL CPU")
    parser.add_argument("--cpu", required=True, help="CPU directory (containing src/cpu.vhd)")
    parser.add_argument("--elf", required=True, help="Compiled CoreMark ELF")
    parser.add_argument("--out", required=True, help="Output directory")
    parser.add_argument("--max-cycles", type=int, default=2_000_000)
    parser.add_argument("--fmax-mhz", type=float, default=None)
    args = parser.parse_args()

    res = run_cpu(Path(args.cpu), Path(args.elf), Path(args.out), args.max_cycles, args.fmax_mhz)
    print(json.dumps(res, indent=2, sort_keys=True))
    return 0 if res.get("status") == "passed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
