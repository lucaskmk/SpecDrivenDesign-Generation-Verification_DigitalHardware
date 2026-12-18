#!/usr/bin/env python3
"""Render a 2-pane horizontal split monitor:
  Top pane    : Compact summary of all 36 CPUs (2 columns when wide enough)
  Bottom pane : Live log of the currently running build / JTAG verification
"""
from __future__ import annotations

import json
import re
import shutil
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from batch_validate import OUT_DIR, discover_approved_cpus  # noqa: E402

REPO = Path("/home/soc/spec-riscv")
TASK_LOG = Path(
    "/home/soc/.gemini/antigravity-cli/brain/74836ed9-9398-46bb-82cd-066887e7daf0/.system_generated/tasks/task-2498.log"
)

RST = "\033[0m"
BOLD = "\033[1m"
DIM = "\033[2m"
GREEN = "\033[32m"
YELLOW = "\033[33m"
CYAN = "\033[36m"
RED = "\033[31m"

SHORT_STAGE = {
    "Etapa 5 (Pipe5 RV32IMFCB+FPU)": "E5",
    "Etapa 4 (Pipe5 RV32IMB)": "E4",
    "Etapa 3 (RV32IMCB+Zicsr)": "E3",
    "Etapa 2 (RV32IMB+Zicond)": "E2",
    "Etapa 1 (RV32I)": "E1",
    "Hibrido (RV32I)": "HB",
    "Aux/Ablacao (RV32IM)": "IM",
    "Outros (RV32I)": "OT",
}


def shorten_cpu(name: str, max_len: int) -> str:
    s = name
    s = s.replace("pipe5_rv32imfcb_from_pipe5_", "p5_fpu_")
    s = s.replace("pipe5_from_rv32imb_zicond_", "p5_imb_")
    s = s.replace("rv32imcb_zicsr_from_rv32imb_zicond_", "imcb_")
    s = s.replace("rv32imb_zicond_", "imb_")
    s = s.replace("hibrido_n2a_rv32i_luna6_rtl_tb_", "hib2a_")
    s = s.replace("hibrido_n2b_rv32i_luna6_rtl_tbfull_", "hib2b_")
    s = s.replace("hibrido_rv32i_orq_luna6_rtl_", "hib1_")
    s = s.replace("gemini4_", "g4_")
    s = s.replace("deepseek_", "ds_")
    if len(s) <= max_len:
        return s
    return s[: max_len - 2] + ".."


def detect_running_cpu() -> tuple[str | None, str]:
    if not TASK_LOG.is_file():
        return None, ""
    txt = TASK_LOG.read_text(encoding="utf-8", errors="replace")
    matches = re.findall(r">>> \[[^\]]+\] (\S+)\s+\(MIF:", txt)
    if not matches:
        return None, ""
    cur = matches[-1]
    clog = REPO / "fpga_de5a" / "build" / cur / "compile.log"
    after_cur = txt.split(cur)[-1]
    if "VEREDITO HARDWARE:" in after_cur:
        return cur, "Finalizando"
    if "DE5a-Net Silicon Verification" in after_cur:
        return cur, "JTAG verify"
    if "quartus_pgm" in after_cur or "Gravando " in after_cur:
        return cur, "Programando"
    if clog.is_file():
        ctail = clog.read_text(encoding="utf-8", errors="replace")
        if "Quartus Prime Timing Analyzer was successful" in ctail:
            return cur, "Programando"
        if "Quartus Prime Assembler was successful" in ctail:
            return cur, "TimeQuest"
        if "Quartus Prime Fitter was successful" in ctail:
            return cur, "Assembler"
        if "Quartus Prime Analysis & Synthesis was successful" in ctail:
            return cur, "Fitter"
        return cur, "Sintese"
    return cur, "Iniciando"


def format_cell(
    idx: int,
    c: dict,
    rec: dict | None,
    running_name: str | None,
    running_phase: str,
    col_w: int,
) -> str:
    st = SHORT_STAGE.get(c["stage"], "??")
    # Fixed columns: idx(2) + sp + badge(4) + sp + st(2) + sp + name + sp + metric(15)
    metric_w = 16
    name_w = max(12, col_w - (2 + 1 + 4 + 1 + 2 + 1 + 1 + metric_w))
    sname = shorten_cpu(c["name"], name_w)

    if rec:
        status = rec.get("status", "?")
        if status == "PASS":
            badge = f"{GREEN}{BOLD}PASS{RST}"
        elif status == "COMPILE_FAIL":
            badge = f"{RED}{BOLD}CFAL{RST}"
        else:
            badge = f"{RED}{BOLD}FAIL{RST}"
        cyc = f"{rec['hw_cycles']:>7,}" if rec.get("hw_cycles") else "      -"
        alms = f"{rec['alms']:>5}" if rec.get("alms") is not None else "    -"
        metric = f"{cyc} {DIM}{alms}A{RST}"
        return f"{idx:>2} {badge} {CYAN}{st}{RST} {sname:<{name_w}} {metric}"
    if c["name"] == running_name:
        badge = f"{YELLOW}{BOLD}RUN {RST}"
        ph = f"{running_phase:<{metric_w}}"[:metric_w]
        return f"{idx:>2} {badge} {CYAN}{st}{RST} {BOLD}{sname:<{name_w}}{RST} {YELLOW}{ph}{RST}"
    return f"{DIM}{idx:>2} WAIT {st} {sname:<{name_w}} {'-':>{metric_w}}{RST}"


