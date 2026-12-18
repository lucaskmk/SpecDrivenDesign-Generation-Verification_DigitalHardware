#!/usr/bin/env python3
"""Deterministic static + dynamic microarchitectural audit & strategy report for SpecHDL CPUs."""
from __future__ import annotations

import argparse
import json
import os
import re
from pathlib import Path

from cocotb_tools.runner import VHDL, get_runner
from spec_riscv_test.contract import sources_for, validate_top

REPO_ROOT = Path(__file__).resolve().parents[2]


def _entity_port_block(text: str) -> str:
    m = re.search(r"(?i)\bport\s*\(", text)
    if not m:
        return ""
    start = m.end()
    depth = 1
    for i in range(start, len(text)):
        ch = text[i]
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
            if depth == 0:
                return text[start:i]
    return ""


def static_rtl_audit(cpu_dir: Path) -> dict:
    """Inspect VHDL sources for pipeline structure, forwarding mux placement, hazards, and comb div/rem."""
    src_dir = cpu_dir / "src"
    arch_path = cpu_dir / "architecture.json"
    blocks: list[str] = []
    if arch_path.is_file():
        arch = json.loads(arch_path.read_text(encoding="utf-8"))
        blocks = [b["name"] for b in arch.get("blocks", [])]

    vhdl_files = sorted(src_dir.glob("*.vhd"))
    file_names = [p.name for p in vhdl_files]
    comb_div_hits: list[dict] = []
    fwd_unit_file: str | None = None
    fwd_unit_ports = ""
    hazard_unit_file: str | None = None
    div_unit_file: str | None = None
    regfile_file: str | None = None
    regfile_has_bypass = False
    dedicated_pipe_reg_files: list[str] = []

    div_op_re = re.compile(r"(?i)(?:\s/\s|\brem\b|\bmod\b)")
    bypass_re = re.compile(r"(?i)\b(wb_forward\w*|bypass\w*|write_first\w*)\b")

    for vhd in vhdl_files:
        raw = vhd.read_text(encoding="utf-8", errors="replace")
        low_name = vhd.name.lower()
        if "forward" in low_name:
            fwd_unit_file = vhd.name
            fwd_unit_ports = _entity_port_block(raw)
        if "hazard" in low_name:
            hazard_unit_file = vhd.name
        if "div" in low_name:
            div_unit_file = vhd.name
        if "reg" in low_name and "file" in low_name:
            regfile_file = vhd.name
            # Check for internal WB->ID bypass (either named signal or comparing write_addr with rs1/rs2)
            code_only = "\n".join(ln.split("--", 1)[0] for ln in raw.splitlines())
            if bypass_re.search(code_only) or re.search(
                r"(?is)\b(we|reg_write|wr_en|wb_we)\s*=\s*'1'.*?(rd|wr_addr|waddr)\s*=\s*(rs1|raddr1|ra1)",
                code_only,
            ):
                regfile_has_bypass = True
        if re.search(r"(?i)(if_id|id_ex|ex_mem|mem_wb)", low_name):
            dedicated_pipe_reg_files.append(vhd.name)

        for lineno, line in enumerate(raw.splitlines(), 1):
            code = line.split("--", 1)[0]
            if not code.strip():
                continue
            if div_op_re.search(code):
                comb_div_hits.append({"file": vhd.name, "line": lineno, "code": code.strip()})

    # Classify forwarding mux placement statically
    fwd_mux_placement = "none"
    wb_id_placement = "none"
    if fwd_unit_file:
        has_32b_out = bool(re.search(r"(?i):\s*out\s+std_logic_vector\s*\(\s*31\s+downto\s+0\s*\)", fwd_unit_ports))
        has_id_out = bool(re.search(r"(?i)\bid_\w+\s*:\s*out\s+std_logic_vector\s*\(\s*31\s+downto\s+0\s*\)", fwd_unit_ports))
        has_wb_sel = bool(re.search(r"(?i)\bwb_bypass\w*\s*:\s*out\s+std_logic\b", fwd_unit_ports))
        if has_32b_out and has_id_out:
            fwd_mux_placement = f"unified_id_ex_mux_in_{fwd_unit_file}"
            wb_id_placement = f"unified_in_{fwd_unit_file}"
        elif has_32b_out:
            fwd_mux_placement = f"ex_data_mux_in_{fwd_unit_file}"
        else:
            fwd_mux_placement = f"select_signals_in_{fwd_unit_file}_muxes_in_cpu.vhd"
        if has_wb_sel:
            wb_id_placement = f"select_in_{fwd_unit_file}_mux_in_cpu.vhd"
    if wb_id_placement == "none" and regfile_has_bypass and regfile_file:
        wb_id_placement = f"internal_in_{regfile_file}"

    pipe_reg_placement = (
        f"dedicated_entities ({', '.join(dedicated_pipe_reg_files)})"
        if len(dedicated_pipe_reg_files) >= 3
        else "inline_in_cpu.vhd"
    )

    return {
        "blocks": blocks,
        "num_blocks": len(blocks),
        "vhdl_files": file_names,
        "comb_div_rem_operators": comb_div_hits,
        "has_comb_div_rem": bool(comb_div_hits),
        "forwarding_unit_file": fwd_unit_file,
        "forwarding_mux_placement": fwd_mux_placement,
        "wb_id_bypass_placement": wb_id_placement,
        "hazard_unit_file": hazard_unit_file,
        "div_unit_file": div_unit_file,
        "regfile_file": regfile_file,
        "regfile_has_internal_bypass": regfile_has_bypass,
        "dedicated_pipe_reg_files": dedicated_pipe_reg_files,
        "pipeline_reg_placement": pipe_reg_placement,
    }


