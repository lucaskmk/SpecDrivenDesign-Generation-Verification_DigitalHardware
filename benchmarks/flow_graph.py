#!/usr/bin/env python3
"""Generate publication-grade 5-Column State-Transition Flow Graphs from rvgen + Quartus + CoreMark.

Columns:
  1. Arquitetura & Contratos      (Planejamento, Contratos, Revisão Semântica)
  2. Construção & Portão Bloco    (Escrita VHDL, Testbench Cocotb, Simulação GHDL, Triagem, Reparos)
  3. Verificação ISA              (spec-riscv-test, ACT4)
  4. Síntese Física FPGA          (Quartus Prime Lite — Fmax, ALMs)
  5. Benchmark & Veredito         (CoreMark — CoreMark@Fmax, CoreMark/MHz, ciclos -> APROVADO)

Any run that failed or aborted gets a bold red `X` marker directly on the failing transition.
"""
from __future__ import annotations

import argparse
import glob
import html
import json
import math
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

REPO = Path(__file__).resolve().parent.parent
PRICES_PATH = REPO / "experimentos" / "precos-openrouter-2026-12.json"

BOX_W = 158
BOX_H = 70

NODES: dict[str, dict[str, Any]] = {
    # Lane 1: Arquitetura & Contratos
    "planejamento": {
        "title": "Planejamento",
        "sub": "Decomp. / Evolução",
        "x": 110, "y": 135,
        "fill": "#eff6ff", "stroke": "#2563eb", "title_col": "#1e3a8a",
    },
    "contratos": {
        "title": "Contratos",
        "sub": "Specs por Bloco",
        "x": 310, "y": 135,
        "fill": "#eff6ff", "stroke": "#2563eb", "title_col": "#1e3a8a",
    },
    "revisao_semantica": {
        "title": "Revisão Semântica",
        "sub": "Consistência",
        "x": 310, "y": 315,
        "fill": "#fffbeb", "stroke": "#d97706", "title_col": "#92400e",
    },
    # Lane 2: Construção & Portão de Componente
    "escrita_vhdl": {
        "title": "Escrita VHDL",
        "sub": "Geração RTL",
        "x": 510, "y": 135,
        "fill": "#eff6ff", "stroke": "#2563eb", "title_col": "#1e3a8a",
    },
    "expansao_tb": {
        "title": "Testbench Cocotb",
        "sub": "Smoke + Expansão",
        "x": 710, "y": 135,
        "fill": "#fffbeb", "stroke": "#d97706", "title_col": "#92400e",
    },
    "sim_cocotb": {
        "title": "Simulação GHDL",
        "sub": "Portão Componente",
        "x": 710, "y": 315,
        "fill": "#ecfeff", "stroke": "#0891b2", "title_col": "#155e75",
    },
    "triagem": {
        "title": "Triagem / Diag.",
        "sub": "Causa Raiz",
        "x": 510, "y": 315,
        "fill": "#fef2f2", "stroke": "#dc2626", "title_col": "#991b1b",
    },
    "corrigir_tb": {
        "title": "Corrigir Testbench",
        "sub": "Ajuste Cocotb",
        "x": 610, "y": 452,
        "fill": "#fffbeb", "stroke": "#d97706", "title_col": "#92400e",
    },
    "corrigir_vhdl": {
        "title": "Corrigir VHDL",
        "sub": "Reparo RTL",
        "x": 410, "y": 452,
        "fill": "#fef2f2", "stroke": "#dc2626", "title_col": "#991b1b",
    },
    # Lane 3: Verificação ISA
    "juiz_oficial": {
        "title": "spec-riscv-test",
        "sub": "Juiz I+M",
        "x": 928, "y": 135,
        "fill": "#f0fdf4", "stroke": "#16a34a", "title_col": "#14532d",
    },
    "act4": {
        "title": "ACT4 (ISA)",
        "sub": "riscv-arch-test",
        "x": 1126, "y": 135,
        "fill": "#f0fdf4", "stroke": "#16a34a", "title_col": "#14532d",
    },
    "reprovado": {
        "title": "FALHA / PAROU",
        "sub": "Não Concluiu",
        "x": 1027, "y": 452,
        "fill": "#fee2e2", "stroke": "#b91c1c", "title_col": "#7f1d1d",
    },
    # Lane 4: Síntese Física FPGA (Quartus) — coluna própria após ACT4
    "quartus": {
        "title": "Quartus FPGA",
        "sub": "Cyclone V Fit/STA",
        "x": 1330, "y": 135,
        "fill": "#f5f3ff", "stroke": "#7c3aed", "title_col": "#4c1d95",
    },
    # Lane 5: Benchmark (CoreMark) & Veredito — coluna própria após Quartus
    "benchmark": {
        "title": "CoreMark",
        "sub": "Benchmark C",
        "x": 1534, "y": 135,
        "fill": "#eef2ff", "stroke": "#4f46e5", "title_col": "#312e81",
    },
    "aprovado": {
        "title": "APROVADO",
        "sub": "Certificação Total",
        "x": 1534, "y": 335,
        "fill": "#dcfce7", "stroke": "#15803d", "title_col": "#14532d",
    },
}

