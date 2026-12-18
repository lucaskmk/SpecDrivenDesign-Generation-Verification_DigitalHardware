#!/usr/bin/env python3
"""Batch silicon validation of all approved SpecHDL CPUs on DE5a-Net (Arria 10)."""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

REPO = Path("/home/soc/spec-riscv")
EXP_DIR = REPO / "experimentos"
FPGA_DIR = REPO / "fpga_de5a"
SCRIPTS_DIR = FPGA_DIR / "scripts"
SW_OUT = FPGA_DIR / "sw" / "out"
OUT_DIR = REPO / "out" / "fpga_de5a_validation"
PY = REPO / ".venv" / "bin" / "python"

EXPECTED_CRCS_ITER1 = {
    "seedcrc": 0xE9F5,
    "crclist": 0xE714,
    "crcmatrix": 0x1FD7,
    "crcstate": 0x8E3A,
    "crcfinal": 0xE714,
}


def classify_cpu(name: str) -> tuple[int, str, str]:
    """Return (priority, stage_label, mif_profile)."""
    if name.startswith("pipe5_rv32imfcb_"):
        return (1, "Etapa 5 (Pipe5 RV32IMFCB+FPU)", "rv32imcb_zicond")
    if name.startswith("pipe5_from_rv32imb_"):
        return (2, "Etapa 4 (Pipe5 RV32IMB)", "rv32imb_zicond")
    if name.startswith("rv32imcb_zicsr_"):
        return (3, "Etapa 3 (RV32IMCB+Zicsr)", "rv32imcb_zicond")
    if name.startswith("rv32imb_zicond_"):
        return (4, "Etapa 2 (RV32IMB+Zicond)", "rv32imb_zicond")
    if name.startswith("rv32i_"):
        return (5, "Etapa 1 (RV32I)", "rv32i")
    if name.startswith("hibrido_"):
        return (6, "Hibrido (RV32I)", "rv32i")
    if any(k in name for k in ("_im_", "abl_m_", "prof_3")):
        return (7, "Aux/Ablacao (RV32IM)", "rv32im")
    return (8, "Outros (RV32I)", "rv32i")


def discover_approved_cpus(only_stages: bool = False) -> list[dict]:
    items = []
    for d in sorted(EXP_DIR.iterdir()):
        if not d.is_dir() or not (d / "src").is_dir():
            continue
        rj = d / "resultado.json"
        if not rj.exists() and (d / ".rvgen").is_dir():
            sess = sorted((d / ".rvgen").glob("sessao-*/resultado.json"))
            rj = sess[-1] if sess else None
        if not rj or not rj.exists():
            continue
        try:
            data = json.loads(rj.read_text(encoding="utf-8"))
        except Exception:
            continue
        ver = str(data.get("veredito") or data.get("status") or "").lower()
        if ver != "aprovado":
            continue
        prio, stage, profile = classify_cpu(d.name)
        if only_stages and prio > 5:
            continue
        items.append(
            {
                "name": d.name,
                "path": str(d),
                "priority": prio,
                "stage": stage,
                "profile": profile,
                "mif": str(SW_OUT / f"coremark_{profile}_iter1.mif"),
            }
        )
    items.sort(key=lambda x: (x["priority"], x["name"]))
    return items


def parse_fit_summary(path: Path) -> dict:
    res: dict[str, str | int] = {}
    if not path.is_file():
        return res
    txt = path.read_text(encoding="utf-8", errors="replace")
    m = re.search(r"Logic utilization \(in ALMs\)\s*:\s*([\d,]+)", txt)
    if m:
        res["alms"] = int(m.group(1).replace(",", ""))
    m = re.search(r"Total registers\s*:\s*([\d,]+)", txt)
    if m:
        res["registers"] = int(m.group(1).replace(",", ""))
    m = re.search(r"Total RAM Blocks\s*:\s*([\d,]+)", txt)
    if m:
        res["m20k"] = int(m.group(1).replace(",", ""))
    m = re.search(r"Total DSP Blocks\s*:\s*([\d,]+)", txt)
    if m:
        res["dsps"] = int(m.group(1).replace(",", ""))
    return res


def parse_sta_summary(path: Path) -> dict:
    res: dict[str, float] = {}
    if not path.is_file():
        return res
    txt = path.read_text(encoding="utf-8", errors="replace")
    # Worst setup slack across all corners for clk_cpu and clk_50
    for clk_name in ("clk_cpu", "clk_50"):
        slacks = [
            float(m.group(1))
            for m in re.finditer(
                rf"Type\s*:.*Setup '{clk_name}'\s*\nSlack\s*:\s*([+-]?\d+\.\d+)", txt
            )
        ]
        if slacks:
            res[f"setup_slack_{clk_name}"] = min(slacks)
    return res