def interpret_dynamic(dyn: dict[str, dict]) -> dict:
    """Derive exact cycle-level microarchitectural metrics from the 11 Cocotb probes."""
    c_indep = dyn["indep_16"]["cycles"]
    c_ex_rs1 = dyn["fwd_ex_rs1_16"]["cycles"]
    c_ex_rs2 = dyn["fwd_ex_rs2_16"]["cycles"]
    c_mem_prio = dyn["fwd_mem_wb_prio_8"]["cycles"]
    c_wb_id = dyn["bypass_wb_id_8"]["cycles"]
    c_store = dyn["fwd_store_data"]["cycles"]
    c_lu = dyn["load_use_8"]["cycles"]
    c_br = dyn["branch_flush_8"]["cycles"]
    c_jal = dyn["jal_flush_8"]["cycles"]
    c_mul = dyn["mul_4"]["cycles"]
    c_div = dyn["div_rem_4"]["cycles"]

    # Executed instruction counts up to committing SW tohost:
    # indep_16=19, fwd_ex_rs1_16=20, fwd_ex_rs2_16=20, fwd_mem_wb_prio_8=27,
    # bypass_wb_id_8=35, fwd_store_data=3, load_use_8=19, branch_flush_8=20,
    # jal_flush_8=20, mul_4=9 (3 addi + 4 mul + lui + sw), div_rem_4=13
    fill_overhead = c_indep - 19
    ex_rs1_extra = (c_ex_rs1 - c_indep) - 1
    ex_rs2_extra = (c_ex_rs2 - c_indep) - 1
    mem_prio_extra = (c_mem_prio - c_indep) - 8
    wb_id_extra = (c_wb_id - c_indep) - 16
    store_extra = c_store - (3 + fill_overhead)
    lu_stalls_per_hazard = round((c_lu - c_indep) / 8.0, 2)
    br_flush_penalty = round(((c_br - c_indep) - 1) / 8.0, 2)
    jal_flush_penalty = round(((c_jal - c_indep) - 1) / 8.0, 2)
    mul_cycles_per_op = round(1.0 + ((c_mul - (9 + fill_overhead)) / 4.0), 2)
    div_cycles_per_op = round(1.0 + (((c_div - c_indep) + 6) / 4.0), 2)

    return {
        "all_correct": all(v.get("correct") for v in dyn.values()),
        "pipeline_fill_cycles_to_mem": fill_overhead,
        "steady_state_indep_cycles": c_indep,
        "steady_state_indep_stalls": dyn["indep_16"]["stalls"],
        "ex_mem_to_ex_rs1_forwarding": ex_rs1_extra == 0 and dyn["fwd_ex_rs1_16"]["correct"],
        "ex_mem_to_ex_rs1_extra_cycles_over_16": ex_rs1_extra,
        "ex_mem_to_ex_rs2_forwarding": ex_rs2_extra == 0 and dyn["fwd_ex_rs2_16"]["correct"],
        "ex_mem_to_ex_rs2_extra_cycles_over_16": ex_rs2_extra,
        "mem_wb_to_ex_and_priority_ok": mem_prio_extra == 0 and dyn["fwd_mem_wb_prio_8"]["correct"],
        "mem_wb_prio_extra_cycles_over_8": mem_prio_extra,
        "wb_to_id_bypass": wb_id_extra == 0 and dyn["bypass_wb_id_8"]["correct"],
        "wb_to_id_extra_cycles_over_8": wb_id_extra,
        "store_data_forwarding": store_extra == 0 and dyn["fwd_store_data"]["correct"],
        "store_data_extra_cycles": store_extra,
        "load_use_stalls_per_hazard": lu_stalls_per_hazard,
        "branch_flush_penalty_cycles": br_flush_penalty,
        "jal_flush_penalty_cycles": jal_flush_penalty,
        "speculative_store_suppressed": (
            not dyn["branch_flush_8"]["sentinel_written"]
            and not dyn["jal_flush_8"]["sentinel_written"]
        ),
        "mul_cycles_per_op": mul_cycles_per_op,
        "div_rem_cycles_per_op": div_cycles_per_op,
        "is_multicycle_iterative_div": div_cycles_per_op >= 8.0,
    }