REPAIR_NODES = {"triagem", "corrigir_vhdl", "reprovado"}


def _edge_color(u: str, v: str) -> str:
    if v in REPAIR_NODES or u == "corrigir_vhdl":
        return "#dc2626"
    if (u, v) in {
        ("triagem", "corrigir_tb"), ("corrigir_tb", "sim_cocotb"),
        ("contratos", "revisao_semantica"), ("revisao_semantica", "contratos"),
        ("sim_cocotb", "expansao_tb"), ("expansao_tb", "sim_cocotb"),
        ("sim_cocotb", "revisao_semantica"),
    }:
        return "#d97706"
    if v == "aprovado":
        return "#15803d"
    if v == "quartus":
        return "#7c3aed"
    if v == "benchmark":
        return "#4f46e5"
    return "#1d4ed8"


def _load_prices() -> dict[str, dict[str, float]]:
    if PRICES_PATH.is_file():
        return json.loads(PRICES_PATH.read_text(encoding="utf-8")).get("models", {})
    return {}


def _load_external_quartus() -> dict[str, dict[str, Any]]:
    """Load all Quartus synthesis results from out/quartus*/comparativo.json keyed by CPU dir name."""
    by_cpu: dict[str, dict[str, Any]] = {}
    for p in sorted(glob.glob(str(REPO / "out" / "quartus*" / "comparativo.json"))):
        try:
            for item in json.loads(Path(p).read_text(encoding="utf-8")):
                nm = item.get("name")
                if nm:
                    by_cpu[nm] = item
        except (OSError, json.JSONDecodeError):
            continue
    return by_cpu