def parse_verify_output(stdout: str) -> dict:
    info: dict[str, object] = {}
    m = re.search(r"HW Cycles\s*:\s*([\d,]+)", stdout)
    if m:
        info["hw_cycles"] = int(m.group(1).replace(",", ""))
    m = re.search(r"CoreMark/MHz\s*:\s*([\d.]+)", stdout)
    if m:
        info["coremark_per_mhz"] = float(m.group(1))
    m = re.search(r"Iterations\s*:\s*(\d+)", stdout)
    if m:
        info["iterations"] = int(m.group(1))
    m = re.search(r"ISSP tohost\s*:\s*(\d+)", stdout)
    if m:
        info["tohost"] = int(m.group(1))
    crcs = {}
    for k in ("seedcrc", "crclist", "crcmatrix", "crcstate", "crcfinal"):
        mc = re.search(rf"{k}\s*=\s*0x([0-9A-Fa-f]+)", stdout)
        if mc:
            crcs[k] = f"0x{mc.group(1).upper()}"
    if crcs:
        info["crcs"] = crcs
    info["passed"] = "VEREDITO HARDWARE: PASS" in stdout
    return info


def extract_compile_error(log_path: Path) -> str:
    if not log_path.is_file():
        return "compile.log not found"
    lines = log_path.read_text(encoding="utf-8", errors="replace").splitlines()
    errs = [l.strip() for l in lines if l.startswith("Error (") or l.startswith("Error:")]
    return " | ".join(errs[:3]) if errs else "Unknown Quartus compile error"