def classify_strategies(static_res: dict, dyn: dict) -> dict:
    """Synthesize human-readable + structured microarchitectural strategy classification."""
    fill = dyn["pipeline_fill_cycles_to_mem"]
    if fill == 0 and dyn["load_use_stalls_per_hazard"] == 0 and dyn["branch_flush_penalty_cycles"] == 0:
        arch = "Monociclo (CPI nominal = 1,0; sem estágios de pipeline)"
        pipe_regs = "Nenhum (combinacional até borda de escrita)"
    elif fill == 3 and dyn["steady_state_indep_stalls"] == 0:
        arch = "Pipeline clássico de 5 estágios (IF/ID/EX/MEM/WB, fill=3 ciclos até MEM, CPI nominal = 1,0)"
        pipe_regs = (
            f"Entidades dedicadas ({', '.join(static_res['dedicated_pipe_reg_files'])})"
            if len(static_res["dedicated_pipe_reg_files"]) >= 3
            else "Registradores declarados inline em cpu.vhd"
        )
    else:
        arch = f"Pipeline/Multiciclo customizado (fill={fill} ciclos, stalls indep={dyn['steady_state_indep_stalls']})"
        pipe_regs = static_res["pipeline_reg_placement"]

    if fill == 0:
        fwd_ex = "Não aplicável (monociclo)"
        wb_id = "Não aplicável (monociclo)"
        load_use = "Não aplicável (monociclo)"
        branch_strat = "Resolvido no próprio ciclo (0 bolhas)"
        jal_strat = "Resolvido no próprio ciclo (0 bolhas)"
    else:
        all_ex_fwd = (
            dyn["ex_mem_to_ex_rs1_forwarding"]
            and dyn["ex_mem_to_ex_rs2_forwarding"]
            and dyn["mem_wb_to_ex_and_priority_ok"]
            and dyn["store_data_forwarding"]
        )
        place_map = {
            f"unified_id_ex_mux_in_{static_res['forwarding_unit_file']}":
                f"Muxes de dados ID+EX unificados dentro de `{static_res['forwarding_unit_file']}`",
            f"ex_data_mux_in_{static_res['forwarding_unit_file']}":
                f"Muxes de dados EX integrados dentro de `{static_res['forwarding_unit_file']}`",
            f"select_signals_in_{static_res['forwarding_unit_file']}_muxes_in_cpu.vhd":
                f"Estilo Patterson & Hennessy: seletores em `{static_res['forwarding_unit_file']}` + muxes 32b em `cpu.vhd`",
        }
        place_txt = place_map.get(static_res["forwarding_mux_placement"], static_res["forwarding_mux_placement"])
        fwd_ex = (
            f"Completo (0 stalls em EX/MEM→EX rs1/rs2, MEM/WB→EX com prioridade EX/MEM>MEM/WB e Store-data) · {place_txt}"
            if all_ex_fwd
            else "Parcial ou com stalls em RAW"
        )

        wb_map = {
            f"internal_in_{static_res['regfile_file']}":
                f"Bypass interno write-first em `{static_res['regfile_file']}`",
            f"unified_in_{static_res['forwarding_unit_file']}":
                f"Bypass externo no bloco unificado `{static_res['forwarding_unit_file']}`",
            f"select_in_{static_res['forwarding_unit_file']}_mux_in_cpu.vhd":
                f"Sinal de bypass em `{static_res['forwarding_unit_file']}` + mux em `cpu.vhd`",
        }
        wb_place = wb_map.get(static_res["wb_id_bypass_placement"], static_res["wb_id_bypass_placement"])
        wb_id = f"Ativo (0 stalls) · {wb_place}" if dyn["wb_to_id_bypass"] else f"Sem bypass (+{dyn['wb_to_id_extra_cycles_over_8']} ciclos/8)"

        haz_file = static_res["hazard_unit_file"] or "cpu.vhd"
        load_use = f"Stall de {dyn['load_use_stalls_per_hazard']:.1f} ciclo/hazard (`{haz_file}`)"

        br_pen = dyn["branch_flush_penalty_cycles"]
        br_stage = "EX (predict-not-taken, flush IF/ID+ID/EX)" if br_pen == 2.0 else (
            "ID (flush IF/ID)" if br_pen == 1.0 else f"penalidade {br_pen} ciclos"
        )
        branch_strat = (
            f"Resolvido em {br_stage}; store especulativo "
            + ("bloqueado" if dyn["speculative_store_suppressed"] else "VAZOU (FALHA!)")
        )

        jal_pen = dyn["jal_flush_penalty_cycles"]
        jal_strat = (
            "Resolvido em EX (2 bolhas)" if jal_pen == 2.0 else (
                "Resolvido em ID (1 bolha)" if jal_pen == 1.0 else f"{jal_pen} ciclos"
            )
        )

    mul_lat = dyn["mul_cycles_per_op"]
    mul_strat = "1 ciclo em EX (combinacional/DSP)" if mul_lat == 1.0 else f"Multiciclo ({mul_lat:.1f} ciclos/op com stall)"

    div_lat = dyn["div_rem_cycles_per_op"]
    if dyn["is_multicycle_iterative_div"] and not static_res["has_comb_div_rem"]:
        div_file = static_res["div_unit_file"] or "cpu.vhd"
        div_strat = f"FSM iterativa multiciclo ({div_lat:.0f} ciclos/op, 0 `/` ou `rem` combinacionais, em `{div_file}`)"
    else:
        div_strat = f"Combinacional ({div_lat:.1f} ciclo/op, {len(static_res['comb_div_rem_operators'])} operadores `/` ou `rem`)"

    return {
        "microarquitetura": arch,
        "registradores_pipeline": pipe_regs,
        "forwarding_ex": fwd_ex,
        "bypass_wb_id": wb_id,
        "load_use_hazard": load_use,
        "branch_control_hazard": branch_strat,
        "jal_control_hazard": jal_strat,
        "multiplicacao": mul_strat,
        "divisao_resto": div_strat,
    }