def get_live_log_lines(running_name: str | None, max_lines: int, width: int) -> tuple[str, list[str]]:
    if max_lines <= 0:
        return "", []
    # Prefer compile.log while Quartus is actively compiling; switch to task log during pgm/verify
    src_label = "batch log"
    lines: list[str] = []
    if running_name:
        clog = REPO / "fpga_de5a" / "build" / running_name / "compile.log"
        task_txt = TASK_LOG.read_text(encoding="utf-8", errors="replace") if TASK_LOG.is_file() else ""
        after_cur = task_txt.split(running_name)[-1] if running_name in task_txt else ""
        in_post_compile = any(
            k in after_cur
            for k in ("Compilacao concluida", "Gravando ", "DE5a-Net Silicon", "VEREDITO HARDWARE:")
        )
        if clog.is_file() and not in_post_compile:
            src_label = f"{running_name} — compile.log"
            raw = clog.read_text(encoding="utf-8", errors="replace").splitlines()
            lines = [l for l in raw if l.strip()][-max_lines:]
        else:
            src_label = f"{running_name} — JTAG / batch log"
            raw = after_cur.splitlines()
            lines = [l for l in raw if l.strip()][-max_lines:]
    elif TASK_LOG.is_file():
        raw = TASK_LOG.read_text(encoding="utf-8", errors="replace").splitlines()
        lines = [l for l in raw if l.strip()][-max_lines:]

    trimmed = [l[: width - 1] for l in lines]
    return src_label, trimmed


def main() -> None:
    term = shutil.get_terminal_size((140, 44))
    cols, rows = term.columns, term.lines

    cpus = discover_approved_cpus(only_stages=False)
    results_by_name: dict[str, dict] = {}
    jpath = OUT_DIR / "resultados.json"
    if jpath.is_file():
        data = json.loads(jpath.read_text(encoding="utf-8"))
        for r in data.get("results", []):
            results_by_name[r["name"]] = r

    running_name, running_phase = detect_running_cpu()
    if running_name in results_by_name:
        running_name = None

    total = len(cpus)
    done = sum(1 for c in cpus if c["name"] in results_by_name)
    n_pass = sum(1 for c in cpus if results_by_name.get(c["name"], {}).get("status") == "PASS")
    n_fail = done - n_pass
    n_wait = total - done - (1 if running_name else 0)

    times = [r["elapsed_s"] for r in results_by_name.values() if isinstance(r.get("elapsed_s"), (int, float))]
    avg_s = sum(times) / len(times) if times else 480.0
    rem_min = ((total - done) * avg_s) / 60.0

    bar_w = 24
    filled = int(round(bar_w * done / max(total, 1)))
    bar = f"{GREEN}{'█' * filled}{DIM}{'░' * (bar_w - filled)}{RST}"
    now = datetime.now().strftime("%H:%M:%S")

    out: list[str] = []
    out.append(
        f"{BOLD}{CYAN}DE5a-Net Silicon Validation (Arria 10 @ 6.25 MHz){RST}  "
        f"[{bar}] {BOLD}{done}/{total}{RST}  "
        f"{GREEN}PASS={n_pass}{RST} {RED if n_fail else DIM}FAIL={n_fail}{RST} "
        f"{YELLOW}RUN={1 if running_name else 0}{RST} {DIM}WAIT={n_wait}  ETA ~{rem_min:.0f}m  {now}{RST}"
    )

    two_col = cols >= 108
    if two_col:
        col_w = (cols - 3) // 2
        half = (total + 1) // 2  # 18 rows
        out.append(f"{DIM}{'─' * cols}{RST}")
        for r in range(half):
            left = format_cell(r + 1, cpus[r], results_by_name.get(cpus[r]["name"]), running_name, running_phase, col_w)
            r_idx = r + half
            if r_idx < total:
                right = format_cell(
                    r_idx + 1,
                    cpus[r_idx],
                    results_by_name.get(cpus[r_idx]["name"]),
                    running_name,
                    running_phase,
                    col_w,
                )
            else:
                right = ""
            out.append(f"{left} {DIM}│{RST} {right}")
    else:
        # Narrow terminal: show all completed/running + next few waiting
        out.append(f"{DIM}{'─' * cols}{RST}")
        max_top = max(10, rows // 2)
        shown = 0
        for idx, c in enumerate(cpus, 1):
            if shown >= max_top:
                break
            out.append(format_cell(idx, c, results_by_name.get(c["name"]), running_name, running_phase, cols - 1))
            shown += 1

    # Horizontal split bar + live log pane filling remaining height
    rem_rows = max(6, rows - len(out) - 3)
    log_label, log_lines = get_live_log_lines(running_name, rem_rows, cols)
    hdr_txt = f" LOG AO VIVO: {log_label} "
    pad_l = 3
    pad_r = max(2, cols - pad_l - len(hdr_txt))
    out.append(f"{BOLD}{CYAN}{'═' * pad_l}{hdr_txt}{'═' * pad_r}{RST}")
    for ln in log_lines:
        if "Error" in ln or "FAIL" in ln:
            out.append(f"{RED}{ln}{RST}")
        elif "PASS" in ln or "was successful" in ln or "succeeded" in ln:
            out.append(f"{GREEN}{ln}{RST}")
        elif "Critical Warning" in ln or "Warning" in ln:
            out.append(f"{YELLOW}{ln}{RST}")
        else:
            out.append(ln)

    print("\n".join(out))


if __name__ == "__main__":
    main()