def _load_external_coremark() -> dict[str, dict[str, Any]]:
    """Load CoreMark reports from out/coremark/**/report.json keyed by CPU dir name.

    If a CPU has both rv32imb and rv32imcb runs (Etapa 5), prefer the richer rv32imcb ELF.
    """
    by_cpu: dict[str, dict[str, Any]] = {}
    for p in sorted(glob.glob(str(REPO / "out" / "coremark" / "**" / "report.json"), recursive=True)):
        try:
            d = json.loads(Path(p).read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        cpu_name = Path(str(d.get("cpu") or "")).name
        if not cpu_name:
            continue
        prev = by_cpu.get(cpu_name)
        elf_name = Path(str(d.get("elf") or "")).name
        # Prefer imcb over imb if both exist for the same CPU
        if prev is None or ("imcb" in elf_name and "imcb" not in Path(str(prev.get("elf") or "")).name):
            by_cpu[cpu_name] = d
    return by_cpu


def _latest_session(exp_dir: Path) -> Path:
    if (exp_dir / "sessao.jsonl").is_file():
        return exp_dir
    sessoes = sorted((exp_dir / ".rvgen").glob("sessao-*"))
    if not sessoes:
        raise FileNotFoundError(f"Nenhuma sessao encontrada em {exp_dir}")
    return sessoes[-1]


def extract_flow(exp_dirs: list[Path], *, title: str | None = None) -> dict[str, Any]:
    prices = _load_prices()
    ext_quartus = _load_external_quartus()
    ext_coremark = _load_external_coremark()

    transitions: Counter[tuple[str, str]] = Counter()
    visits: Counter[str] = Counter()
    llm_calls: Counter[str] = Counter()
    stage_cost: defaultdict[str, float] = defaultdict(float)
    stage_sec: defaultdict[str, float] = defaultdict(float)
    failed_edges: set[tuple[str, str]] = set()
    meta_runs: list[dict[str, Any]] = []

    quartus_info_single: dict[str, Any] | None = None
    coremark_info_single: dict[str, Any] | None = None

    for exp_dir in exp_dirs:
        sess = _latest_session(exp_dir)
        events = [
            json.loads(ln)
            for ln in (sess / "sessao.jsonl").read_text(encoding="utf-8").splitlines()
            if ln.strip()
        ]
        res_path = sess / "resultado.json"
        res = json.loads(res_path.read_text(encoding="utf-8")) if res_path.is_file() else {}
        ini = next((e for e in events if e.get("evento") == "inicio"), {})
        veredito = str(res.get("veredito") or "abortado")
        roteamento = ini.get("roteamento_modelos") or {}
        model_label = str(res.get("modelo") or ini.get("modelo") or "?")
        if roteamento:
            rtl_m = roteamento.get("rtl")
            if rtl_m and rtl_m != model_label:
                model_label = f"{model_label} + RTL:{rtl_m}"

        act_placar = (res.get("act") or {}).get("placar") or ""
        act_blind = (res.get("act") or {}).get("placar_blind") or ""
        act_final_p = sess / "spec-riscv-act" / "act4-final" / "report.json"
        if act_final_p.is_file() and veredito != "aprovado":
            af = json.loads(act_final_p.read_text(encoding="utf-8"))
            act_placar = f"{af.get('passed', 0)}/{af.get('executed', 0)} casos"

        q_data = ext_quartus.get(exp_dir.name)
        cm_data = ext_coremark.get(exp_dir.name)
        if len(exp_dirs) == 1:
            quartus_info_single = q_data
            coremark_info_single = cm_data

        # Effective verdict incorporates Quartus failure if external Quartus failed on this CPU
        quartus_failed = bool(q_data is not None and not q_data.get("compiles"))
        veredito_efetivo = "reprovado_quartus" if (veredito == "aprovado" and quartus_failed) else veredito

        meta_runs.append({
            "name": exp_dir.name,
            "model": model_label,
            "veredito": veredito_efetivo,
            "placar": res.get("placar") or "",
            "act": act_placar,
            "act_blind": act_blind,
            "quartus": q_data,
            "coremark": cm_data,
        })

        in_baseline = False
        seq: list[str] = []

        for ev in events:
            t = ev.get("evento")
            if t == "etapa" and ev.get("etapa") == "linha_de_base":
                in_baseline = ev.get("acao") == "inicio"
                continue
            if in_baseline:
                continue

            st: str | None = None
            if t == "llm":
                f = str(ev.get("fase") or "")
                if f in ("decomposicao", "plano_evolucao", "instrucoes"):
                    st = "planejamento"
                elif f in ("especificacao_componente", "evolucao_especificacao", "revisao_especificacao"):
                    st = "contratos"
                elif f == "revisao_semantica_especificacao":
                    st = "revisao_semantica"
                elif f == "escrita":
                    st = "escrita_vhdl"
                elif f in ("testbench", "orquestracao_expansao_testbench", "caso_publico_isolado", "regressao"):
                    st = "expansao_tb"
                elif f in (
                    "triagem_componente", "revisao_convergencia_componente",
                    "diagnostico_interno_componente", "escolha",
                ):
                    st = "triagem"
                elif f == "correcao_testbench":
                    st = "corrigir_tb"
                elif f == "correcao":
                    st = "corrigir_vhdl"
                if st:
                    llm_calls[st] += 1
                    m = str(ev.get("modelo") or "")
                    pr = prices.get(m)
                    if pr:
                        ti = int(ev.get("tokens_entrada") or 0)
                        to = int(ev.get("tokens_saida") or 0)
                        stage_cost[st] += (
                            ti * pr["prompt_per_token_usd"] + to * pr["completion_per_token_usd"]
                        )
                    stage_sec[st] += float(ev.get("segundos") or 0.0)
            elif t == "teste_componente":
                st = "sim_cocotb"
                stage_sec[st] += float(ev.get("segundos") or 0.0)
            elif t == "spec-riscv-test":
                st = "juiz_oficial"
                stage_sec[st] += float(ev.get("segundos") or 0.0)
            elif t == "spec-riscv-act":
                st = "act4"
                stage_sec[st] += float(ev.get("segundos") or 0.0)
            elif t == "quartus":
                st = "quartus"
                stage_sec[st] += float(ev.get("segundos") or 0.0)
            elif t == "fim":
                # Defer terminal "aprovado" until after Quartus & CoreMark columns if present
                if not ev.get("objetivo_atingido"):
                    st = "reprovado"
                elif q_data is None and cm_data is None:
                    st = "aprovado"

            if st:
                visits[st] += 1
                if not seq or seq[-1] != st:
                    if seq:
                        transitions[(seq[-1], st)] += 1
                        if st == "reprovado":
                            failed_edges.add((seq[-1], "reprovado"))
                    seq.append(st)

        # Stitch post-ACT4 Quartus & CoreMark columns cleanly into the transition chain
        if veredito == "aprovado" and (q_data is not None or cm_data is not None):
            anchor = "act4" if visits.get("act4", 0) > 0 else "juiz_oficial"
            if q_data is not None:
                if visits.get("quartus", 0) == 0:
                    visits["quartus"] += 1
                if (anchor, "quartus") not in transitions:
                    transitions[(anchor, "quartus")] += 1
                if q_data.get("compiles"):
                    anchor = "quartus"
                    if cm_data is not None:
                        visits["benchmark"] += 1
                        transitions[("quartus", "benchmark")] += 1
                        if cm_data.get("status") == "passed":
                            visits["aprovado"] += 1
                            transitions[("benchmark", "aprovado")] += 1
                        else:
                            visits["reprovado"] += 1
                            transitions[("benchmark", "reprovado")] += 1
                            failed_edges.add(("benchmark", "reprovado"))
                    else:
                        visits["aprovado"] += 1
                        transitions[("quartus", "aprovado")] += 1
                else:
                    # Quartus Fitter FAILED! Mark Quartus -> FALHA / PAROU with red X!
                    visits["reprovado"] += 1
                    transitions[("quartus", "reprovado")] += 1
                    failed_edges.add(("quartus", "reprovado"))
                    # Still show CoreMark box (with its cycle count) if it ran functionally
                    if cm_data is not None:
                        visits["benchmark"] += 1
            elif cm_data is not None:
                visits["benchmark"] += 1
                transitions[(anchor, "benchmark")] += 1
                visits["aprovado"] += 1
                transitions[("benchmark", "aprovado")] += 1

        # Runs that failed or aborted before reaching aprovado
        if veredito_efetivo != "aprovado" and not any(v == "reprovado" for (_, v) in failed_edges):
            last_stage = next((s for s in reversed(seq) if s not in {"aprovado", "reprovado"}), None)
            if last_stage is None:
                last_stage = "planejamento"
                visits[last_stage] += 1
            if (last_stage, "reprovado") not in transitions:
                transitions[(last_stage, "reprovado")] += 1
                visits["reprovado"] += 1
            failed_edges.add((last_stage, "reprovado"))

    total_cost = sum(stage_cost.values())
    total_trans = sum(transitions.values())
    verdict_badge = "APROVADO"
    badge_bg, badge_fg, badge_bd = "#dcfce7", "#14532d", "#16a34a"

    # Build rich metrics for Quartus & Benchmark boxes
    quartus_sub = "Cyclone V Fit/STA"
    quartus_metric = "0 visitas"
    quartus_failed_box = False
    if quartus_info_single is not None:
        if quartus_info_single.get("compiles"):
            fmax = (quartus_info_single.get("timing") or {}).get("fmax_mhz")
            alms = (quartus_info_single.get("fit") or {}).get("logic_alms_used")
            quartus_sub = f"Fmax: {fmax:.2f} MHz" if fmax else "Fit OK"
            quartus_metric = f"{alms:,} ALMs".replace(",", ".") if alms else "OK"
        else:
            quartus_failed_box = True
            errs = quartus_info_single.get("errors") or []
            eid = errs[0].get("id") if errs else "fit"
            quartus_sub = f"FALHOU ({errs[0].get('etapa', 'Fit')})" if errs else "FALHOU"
            quartus_metric = f"Erro {eid}"
    elif visits.get("quartus", 0) > 0:
        quartus_metric = f"{visits['quartus']}× exec."

    bench_sub = "Benchmark C"
    bench_metric = "0 visitas"
    cm_at_fmax_str = ""
    if coremark_info_single is not None:
        cm_mhz = coremark_info_single.get("coremark_per_mhz")
        cyc = coremark_info_single.get("elapsed_cycles")
        fmax = ((quartus_info_single or {}).get("timing") or {}).get("fmax_mhz")
        if cm_mhz is not None and fmax is not None:
            cm_fmax = cm_mhz * fmax
            cm_at_fmax_str = f"{cm_fmax:.2f} CM@Fmax"
            bench_sub = f"{cm_mhz:.2f}/MHz · {cyc // 1000}k cyc" if cyc else f"{cm_mhz:.2f}/MHz"
            bench_metric = f"{cm_fmax:.2f} CM@Fmax"
        elif cm_mhz is not None:
            bench_sub = f"{cyc // 1000}k ciclos (5/5)" if cyc else "5/5 CRCs"
            bench_metric = f"{cm_mhz:.2f} CM/MHz"
            cm_at_fmax_str = f"{cm_mhz:.2f} CM/MHz"

    if len(meta_runs) == 1:
        mr = meta_runs[0]
        header_line1 = f"{mr['model']}  ·  {mr['name']}"
        pieces = []
        if mr["placar"]:
            pieces.append(f"spec-riscv-test: {mr['placar']}")
        if mr["act"]:
            if mr["act_blind"] and mr["act_blind"] != mr["act"]:
                pieces.append(f"ACT4: {mr['act_blind']} → {mr['act']}")
            else:
                pieces.append(f"ACT4: {mr['act']}")
        if quartus_info_single and quartus_info_single.get("compiles"):
            fmax = (quartus_info_single.get("timing") or {}).get("fmax_mhz")
            if fmax:
                pieces.append(f"Fmax: {fmax:.2f} MHz")
        if cm_at_fmax_str:
            pieces.append(f"CoreMark: {cm_at_fmax_str}")
        pieces.append(f"${total_cost:.2f}")
        pieces.append(f"{total_trans} trans.")
        pieces.append(f"Reparo VHDL: {visits.get('corrigir_vhdl', 0)}×")
        header_line2 = "  ·  ".join(pieces)

        v_low = mr["veredito"].lower()
        if v_low == "aprovado":
            verdict_badge = "APROVADO"
            badge_bg, badge_fg, badge_bd = "#dcfce7", "#14532d", "#16a34a"
        elif v_low == "reprovado_quartus":
            verdict_badge = "FALHA QUARTUS"
            badge_bg, badge_fg, badge_bd = "#fee2e2", "#7f1d1d", "#dc2626"
        elif v_low == "reprovado_act":
            verdict_badge = "REPROVADO ACT4"
            badge_bg, badge_fg, badge_bd = "#fee2e2", "#7f1d1d", "#dc2626"
        elif v_low == "reprovado":
            verdict_badge = "REPROVADO"
            badge_bg, badge_fg, badge_bd = "#fee2e2", "#7f1d1d", "#dc2626"
        else:
            verdict_badge = "ABORTADO"
            badge_bg, badge_fg, badge_bd = "#fef2f2", "#991b1b", "#dc2626"
    else:
        n_ok = sum(1 for m in meta_runs if m["veredito"] == "aprovado")
        header_line1 = title or f"Agregado ({len(meta_runs)} execuções)"
        header_line2 = (
            f"Aprovados: {n_ok}/{len(meta_runs)}  ·  Custo total: ${total_cost:.2f}  ·  "
            f"{total_trans} transições  ·  Reparo VHDL: {visits.get('corrigir_vhdl', 0)}×  ·  "
            f"Reparo TB: {visits.get('corrigir_tb', 0)}×"
        )
        verdict_badge = f"{n_ok}/{len(meta_runs)} OK"
        if n_ok < len(meta_runs):
            badge_bg, badge_fg, badge_bd = "#fef3c7", "#92400e", "#d97706"

    return {
        "line1": header_line1,
        "line2": header_line2,
        "badge": verdict_badge,
        "badge_bg": badge_bg,
        "badge_fg": badge_fg,
        "badge_bd": badge_bd,
        "transitions": transitions,
        "failed_edges": failed_edges,
        "visits": visits,
        "llm_calls": llm_calls,
        "stage_cost": stage_cost,
        "stage_sec": stage_sec,
        "total_cost": total_cost,
        "total_trans": total_trans,
        "quartus_sub": quartus_sub,
        "quartus_metric": quartus_metric,
        "quartus_failed_box": quartus_failed_box,
        "bench_sub": bench_sub,
        "bench_metric": bench_metric,
        "runs": meta_runs,
    }


def _box_edge_point(x1: float, y1: float, x2: float, y2: float,
                    hw: float = BOX_W / 2 + 4, hh: float = BOX_H / 2 + 4) -> tuple[float, float]:
    dx, dy = x2 - x1, y2 - y1
    if abs(dx) < 1e-6 and abs(dy) < 1e-6:
        return x1, y1
    tx = hw / abs(dx) if abs(dx) > 1e-6 else 1e9
    ty = hh / abs(dy) if abs(dy) > 1e-6 else 1e9
    t = min(tx, ty)
    return x1 + dx * t, y1 + dy * t


def _cubic_point(p0, p1, p2, p3, t: float) -> tuple[float, float]:
    mt = 1.0 - t
    x = mt**3 * p0[0] + 3 * mt**2 * t * p1[0] + 3 * mt * t**2 * p2[0] + t**3 * p3[0]
    y = mt**3 * p0[1] + 3 * mt**2 * t * p1[1] + 3 * mt * t**2 * p2[1] + t**3 * p3[1]
    return x, y


def _render_panel(flow: dict[str, Any], y_offset: float, max_count_global: int) -> list[str]:
    out: list[str] = []
    trans: Counter[tuple[str, str]] = flow["transitions"]
    failed_edges: set[tuple[str, str]] = flow["failed_edges"]
    visits: Counter[str] = flow["visits"]
    stage_cost = flow["stage_cost"]
    llm_calls = flow["llm_calls"]

    card_w = 1616
    out.append(
        f'<g transform="translate(0, {y_offset:.1f})">'
        f'<rect x="16" y="10" width="{card_w}" height="528" rx="14" fill="#ffffff" '
        f'stroke="#cbd5e1" stroke-width="1.2" filter="url(#shadow)"/>'
    )

    # Two-line Header Bar (zero overlap!)
    badge_txt = flow["badge"]
    bw = max(100, 24 + len(badge_txt) * 8)
    bx = 16 + card_w - 18 - bw
    out.append(
        f'<rect x="16" y="10" width="{card_w}" height="64" rx="14" fill="#f8fafc"/>'
        f'<rect x="16" y="58" width="{card_w}" height="16" fill="#f8fafc"/>'
        f'<line x1="16" y1="74" x2="{16 + card_w}" y2="74" stroke="#e2e8f0" stroke-width="1"/>'
        f'<text x="34" y="36" font-family="Inter,DejaVu Sans,Arial,sans-serif" font-size="14.5" '
        f'font-weight="700" fill="#0f172a">{html.escape(flow["line1"])}</text>'
        f'<text x="34" y="59" font-family="Inter,DejaVu Sans,Arial,sans-serif" font-size="11.8" '
        f'fill="#475569">{html.escape(flow["line2"])}</text>'
        f'<rect x="{bx}" y="20" width="{bw}" height="26" rx="13" '
        f'fill="{flow["badge_bg"]}" stroke="{flow["badge_bd"]}" stroke-width="1.4"/>'
        f'<text x="{bx + bw / 2:.1f}" y="37" text-anchor="middle" '
        f'font-family="Inter,DejaVu Sans,Arial,sans-serif" font-size="11" '
        f'font-weight="800" fill="{flow["badge_fg"]}">{html.escape(badge_txt)}</text>'
    )

    # 5 Distinct Stage Columns
    lanes = [
        (28, 396, "1. ARQUITETURA & CONTRATOS"),
        (408, 826, "2. CONSTRUÇÃO & PORTÃO COMPONENTE"),
        (838, 1218, "3. VERIFICAÇÃO ISA"),
        (1230, 1428, "4. SÍNTESE FPGA"),
        (1440, 1622, "5. BENCHMARK"),
    ]
    for lx1, lx2, lname in lanes:
        out.append(
            f'<rect x="{lx1}" y="84" width="{lx2 - lx1}" height="440" rx="10" '
            f'fill="#fafbfd" stroke="#e2e8f0" stroke-width="1" stroke-dasharray="4 4"/>'
            f'<text x="{(lx1 + lx2) / 2:.1f}" y="100" text-anchor="middle" '
            f'font-family="Inter,DejaVu Sans,Arial,sans-serif" font-size="9.8" '
            f'font-weight="700" letter-spacing="0.7" fill="#64748b">{html.escape(lname)}</text>'
        )

    edge_labels: list[str] = []
    drawn = sorted(trans.items(), key=lambda kv: kv[1])
    for (u, v), count in drawn:
        if u not in NODES or v not in NODES:
            continue
        nu, nv = NODES[u], NODES[v]
        x1, y1 = nu["x"], nu["y"] + 24
        x2, y2 = nv["x"], nv["y"] + 24
        is_failed = (u, v) in failed_edges
        color = "#b91c1c" if is_failed else _edge_color(u, v)

        scale = math.sqrt(count) / max(1.0, math.sqrt(max_count_global))
        width = max(3.2, 1.6 + 10.5 * scale) if is_failed else (1.6 + 10.5 * scale)

        dx, dy = x2 - x1, y2 - y1
        dist = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / dist, dx / dist

        has_reverse = (v, u) in trans
        if has_reverse:
            bend = 34.0
        elif abs(x2 - x1) > 250 and abs(y2 - y1) < 20:
            bend = -70.0
        elif abs(x2 - x1) > 250 and abs(y2 - y1) > 100:
            bend = 55.0
        else:
            bend = 16.0

        mx, my = (x1 + x2) / 2 + nx * bend, (y1 + y2) / 2 + ny * bend
        p0 = _box_edge_point(x1, y1, mx, my)
        p3 = _box_edge_point(x2, y2, mx, my, hw=BOX_W / 2 + 8, hh=BOX_H / 2 + 8)
        c1 = (p0[0] + (mx - p0[0]) * 0.75, p0[1] + (my - p0[1]) * 0.75)
        c2 = (p3[0] + (mx - p3[0]) * 0.75, p3[1] + (my - p3[1]) * 0.75)

        marker_id = {
            "#b91c1c": "arrow-red",
            "#dc2626": "arrow-red",
            "#d97706": "arrow-amber",
            "#15803d": "arrow-green",
            "#7c3aed": "arrow-purple",
            "#4f46e5": "arrow-indigo",
        }.get(color, "arrow-blue")

        dash_attr = ' stroke-dasharray="8 5"' if is_failed else ""
        out.append(
            f'<path d="M {p0[0]:.1f} {p0[1]:.1f} C {c1[0]:.1f} {c1[1]:.1f}, '
            f'{c2[0]:.1f} {c2[1]:.1f}, {p3[0]:.1f} {p3[1]:.1f}" '
            f'fill="none" stroke="{color}" stroke-width="{width:.2f}" '
            f'stroke-opacity="0.86" stroke-linecap="round"{dash_attr} marker-end="url(#{marker_id})"/>'
        )

        lx, ly = _cubic_point(p0, c1, c2, p3, 0.48 if has_reverse else 0.50)
        if is_failed:
            edge_labels.append(
                f'<g>'
                f'<circle cx="{lx:.1f}" cy="{ly:.1f}" r="14" fill="#dc2626" '
                f'stroke="#ffffff" stroke-width="2.4"/>'
                f'<line x1="{lx - 5.5:.1f}" y1="{ly - 5.5:.1f}" x2="{lx + 5.5:.1f}" y2="{ly + 5.5:.1f}" '
                f'stroke="#ffffff" stroke-width="2.8" stroke-linecap="round"/>'
                f'<line x1="{lx + 5.5:.1f}" y1="{ly - 5.5:.1f}" x2="{lx - 5.5:.1f}" y2="{ly + 5.5:.1f}" '
                f'stroke="#ffffff" stroke-width="2.8" stroke-linecap="round"/>'
                f'</g>'
            )
        else:
            txt = f"{count}×"
            pw = max(28, 12 + len(txt) * 7)
            edge_labels.append(
                f'<g>'
                f'<rect x="{lx - pw / 2:.1f}" y="{ly - 10:.1f}" width="{pw}" height="20" rx="10" '
                f'fill="#ffffff" stroke="{color}" stroke-width="1.3"/>'
                f'<text x="{lx:.1f}" y="{ly + 4:.1f}" text-anchor="middle" '
                f'font-family="Inter,DejaVu Sans,Arial,sans-serif" font-size="11" '
                f'font-weight="700" fill="{color}">{txt}</text>'
                f'</g>'
            )

    # Render boxes
    for key, n in NODES.items():
        vcount = visits.get(key, 0)
        active = vcount > 0
        cx, cy = n["x"], n["y"] + 24
        x0, y0 = cx - BOX_W / 2, cy - BOX_H / 2
        opacity = "1.0" if active else "0.28"
        dash = "" if active else ' stroke-dasharray="4 3"'

        fill = n["fill"]
        stroke = n["stroke"]
        title_col = n["title_col"]
        sub_txt = n["sub"]

        if key == "quartus":
            sub_txt = flow["quartus_sub"]
            metric = flow["quartus_metric"]
            if flow["quartus_failed_box"]:
                fill, stroke, title_col = "#fef2f2", "#dc2626", "#991b1b"
        elif key == "benchmark":
            sub_txt = flow["bench_sub"]
            metric = flow["bench_metric"]
        else:
            cost = stage_cost.get(key, 0.0)
            calls = llm_calls.get(key, 0)
            if not active:
                metric = "0 visitas"
            elif calls > 0:
                metric = f"{vcount}× · ${cost:.2f}" if cost >= 0.005 else f"{vcount}× ({calls} LLM)"
            else:
                metric = f"{vcount}× exec."

        metric_col = "#312e81" if (key == "benchmark" and active) else (
            "#991b1b" if (key == "quartus" and flow["quartus_failed_box"]) else "#0f172a"
        )
        metric_size = "11.5" if (key == "benchmark" and active) else "10.5"
        metric_weight = "800" if (key == "benchmark" and active) else "600"

        out.append(
            f'<g opacity="{opacity}">'
            f'<rect x="{x0:.1f}" y="{y0:.1f}" width="{BOX_W}" height="{BOX_H}" rx="10" '
            f'fill="{fill}" stroke="{stroke}" stroke-width="{2.2 if active else 1.2}"{dash}/>'
            f'<text x="{cx:.1f}" y="{y0 + 22:.1f}" text-anchor="middle" '
            f'font-family="Inter,DejaVu Sans,Arial,sans-serif" font-size="12.5" '
            f'font-weight="700" fill="{title_col}">{html.escape(n["title"])}</text>'
            f'<text x="{cx:.1f}" y="{y0 + 40:.1f}" text-anchor="middle" '
            f'font-family="Inter,DejaVu Sans,Arial,sans-serif" font-size="10.2" '
            f'fill="#475569">{html.escape(sub_txt)}</text>'
            f'<text x="{cx:.1f}" y="{y0 + 58:.1f}" text-anchor="middle" '
            f'font-family="Inter,DejaVu Sans,Arial,sans-serif" font-size="{metric_size}" '
            f'font-weight="{metric_weight}" fill="{metric_col}">{html.escape(metric)}</text>'
            f'</g>'
        )

    out.extend(edge_labels)
    out.append("</g>")
    return out


def render_svg(flows: list[dict[str, Any]], *, suptitle: str = "SpecHDL — Fluxo Completo: Geração → ISA → Quartus → CoreMark") -> str:
    max_global = max(
        (max(f["transitions"].values(), default=1) for f in flows),
        default=1,
    )
    panel_h = 552
    header_h = 62
    footer_h = 58
    total_h = header_h + len(flows) * panel_h + footer_h
    total_w = 1648

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{total_w}" height="{total_h}" '
        f'viewBox="0 0 {total_w} {total_h}">',
        "<defs>",
        '<filter id="shadow" x="-2%" y="-2%" width="104%" height="106%">'
        '<feDropShadow dx="0" dy="2" stdDeviation="3" flood-color="#0f172a" flood-opacity="0.06"/>'
        "</filter>",
    ]
    for mid, col in (
        ("arrow-blue", "#1d4ed8"),
        ("arrow-amber", "#d97706"),
        ("arrow-red", "#dc2626"),
        ("arrow-green", "#15803d"),
        ("arrow-purple", "#7c3aed"),
        ("arrow-indigo", "#4f46e5"),
    ):
        parts.append(
            f'<marker id="{mid}" viewBox="0 0 10 10" refX="8.2" refY="5" '
            f'markerWidth="5.2" markerHeight="5.2" orient="auto-start-reverse" markerUnits="userSpaceOnUse">'
            f'<path d="M 0 1.2 L 9.2 5 L 0 8.8 z" fill="{col}"/>'
            f'</marker>'
        )
    parts.append("</defs>")

    parts.append(f'<rect x="0" y="0" width="{total_w}" height="{total_h}" fill="#f1f5f9"/>')
    parts.append(
        f'<text x="24" y="32" font-family="Inter,DejaVu Sans,Arial,sans-serif" font-size="19" '
        f'font-weight="800" fill="#0f172a">{html.escape(suptitle)}</text>'
        f'<text x="24" y="51" font-family="Inter,DejaVu Sans,Arial,sans-serif" font-size="11.5" '
        f'fill="#475569">Espessura da seta ∝ √N (escala comum entre painéis; máx. = {max_global}×). '
        f'Coluna 4: síntese Quartus Cyclone V (Fmax/ALMs). Coluna 5: CoreMark (CM@Fmax). '
        f'Círculo vermelho com ✕ marca a transição onde falhou/abortou.</text>'
    )

    for idx, flow in enumerate(flows):
        parts.extend(_render_panel(flow, header_h + idx * panel_h, max_global))

    ly = header_h + len(flows) * panel_h + 26
    parts.append(
        f'<g transform="translate(24, {ly})">'
        f'<line x1="0" y1="0" x2="30" y2="0" stroke="#1d4ed8" stroke-width="4" stroke-linecap="round"/>'
        f'<text x="38" y="4" font-family="Inter,DejaVu Sans,Arial,sans-serif" font-size="11.5" fill="#1e293b">Avanço</text>'
        f'<line x1="108" y1="0" x2="138" y2="0" stroke="#d97706" stroke-width="4" stroke-linecap="round"/>'
        f'<text x="146" y="4" font-family="Inter,DejaVu Sans,Arial,sans-serif" font-size="11.5" fill="#1e293b">Refinamento / TB</text>'
        f'<line x1="278" y1="0" x2="308" y2="0" stroke="#dc2626" stroke-width="4" stroke-linecap="round"/>'
        f'<text x="316" y="4" font-family="Inter,DejaVu Sans,Arial,sans-serif" font-size="11.5" fill="#1e293b">Reparo VHDL / Triagem</text>'
        f'<line x1="482" y1="0" x2="512" y2="0" stroke="#7c3aed" stroke-width="4" stroke-linecap="round"/>'
        f'<text x="520" y="4" font-family="Inter,DejaVu Sans,Arial,sans-serif" font-size="11.5" fill="#1e293b">Síntese Quartus</text>'
        f'<line x1="646" y1="0" x2="676" y2="0" stroke="#4f46e5" stroke-width="4" stroke-linecap="round"/>'
        f'<text x="684" y="4" font-family="Inter,DejaVu Sans,Arial,sans-serif" font-size="11.5" fill="#1e293b">CoreMark</text>'
        f'<line x1="774" y1="0" x2="804" y2="0" stroke="#15803d" stroke-width="4" stroke-linecap="round"/>'
        f'<text x="812" y="4" font-family="Inter,DejaVu Sans,Arial,sans-serif" font-size="11.5" fill="#1e293b">Aprovado</text>'
        f'<circle cx="905" cy="0" r="9" fill="#dc2626" stroke="#ffffff" stroke-width="1.5"/>'
        f'<line x1="901.5" y1="-3.5" x2="908.5" y2="3.5" stroke="#ffffff" stroke-width="2" stroke-linecap="round"/>'
        f'<line x1="908.5" y1="-3.5" x2="901.5" y2="3.5" stroke="#ffffff" stroke-width="2" stroke-linecap="round"/>'
        f'<text x="921" y="4" font-family="Inter,DejaVu Sans,Arial,sans-serif" font-size="11.5" fill="#1e293b">Falha / Aborto na transição</text>'
        f'<text x="1600" y="4" text-anchor="end" font-family="Inter,DejaVu Sans,Arial,sans-serif" font-size="11" fill="#64748b">'
        f'Fonte: sessao.jsonl + Quartus 25.1 + CoreMark (SpecHDL)</text>'
        f'</g>'
    )
    parts.append("</svg>\n")
    return "\n".join(parts)


def main() -> int:
    ap = argparse.ArgumentParser(description="Gera grafo SVG de 5 colunas (rvgen + Quartus + CoreMark).")
    ap.add_argument("experimentos", nargs="+", help="Pastas de experimentos (ou sessões)")
    ap.add_argument("--out", required=True, help="Arquivo SVG de saída")
    ap.add_argument("--agregado", action="store_true", help="Soma todos os experimentos num único grafo")
    ap.add_argument("--titulo", default=None, help="Título principal do gráfico")
    args = ap.parse_args()

    paths = [Path(p).resolve() for p in args.experimentos]
    if args.agregado:
        flows = [extract_flow(paths, title=args.titulo)]
    else:
        flows = [extract_flow([p]) for p in paths]

    svg = render_svg(flows, suptitle=args.titulo or "SpecHDL — Fluxo Completo: Geração → ISA → Quartus → CoreMark")
    ET.fromstring(svg)  # Garante XML bem-formado sempre
    out_path = Path(args.out).resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(svg, encoding="utf-8")
    print(f"SVG gerado: {out_path} ({len(svg)} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