def render_markdown_report(reports: list[dict]) -> str:
    lines = [
        "# Relatório Determinístico de Estratégias Microarquiteturais",
        "",
        "Gerado automaticamente por `benchmarks/pipeline_audit/audit_pipeline.py` combinando **11 microbenchmarks de ciclo em Cocotb** (pelas portas públicas de `entity cpu`) e **auditoria estática de RTL (`src/*.vhd`)**.",
        "",
        "## Quadro Comparativo de Estratégias",
        "",
        "| CPU | Blocos | Microarquitetura | Regs. Pipeline | Muxes Forwarding EX | Bypass WB→ID | Load-Use | Branch / JAL | MUL | DIV / REM |",
        "|---|---:|---|---|---|---|---|---|---|---|",
    ]
    for rep in reports:
        st = rep["static"]
        dy = rep["dynamic_summary"]
        s = rep["strategies"]
        fwd_short = "Monociclo" if dy["pipeline_fill_cycles_to_mem"] == 0 else (
            "Unificado ID+EX (`forwarding_unit`)" if "unified_id_ex" in st["forwarding_mux_placement"] else (
                "Muxes EX em `forwarding_unit`" if "ex_data_mux" in st["forwarding_mux_placement"] else
                "Seletores + muxes em `cpu.vhd`"
            )
        )
        wb_short = "Monociclo" if dy["pipeline_fill_cycles_to_mem"] == 0 else (
            f"Interno `{st['regfile_file']}`" if "internal_in_" in st["wb_id_bypass_placement"] else (
                f"Unificado `{st['forwarding_unit_file']}`" if "unified_in_" in st["wb_id_bypass_placement"] else
                "Mux em `cpu.vhd`"
            )
        )
        preg_short = "—" if dy["pipeline_fill_cycles_to_mem"] == 0 else (
            "4 entidades" if len(st["dedicated_pipe_reg_files"]) >= 3 else "Inline `cpu.vhd`"
        )
        br_short = "0 / 0" if dy["pipeline_fill_cycles_to_mem"] == 0 else (
            f"EX ({dy['branch_flush_penalty_cycles']:.0f}c) / "
            + ("ID (1c)" if dy["jal_flush_penalty_cycles"] == 1.0 else f"EX ({dy['jal_flush_penalty_cycles']:.0f}c)")
        )
        div_short = (
            f"Iterativo ({dy['div_rem_cycles_per_op']:.0f}c)"
            if dy["is_multicycle_iterative_div"] else f"Comb. ({dy['div_rem_cycles_per_op']:.0f}c)"
        )
        lines.append(
            f"| `{rep['cpu']}` | {st['num_blocks']} | "
            f"{'Monociclo' if dy['pipeline_fill_cycles_to_mem'] == 0 else 'Pipeline 5 est.'} | "
            f"{preg_short} | {fwd_short} | {wb_short} | "
            f"{dy['load_use_stalls_per_hazard']:.0f}c | {br_short} | "
            f"{dy['mul_cycles_per_op']:.0f}c | {div_short} |"
        )

    lines += ["", "## Detalhamento por CPU", ""]
    for rep in reports:
        st = rep["static"]
        dy = rep["dynamic_summary"]
        s = rep["strategies"]
        lines += [
            f"### `{rep['cpu']}` ({st['num_blocks']} blocos · microbenchmarks `{'OK' if dy['all_correct'] else 'FAIL'}`)",
            "",
            f"- **Microarquitetura:** {s['microarquitetura']}",
            f"- **Registradores de pipeline:** {s['registradores_pipeline']}",
            f"- **Forwarding EX:** {s['forwarding_ex']}",
            f"- **Bypass WB→ID:** {s['bypass_wb_id']}",
            f"- **Load-Use Hazard:** {s['load_use_hazard']}",
            f"- **Branch (BEQ):** {s['branch_control_hazard']}",
            f"- **Jump (JAL):** {s['jal_control_hazard']}",
            f"- **Multiplicação (MUL):** {s['multiplicacao']}",
            f"- **Divisão/Resto (DIV/REM):** {s['divisao_resto']}",
            f"- **Arquivos VHDL:** `{', '.join(st['vhdl_files'])}`",
            "",
        ]
    return "\n".join(lines)