def write_reports(results: list[dict]) -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUT_DIR / "resultados.json").write_text(
        json.dumps(
            {
                "updated_at": datetime.now().isoformat(timespec="seconds"),
                "device": "10AX115N2F45E1SG (DE5a-Net)",
                "quartus": "19.1.0 Standard Edition",
                "clk_cpu_mhz": 6.25,
                "results": results,
            },
            indent=2,
            ensure_ascii=False,
        )
        + "\n",
        encoding="utf-8",
    )

    n_pass = sum(1 for r in results if r.get("status") == "PASS")
    n_fail = sum(1 for r in results if r.get("status") == "HW_FAIL")
    n_cfail = sum(1 for r in results if r.get("status") == "COMPILE_FAIL")
    md = [
        "# Validacao em Silicio — Terasic DE5a-Net (Arria 10 `10AX115N2F45E1SG`)",
        "",
        f"- **Atualizado em:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        f"- **Total testadas:** {len(results)} | **PASS:** {n_pass} | **HW_FAIL:** {n_fail} | **COMPILE_FAIL:** {n_cfail}",
        "- **Clock:** Memória M20K @ `50 MHz`, CPU @ `6,25 MHz` (divisor síncrono `÷8`, `0` PLLs)",
        "",
        "| # | Etapa | CPU | Perfil MIF | Status | Ciclos HW | CoreMark/MHz | ALMs | Regs | DSPs | Slack `clk_cpu` | Tempo |",
        "|---:|---|---|---|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for idx, r in enumerate(results, 1):
        cyc = f"{r['hw_cycles']:,}" if r.get("hw_cycles") else "-"
        cmm = f"{r['coremark_per_mhz']:.4f}" if r.get("coremark_per_mhz") else "-"
        alms = f"{r['alms']:,}" if r.get("alms") is not None else "-"
        regs = f"{r['registers']:,}" if r.get("registers") is not None else "-"
        dsps = f"{r['dsps']}" if r.get("dsps") is not None else "-"
        slk = f"{r['setup_slack_clk_cpu']:+.2f} ns" if r.get("setup_slack_clk_cpu") is not None else "-"
        dur = f"{r['elapsed_s']:.0f}s" if r.get("elapsed_s") else "-"
        st = r.get("status", "?")
        md.append(
            f"| {idx} | {r['stage']} | `{r['name']}` | `{r['profile']}` | **{st}** | {cyc} | {cmm} | {alms} | {regs} | {dsps} | {slk} | {dur} |"
        )
    # Add error notes if any
    failed = [r for r in results if r.get("status") != "PASS"]
    if failed:
        md.append("")
        md.append("## Detalhes de falhas")
        for r in failed:
            md.append(f"- **`{r['name']}`** ({r.get('status')}): {r.get('error', '')}")

    (OUT_DIR / "relatorio.md").write_text("\n".join(md) + "\n", encoding="utf-8")


def validate_one(item: dict, clk_div_log2: int, keep_db: bool) -> dict:
    t0 = time.time()
    name = item["name"]
    work_dir = FPGA_DIR / "build" / name
    sof = work_dir / "output_files" / "de5a_spechdl.sof"
    clk_mhz = 50.0 / (1 << clk_div_log2)

    rec: dict[str, object] = {
        "name": name,
        "stage": item["stage"],
        "profile": item["profile"],
        "clk_mhz": clk_mhz,
    }

    print(f"\n{'='*72}\n>>> [{item['stage']}] {name}  (MIF: {item['profile']})\n{'='*72}", flush=True)

    # 1. Compile in Quartus 19.1
    cmd_build = [
        str(PY),
        str(SCRIPTS_DIR / "build_cpu.py"),
        "--cpu",
        item["path"],
        "--mif",
        item["mif"],
        "--clk-div-log2",
        str(clk_div_log2),
        "--work-dir",
        str(work_dir),
    ]
    res_build = subprocess.run(cmd_build)
    if res_build.returncode != 0 or not sof.is_file():
        rec["status"] = "COMPILE_FAIL"
        rec["error"] = extract_compile_error(work_dir / "compile.log")
        rec["elapsed_s"] = round(time.time() - t0, 1)
        print(f"!!! COMPILE_FAIL ({name}): {rec['error']}", flush=True)
        return rec

    rec.update(parse_fit_summary(work_dir / "output_files" / "de5a_spechdl.fit.summary"))
    rec.update(parse_sta_summary(work_dir / "output_files" / "de5a_spechdl.sta.summary"))

    # 2. Program DE5a-Net
    res_pgm = subprocess.run([str(SCRIPTS_DIR / "program_fpga.sh"), str(sof)])
    if res_pgm.returncode != 0:
        rec["status"] = "PGM_FAIL"
        rec["error"] = f"quartus_pgm exit {res_pgm.returncode}"
        rec["elapsed_s"] = round(time.time() - t0, 1)
        return rec

    # 3. Verify via JTAG (ISSP + RAM0 CoreMark 5/5 CRCs)
    verify_out = ""
    verify_rc = 1
    for attempt in range(2):
        cmd_ver = [str(PY), str(SCRIPTS_DIR / "verify_hw.py"), "--clk-mhz", f"{clk_mhz:.4f}"]
        if attempt == 1:
            cmd_ver.append("--reset")
        res_ver = subprocess.run(cmd_ver, capture_output=True, text=True)
        verify_out = res_ver.stdout
        verify_rc = res_ver.returncode
        print(verify_out, flush=True)
        if verify_rc == 0:
            break
        if res_ver.stderr:
            print(res_ver.stderr, file=sys.stderr, flush=True)

    vinfo = parse_verify_output(verify_out)
    rec.update(vinfo)
    rec["status"] = "PASS" if (verify_rc == 0 and vinfo.get("passed")) else "HW_FAIL"
    if rec["status"] != "PASS":
        rec["error"] = f"verify_hw exit {verify_rc}, tohost={vinfo.get('tohost')}"

    # Clean heavy intermediate Quartus db dirs to save disk space (keep .sof and reports)
    if not keep_db:
        for sub in ("db", "incremental_db", "qdb"):
            p = work_dir / sub
            if p.is_dir():
                shutil.rmtree(p, ignore_errors=True)

    rec["elapsed_s"] = round(time.time() - t0, 1)
    return rec


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--only-stages", action="store_true", help="Only run Stages 1-5 CPUs (18 CPUs)")
    ap.add_argument("--clk-div-log2", type=int, default=3, help="Clock divider power of 2 (default: 3 => 6.25 MHz)")
    ap.add_argument("--keep-db", action="store_true", help="Keep Quartus db/incremental_db/qdb folders")
    ap.add_argument("--force", action="store_true", help="Re-run CPUs already marked PASS in resultados.json")
    ap.add_argument("--limit", type=int, default=0, help="Stop after N newly executed CPUs (0 = all)")
    args = ap.parse_args()

    cpus = discover_approved_cpus(only_stages=args.only_stages)
    print(f"==> Descobertas {len(cpus)} CPUs aprovadas para validacao na DE5a-Net.", flush=True)

    results_by_name: dict[str, dict] = {}
    json_path = OUT_DIR / "resultados.json"
    if json_path.is_file():
        prev = json.loads(json_path.read_text(encoding="utf-8"))
        for r in prev.get("results", []):
            results_by_name[r["name"]] = r

    executed = 0
    for item in cpus:
        name = item["name"]
        if not args.force and name in results_by_name and results_by_name[name].get("status") == "PASS":
            print(f"[SKIP] {name} ja validada (PASS).", flush=True)
            continue
        rec = validate_one(item, clk_div_log2=args.clk_div_log2, keep_db=args.keep_db)
        results_by_name[name] = rec
        ordered = [results_by_name[c["name"]] for c in cpus if c["name"] in results_by_name]
        write_reports(ordered)
        executed += 1
        if args.limit > 0 and executed >= args.limit:
            break

    ordered = [results_by_name[c["name"]] for c in cpus if c["name"] in results_by_name]
    write_reports(ordered)
    n_pass = sum(1 for r in ordered if r.get("status") == "PASS")
    print(f"\n==> LOTE FINALIZADO: {n_pass}/{len(ordered)} PASS! Relatorio: {OUT_DIR / 'relatorio.md'}", flush=True)


if __name__ == "__main__":
    main()