def run_audit(cpu_dir: Path, out_dir: Path) -> dict:
    cpu_dir = cpu_dir.resolve()
    validate_top(cpu_dir)
    sources = sources_for(cpu_dir)

    static_res = static_rtl_audit(cpu_dir)
    work = out_dir / cpu_dir.name
    work.mkdir(parents=True, exist_ok=True)
    report_path = work / "dynamic_raw.json"

    runner = get_runner("ghdl")
    runner.build(
        sources=[VHDL(s) for s in sources],
        hdl_toplevel="cpu",
        build_dir=work / "build",
        always=True,
        build_args=["--std=08"],
        log_file=work / "compile.log",
    )
    env = dict(os.environ)
    pp = [str(REPO_ROOT), str(REPO_ROOT / "benchmarks" / "pipeline_audit")]
    if env.get("PYTHONPATH"):
        pp.append(env["PYTHONPATH"])
    env["PYTHONPATH"] = os.pathsep.join(pp)
    env["PIPE_AUDIT_REPORT"] = str(report_path)

    runner.test(
        hdl_toplevel="cpu",
        hdl_toplevel_lang="vhdl",
        test_module="tb_pipe_audit",
        build_dir=work / "build",
        test_args=["--std=08"],
        extra_env=env,
        log_file=work / "sim.log",
    )

    dyn_raw = json.loads(report_path.read_text(encoding="utf-8"))
    summary = interpret_dynamic(dyn_raw)
    strategies = classify_strategies(static_res, summary)
    full = {
        "cpu": cpu_dir.name,
        "cpu_dir": str(cpu_dir),
        "strategies": strategies,
        "static": static_res,
        "dynamic_summary": summary,
        "dynamic_raw": dyn_raw,
    }
    (work / "audit.json").write_text(json.dumps(full, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return full


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Static + dynamic cycle audit & strategy report for SpecHDL CPUs.")
    ap.add_argument("cpus", nargs="+", help="CPU directories to audit")
    ap.add_argument("--out", default=str(REPO_ROOT / "out" / "pipeline_audit"), help="Output directory")
    ap.add_argument("--markdown", default=None, help="Path for Markdown strategy report (default: <out>/relatorio_estrategias.md)")
    args = ap.parse_args(argv)

    out_dir = Path(args.out).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    all_reports = []
    for raw in args.cpus:
        p = Path(raw)
        if not p.is_absolute():
            p = REPO_ROOT / p
        all_reports.append(run_audit(p, out_dir))

    (out_dir / "comparativo.json").write_text(
        json.dumps(all_reports, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    md_path = Path(args.markdown).resolve() if args.markdown else (out_dir / "relatorio_estrategias.md")
    md_text = render_markdown_report(all_reports)
    md_path.write_text(md_text + "\n", encoding="utf-8")
    print(md_text)
    print(f"\nRelatorio Markdown salvo em: {md_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
