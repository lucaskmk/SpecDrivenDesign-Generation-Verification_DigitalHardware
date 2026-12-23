#!/usr/bin/env python3
"""Etapa de otimização PPA (Performance, Power, Area) guiada por Quartus STA + CoreMark.

Parte de uma CPU já aprovada, mede a linha de base (spec-riscv-test + Quartus 25.1
com Top-8 caminhos críticos STA, ALMs por entidade e alertas de latches + CoreMark)
e executa um laço *hill-climbing* de otimizações atômicas (1 a 4 arquivos VHDL por
rodada) com rollback automático e garantia de zero regressão funcional.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import time
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Callable

from . import contrato as ct
from .agente import Cliente, ErroGeracao, placar_de
from .config import REPO_ROOT
from .executor import Executor
from .llm import extrair_json, extrair_vhdl

OBJETIVOS_PPA = ("coremark", "fmax", "area", "eficiencia")

_SCHEMA_PLANO_OPT = {
    "type": "object",
    "properties": {
        "strategy": {"type": "string"},
        "rationale": {"type": "string"},
        "target_files": {
            "type": "array",
            "items": {"type": "string"},
            "minItems": 1,
            "maxItems": 4,
        },
        "expected_effect": {"type": "string"},
    },
    "required": ["strategy", "rationale", "target_files", "expected_effect"],
    "additionalProperties": False,
}


@dataclass
class ResultadoOtimizacao:
    pasta: Path
    sessao: Path
    objetivo: str
    baseline: dict[str, Any]
    melhor: dict[str, Any]
    iteracoes_executadas: int
    aceitas: int
    chamadas: int
    tokens_entrada: int
    tokens_saida: int
    segundos: float
    relatorio_md: Path
    historico_json: Path
    historico: list[dict[str, Any]] = field(default_factory=list)


def _contar_latches(quartus_rel: dict[str, Any]) -> int:
    warns = quartus_rel.get("structural_warnings") or []
    return sum(1 for w in warns if w.get("tipo") == "latch" and str(w.get("id")) in {"10631", "13166"})


def extrair_metricas_ppa(quartus_rel: dict[str, Any],
                         coremark_rel: dict[str, Any] | None = None) -> dict[str, Any]:
    """Consolida métricas escalares de PPA de uma execução Quartus + CoreMark."""
    fmax = quartus_rel.get("fmax_mhz")
    if fmax is None:
        fmax = (quartus_rel.get("timing") or {}).get("fmax_mhz")
    alms = quartus_rel.get("alms")
    if alms is None:
        alms = (quartus_rel.get("fit") or {}).get("logic_alms_used")
    regs = quartus_rel.get("registers")
    if regs is None:
        regs = (quartus_rel.get("fit") or {}).get("registers")
    dsps = quartus_rel.get("dsp_blocks")
    if dsps is None:
        dsps = (quartus_rel.get("fit") or {}).get("dsp_blocks_used")
    total_mw = quartus_rel.get("total_mw")
    if total_mw is None:
        total_mw = (quartus_rel.get("power") or {}).get("total_mw")
    dyn_mw = quartus_rel.get("core_dynamic_mw")
    if dyn_mw is None:
        dyn_mw = (quartus_rel.get("power") or {}).get("core_dynamic_mw")
    slack = quartus_rel.get("worst_setup_slack_ns")
    if slack is None:
        slack = (quartus_rel.get("timing") or {}).get("worst_setup_slack_ns")

    cm_mhz = (coremark_rel or {}).get("coremark_per_mhz")
    cm_cycles = (coremark_rel or {}).get("elapsed_cycles")
    cm_fmax = round(float(cm_mhz) * float(fmax), 2) if (cm_mhz is not None and fmax is not None) else None

    return {
        "fmax_mhz": round(float(fmax), 2) if fmax is not None else None,
        "worst_setup_slack_ns": round(float(slack), 3) if slack is not None else None,
        "alms": int(round(float(alms))) if alms is not None else None,
        "alms_percent": quartus_rel.get("alms_percent"),
        "registers": int(regs) if regs is not None else None,
        "dsp_blocks": int(dsps) if dsps is not None else None,
        "total_mw": round(float(total_mw), 2) if total_mw is not None else None,
        "core_dynamic_mw": round(float(dyn_mw), 2) if dyn_mw is not None else None,
        "latches": _contar_latches(quartus_rel),
        "coremark_per_mhz": round(float(cm_mhz), 4) if cm_mhz is not None else None,
        "coremark_cycles": int(cm_cycles) if cm_cycles is not None else None,
        "coremark_at_fmax": cm_fmax,
    }


def melhorou_ppa(objetivo: str, novo: dict[str, Any], melhor: dict[str, Any]) -> tuple[bool, str]:
    """Decide se o candidato `novo` supera estritamente `melhor` segundo `objetivo`."""
    nf, bf = novo.get("fmax_mhz"), melhor.get("fmax_mhz")
    na, ba = novo.get("alms"), melhor.get("alms")
    nc, bc = novo.get("coremark_at_fmax"), melhor.get("coremark_at_fmax")
    npw, bpw = novo.get("total_mw"), melhor.get("total_mw")
    nl, bl = int(novo.get("latches") or 0), int(melhor.get("latches") or 0)

    if nf is None or bf is None:
        return False, "Fmax ausente no relatorio Quartus"

    if objetivo == "coremark" and nc is not None and bc is not None:
        if nc > bc * 1.005:
            ganho = ((nc - bc) / max(bc, 1e-6)) * 100.0
            return True, f"CoreMark@Fmax subiu {bc:.2f} -> {nc:.2f} (+{ganho:.1f}%; Fmax {bf:.2f} -> {nf:.2f} MHz)"
        if nc >= bc * 0.995 and nl < bl:
            return True, f"CoreMark@Fmax mantido ({nc:.2f}) eliminando latches ({bl} -> {nl})"
        if nc >= bc * 0.995 and na is not None and ba is not None and na < ba * 0.95:
            return True, f"CoreMark@Fmax mantido ({nc:.2f}) reduzindo ALMs ({ba} -> {na})"
        return False, f"CoreMark@Fmax nao melhorou ({bc:.2f} -> {nc:.2f}; Fmax {bf:.2f} -> {nf:.2f} MHz)"

    if objetivo == "fmax" or (objetivo == "coremark" and (nc is None or bc is None)):
        # Se CoreMark esta ativo, impede inflar Fmax destruindo CoreMark@Fmax
        if nc is not None and bc is not None and nc < bc * 0.98:
            return False, f"Fmax={nf:.2f} MHz, mas CoreMark@Fmax caiu ({bc:.2f} -> {nc:.2f})"
        if nf > bf * 1.005:
            ganho = ((nf - bf) / max(bf, 1e-6)) * 100.0
            return True, f"Fmax subiu {bf:.2f} -> {nf:.2f} MHz (+{ganho:.1f}%)"
        if nf >= bf * 0.995 and nl < bl:
            return True, f"Fmax mantido ({nf:.2f} MHz) eliminando latches ({bl} -> {nl})"
        return False, f"Fmax nao melhorou ({bf:.2f} -> {nf:.2f} MHz)"

    if objetivo == "area":
        if na is None or ba is None:
            return False, "ALMs ausentes"
        if nf < bf * 0.85:
            return False, f"ALMs={na}, mas Fmax caiu mais de 15% ({bf:.2f} -> {nf:.2f} MHz)"
        if na < ba * 0.98:
            red = ((ba - na) / max(ba, 1)) * 100.0
            return True, f"ALMs caiu {ba} -> {na} (-{red:.1f}%; Fmax {bf:.2f} -> {nf:.2f} MHz)"
        return False, f"ALMs nao reduziu significativamente ({ba} -> {na})"

    if objetivo == "eficiencia":
        if npw is None or bpw is None or npw <= 0 or bpw <= 0:
            return False, "Potencia ausente"
        ns = (nc if nc is not None else nf) / npw
        bs = (bc if bc is not None else bf) / bpw
        if ns > bs * 1.01:
            ganho = ((ns - bs) / max(bs, 1e-9)) * 100.0
            return True, f"Eficiencia subiu {bs:.4f} -> {ns:.4f} (+{ganho:.1f}%)"
        return False, f"Eficiencia nao melhorou ({bs:.4f} -> {ns:.4f})"

    return False, f"objetivo desconhecido: {objetivo}"


def formatar_pacote_ppa(metricas: dict[str, Any], quartus_rel: dict[str, Any],
                        objetivo: str, historico: list[dict[str, Any]]) -> str:
    """Formata telemetria determinística Quartus STA + Área + Latches + CoreMark para a IA."""
    linhas = [
        f"OPTIMIZATION OBJECTIVE: `{objetivo}`",
        "CURRENT BEST PPA METRICS (Cyclone V FPGA, Quartus Prime Lite 25.1):",
        f"- Fmax (Slow 1100mV 85C): {metricas.get('fmax_mhz')} MHz "
        f"(worst setup slack: {metricas.get('worst_setup_slack_ns')} ns vs 50 MHz target)",
        f"- Area: {metricas.get('alms')} ALMs ({metricas.get('alms_percent')}%), "
        f"{metricas.get('registers')} registers, {metricas.get('dsp_blocks')} DSP blocks",
        f"- Power: {metricas.get('total_mw')} mW total ({metricas.get('core_dynamic_mw')} mW core dynamic)",
        f"- Inferred latches detected: {metricas.get('latches')}",
    ]
    if metricas.get("coremark_per_mhz") is not None:
        linhas.append(
            f"- CoreMark: {metricas.get('coremark_per_mhz')} CoreMark/MHz "
            f"({metricas.get('coremark_cycles')} cycles) -> "
            f"CoreMark@Fmax = {metricas.get('coremark_at_fmax')}"
        )

    caminhos = quartus_rel.get("critical_paths") or []
    if caminhos:
        linhas.append("\nTOP CRITICAL SETUP TIMING PATHS (Slow 1100mV 85C):")
        for idx, cp in enumerate(caminhos[:8], start=1):
            ents = " -> ".join(cp.get("entities") or []) or "cpu"
            linhas.append(
                f"  {idx}. slack={cp.get('slack_ns')} ns | delay={cp.get('data_delay_ns')} ns | "
                f"levels={cp.get('logic_levels')} | entities=[{ents}] | "
                f"{cp.get('from_node')} -> {cp.get('to_node')}"
            )

    ents_res = quartus_rel.get("resources_by_entity") or []
    if ents_res:
        linhas.append("\nFITTER RESOURCE UTILIZATION BY ENTITY (sorted by ALMs):")
        for e in sorted(ents_res, key=lambda x: float(x.get("alms_self") or 0.0), reverse=True)[:12]:
            linhas.append(
                f"  - {e.get('entity'):24s}: ALMs(self)={e.get('alms_self'):7.1f} | "
                f"ALUTs={e.get('aluts_self'):5d} | Regs={e.get('registers_self'):5d} | "
                f"DSPs={e.get('dsp_blocks'):2d} | M10K={e.get('m10k'):2d}"
            )

    warns = quartus_rel.get("structural_warnings") or []
    if warns:
        linhas.append("\nSTRUCTURAL SYNTHESIS / STA WARNINGS (latches, derived clocks, timing):")
        for w in warns[:12]:
            linhas.append(f"  - [{w.get('tipo')}:{w.get('id')}] {w.get('mensagem')}")

    if historico:
        linhas.append("\nPREVIOUS OPTIMIZATION ATTEMPTS IN THIS SESSION:")
        for h in historico[-6:]:
            linhas.append(
                f"  - Round {h.get('iteracao')}: {h.get('status')} | files={h.get('target_files')} | "
                f"strategy={str(h.get('strategy', ''))[:90]} | note={str(h.get('motivo', ''))[:140]}"
            )
    return "\n".join(linhas)


def _rodar_coremark(pasta_cpu: Path, coremark_elf: Path, out_dir: Path,
                    fmax_mhz: float | None = None) -> dict[str, Any]:
    script = REPO_ROOT / "benchmarks" / "coremark" / "run_coremark.py"
    if not script.is_file():
        raise ErroGeracao(f"runner CoreMark nao encontrado em {script}")
    out_dir.mkdir(parents=True, exist_ok=True)
    cmd = [
        sys.executable, str(script),
        "--cpu", str(pasta_cpu),
        "--elf", str(coremark_elf),
        "--out", str(out_dir),
    ]
    if fmax_mhz is not None:
        cmd += ["--fmax-mhz", str(fmax_mhz)]
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=1800, check=False)
    rpt = out_dir / "report.json"
    if not rpt.is_file():
        return {"status": "failed", "message": proc.stderr[-800:] or proc.stdout[-800:]}
    return json.loads(rpt.read_text(encoding="utf-8"))


def _extrair_entidades_headers(pasta: Path) -> str:
    """Extrai declarações de `entity ... end` de todos os src/*.vhd para referência cruzada."""
    blocos: list[str] = []
    for p in sorted((pasta / "src").glob("*.vhd")):
        txt = p.read_text(encoding="utf-8", errors="replace")
        m = re.search(r"(entity\s+\w+\s+is\b.*?end\s+(?:entity\s+)?\w*\s*;)", txt, re.IGNORECASE | re.DOTALL)
        if m:
            blocos.append(f"### src/{p.name} (entity header)\n```vhdl\n{m.group(1).strip()}\n```")
    return "\n\n".join(blocos)


def _escrever_relatorio_md(destino: Path, *, objetivo: str, modelo: str,
                           baseline: dict[str, Any], melhor: dict[str, Any],
                           historico: list[dict[str, Any]],
                           chamadas: int, tokens_in: int, tokens_out: int,
                           segundos: float) -> None:
    def _delta(k: str, inv: bool = False) -> str:
        b, m = baseline.get(k), melhor.get(k)
        if b is None or m is None or b == 0:
            return "—"
        pct = ((m - b) / abs(b)) * 100.0
        sinal = "+" if pct >= 0 else ""
        return f"{sinal}{pct:.1f}%"

    linhas = [
        f"# Relatório de Otimização PPA (`rvgen otimizar` — objetivo: `{objetivo}`)",
        "",
        f"- **Modelo:** `{modelo}`",
        f"- **Chamadas LLM:** `{chamadas}` (`{tokens_in:,}` in + `{tokens_out:,}` out) · **Tempo:** `{segundos / 60:.1f} min`",
        "",
        "## Comparativo Baseline vs. Otimizado",
        "",
        "| Métrica | Baseline | Melhor Otimizado | Variação |",
        "|---|---:|---:|---:|",
        f"| **Fmax (MHz)** | {baseline.get('fmax_mhz')} | **{melhor.get('fmax_mhz')}** | {_delta('fmax_mhz')} |",
        f"| **Worst Setup Slack (ns)** | {baseline.get('worst_setup_slack_ns')} | {melhor.get('worst_setup_slack_ns')} | — |",
        f"| **ALMs** | {baseline.get('alms')} | **{melhor.get('alms')}** | {_delta('alms')} |",
        f"| **Registradores** | {baseline.get('registers')} | {melhor.get('registers')} | {_delta('registers')} |",
        f"| **Blocos DSP** | {baseline.get('dsp_blocks')} | {melhor.get('dsp_blocks')} | — |",
        f"| **Latches inferidos** | {baseline.get('latches')} | **{melhor.get('latches')}** | — |",
        f"| **Potência total (mW)** | {baseline.get('total_mw')} | {melhor.get('total_mw')} | {_delta('total_mw')} |",
        f"| **CoreMark/MHz** | {baseline.get('coremark_per_mhz') or '—'} | {melhor.get('coremark_per_mhz') or '—'} | {_delta('coremark_per_mhz')} |",
        f"| **CoreMark @ Fmax** | {baseline.get('coremark_at_fmax') or '—'} | **{melhor.get('coremark_at_fmax') or '—'}** | {_delta('coremark_at_fmax')} |",
        "",
        "## Histórico de Rodadas",
        "",
        "| Rodada | Status | Arquivos | Fmax (MHz) | ALMs | Latches | CoreMark @ Fmax | Estratégia / Motivo |",
        "|---:|---|---|---:|---:|---:|---:|---|",
    ]
    for h in historico:
        met = h.get("metricas") or {}
        files = ", ".join(h.get("target_files") or [])
        linhas.append(
            f"| {h.get('iteracao')} | **{h.get('status')}** | `{files}` | "
            f"{met.get('fmax_mhz') or '—'} | {met.get('alms') or '—'} | "
            f"{met.get('latches') if met.get('latches') is not None else '—'} | "
            f"{met.get('coremark_at_fmax') or '—'} | "
            f"{str(h.get('strategy') or '')[:60]} — {str(h.get('motivo') or '')[:90]} |"
        )
    destino.write_text("\n".join(linhas) + "\n", encoding="utf-8")


def otimizar_cpu(
    *,
    pasta_origem: Path,
    pasta_destino: Path,
    cliente: Cliente,
    executor: Executor,
    isa: str,
    microarquitetura: str,
    objetivo: str = "coremark",
    iteracoes: int = 5,
    dispositivo: str = "5CEBA4F23C7",
    act_elfs: Path | None = None,
    act_extensoes: list[str] | None = None,
    coremark_elf: Path | None = None,
    in_place: bool = False,
    relatar: Callable[[str], None] = print,
    rodar_coremark_fn: Callable[[Path, Path, Path, float | None], dict[str, Any]] | None = None,
) -> ResultadoOtimizacao:
    """Executa o fluxo completo de otimização PPA guiado por Quartus STA + CoreMark."""
    if objetivo not in OBJETIVOS_PPA:
        raise ErroGeracao(f"objetivo PPA invalido: {objetivo!r}; use um de {OBJETIVOS_PPA}")

    inicio = time.monotonic()
    pasta_origem = Path(pasta_origem).resolve()
    pasta_destino = pasta_origem if in_place else Path(pasta_destino).resolve()
    if not (pasta_origem / "src" / f"{ct.TOP}.vhd").is_file():
        raise ErroGeracao(f"CPU de origem invalida (falta src/{ct.TOP}.vhd): {pasta_origem}")

    if not in_place:
        if pasta_destino.exists():
            shutil.rmtree(pasta_destino)
        pasta_destino.mkdir(parents=True, exist_ok=True)
        shutil.copytree(pasta_origem / "src", pasta_destino / "src")
        for extra in ("architecture.json", "descricao.md"):
            if (pasta_origem / extra).is_file():
                shutil.copy2(pasta_origem / extra, pasta_destino / extra)

    sessao = pasta_destino / ".rvgen" / f"otimizacao-{datetime.now():%Y%m%d-%H%M%S}"
    opt_dir = sessao / "otimizacao"
    opt_dir.mkdir(parents=True, exist_ok=True)
    log_jsonl = sessao / "sessao.jsonl"
    cm_runner = rodar_coremark_fn or _rodar_coremark

    chamadas = 0
    tokens_in = 0
    tokens_out = 0

    def _log(evento: dict[str, Any]) -> None:
        evento = {"ts": datetime.now().isoformat(timespec="seconds"), **evento}
        with log_jsonl.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(evento, ensure_ascii=False) + "\n")

    def _chamar_llm(fase: str, mensagens: list[dict[str, str]], *,
                    schema: dict | None = None) -> str:
        nonlocal chamadas, tokens_in, tokens_out
        r = cliente.conversar(mensagens, schema=schema)
        chamadas += 1
        tokens_in += r.tokens_entrada
        tokens_out += r.tokens_saida
        _log({"evento": "llm", "fase": fase, "modelo": r.modelo,
              "tokens_entrada": r.tokens_entrada, "tokens_saida": r.tokens_saida,
              "segundos": round(r.segundos, 2)})
        return r.texto

    contrato = ct.texto_do_contrato(microarquitetura, isa)
    _log({"evento": "inicio_otimizacao", "origem": str(pasta_origem),
          "destino": str(pasta_destino), "isa": isa, "microarquitetura": microarquitetura,
          "objetivo": objetivo, "iteracoes": iteracoes, "dispositivo": dispositivo,
          "modelo": cliente.modelo, "act_elfs": str(act_elfs) if act_elfs else None,
          "coremark_elf": str(coremark_elf) if coremark_elf else None})

    # --- Rodada 0: Baseline ---
    relatar(f"[0/{iteracoes}] medindo linha de base PPA em {pasta_destino.name} ...")
    ex_base_of = executor.rodar(
        pasta_destino,
        json_saida=sessao / "spec-riscv-test" / "baseline" / "report.json",
        workdir=sessao / "sim" / "baseline-oficial",
        build_root=sessao / "build",
        etapa=isa,
    )
    if placar_de(ex_base_of).veredito != "aprovado":
        raise ErroGeracao(f"CPU de origem nao passou spec-riscv-test ({placar_de(ex_base_of).texto()})")
    relatar(f"  baseline spec-riscv-test : {placar_de(ex_base_of).texto()} ({ex_base_of.segundos} s)")

    relatar(f"  baseline Quartus ({dispositivo}): sintese + Fitter + STA ...")
    t_q = time.monotonic()
    rel_q_best = executor.rodar_quartus(
        pasta_destino, saida_dir=sessao / "quartus" / "baseline", dispositivo=dispositivo)
    relatar(f"  baseline Quartus         : {'ok' if (rel_q_best.get('compiles') or rel_q_best.get('status') == 'passed') else 'FALHOU'} ({round(time.monotonic() - t_q, 1)} s)")
    if not (rel_q_best.get("compiles") or rel_q_best.get("status") == "passed"):
        raise ErroGeracao(f"CPU de origem nao compilou no Quartus ({rel_q_best.get('errors')})")

    cm_best: dict[str, Any] | None = None
    if coremark_elf is not None:
        relatar("  baseline CoreMark        : executando simulacao ...")
        t_cm = time.monotonic()
        cm_best = cm_runner(
            pasta_destino, coremark_elf, sessao / "coremark" / "baseline",
            rel_q_best.get("fmax_mhz"))
        relatar(f"  baseline CoreMark        : {cm_best.get('status')} ({round(time.monotonic() - t_cm, 1)} s)")
        if cm_best.get("status") != "passed":
            raise ErroGeracao(f"CPU de origem falhou no CoreMark: {cm_best.get('message')}")

    metricas_baseline = extrair_metricas_ppa(rel_q_best, cm_best)
    metricas_best = dict(metricas_baseline)
    relatar(
        f"  baseline PPA             : Fmax={metricas_best['fmax_mhz']} MHz | "
        f"ALMs={metricas_best['alms']} | Latches={metricas_best['latches']} | "
        f"Pwr={metricas_best['total_mw']} mW"
        + (f" | CoreMark@Fmax={metricas_best['coremark_at_fmax']}"
           if metricas_best.get("coremark_at_fmax") is not None else "")
    )
    _log({"evento": "baseline_ppa", "metricas": metricas_baseline})

    historico: list[dict[str, Any]] = []
    aceitas = 0

    for it in range(1, iteracoes + 1):
        relatar(f"\n[{it}/{iteracoes}] analisando caminhos criticos e planejando otimizacao ({objetivo}) ...")
        fontes_atuais = {
            f"src/{p.name}": p.read_text(encoding="utf-8", errors="replace")
            for p in sorted((pasta_destino / "src").glob("*.vhd"))
        }
        arquivos_lista = sorted(fontes_atuais.keys())
        pacote_ppa = formatar_pacote_ppa(metricas_best, rel_q_best, objetivo, historico)

        # 1. Plano de otimização (1..4 arquivos)
        fontes_md = "\n\n".join(f"### {k}\n```vhdl\n{v}\n```" for k, v in fontes_atuais.items())
        plano_raw = _chamar_llm(
            "plano_otimizacao",
            [
                {"role": "system", "content": contrato},
                {"role": "user", "content": (
                    "Act as a senior FPGA microarchitect optimizing a working RISC-V CPU in VHDL-2008 "
                    f"for Intel Cyclone V ({dispositivo}).\n\n"
                    f"{pacote_ppa}\n\n"
                    "RULES:\n"
                    "1. Preserve 100% bit-exact ISA behavior (spec-riscv-test, ACT4, CoreMark) and keep "
                    "the exact `entity cpu` port list unchanged.\n"
                    "2. Propose ONE concrete, high-impact hardware transformation targeting the real "
                    "critical path, inferred latches, or resource hotspot shown above.\n"
                    "   - Examples: eliminate inferred latches; convert a long combinational FPU unit "
                    "(e.g. fpu_fma) into a 2- or 3-stage pipelined/multicycle FSM that stalls EX ONLY "
                    "during FP ops (preserving integer IPC/CoreMark/MHz!); break critical forwarding/mux "
                    "chains; infer DSP/M10K cleanly.\n"
                    "3. You may modify 1 to 4 files atomically if internal ports need to change (e.g. "
                    "adding clk/rst/start/busy/done between a pipelined FPU block and cpu.vhd).\n"
                    f"4. `target_files` MUST be chosen from: {arquivos_lista}.\n\n"
                    f"CURRENT COMPLETE VHDL SOURCES:\n{fontes_md}\n\n"
                    "Return ONLY valid JSON matching the schema: "
                    '{"strategy": "...", "rationale": "...", "target_files": [...], "expected_effect": "..."}.'
                )},
            ],
            schema=_SCHEMA_PLANO_OPT,
        )
        try:
            plano = extrair_json(plano_raw)
        except Exception as err:
            relatar(f"  plano invalido ({err}); pulando rodada")
            historico.append({"iteracao": it, "status": "erro_plano", "target_files": [],
                              "strategy": "", "motivo": str(err), "metricas": {}})
            continue

        alvos = [f for f in (plano.get("target_files") or []) if f in fontes_atuais][:4]
        estrategia = str(plano.get("strategy") or "").strip()
        racional = str(plano.get("rationale") or "").strip()
        if not alvos:
            relatar("  nenhum arquivo alvo valido no plano; pulando rodada")
            historico.append({"iteracao": it, "status": "erro_plano", "target_files": [],
                              "strategy": estrategia, "motivo": "target_files vazio/invalido", "metricas": {}})
            continue

        relatar(f"  estrategia : {estrategia[:110]}")
        relatar(f"  alvos      : {', '.join(alvos)}")

        # 2. Reescrita atômica dos arquivos alvo (com snapshot completo para rollback)
        snapshot = dict(fontes_atuais)
        modificados: dict[str, str] = {}
        falha_reescrita = False
        for alvo in alvos:
            headers_outros = _extrair_entidades_headers(pasta_destino)
            ja_editados_md = "\n\n".join(
                f"### {k} (ALREADY UPDATED IN THIS ROUND — MATCH ITS PORTS EXACTLY)\n```vhdl\n{v}\n```"
                for k, v in modificados.items()
            )
            relatar(f"  reescrevendo {alvo} ...")
            resp = _chamar_llm(
                "reescrita_otimizacao",
                [
                    {"role": "system", "content": contrato},
                    {"role": "user", "content": (
                        f"Rewrite `{alvo}` in VHDL-2008 to implement the approved FPGA optimization.\n\n"
                        f"STRATEGY: {estrategia}\n"
                        f"RATIONALE: {racional}\n"
                        f"ALL FILES BEING MODIFIED IN THIS ATOMIC ROUND: {alvos}\n\n"
                        f"{pacote_ppa}\n\n"
                        f"CURRENT `{alvo}`:\n```vhdl\n{snapshot[alvo]}\n```\n\n"
                        + (f"{ja_editados_md}\n\n" if ja_editados_md else "")
                        + f"ENTITY HEADERS OF ALL PROJECT FILES:\n{headers_outros}\n\n"
                        "REQUIREMENTS:\n"
                        "- Output the COMPLETE VHDL-2008 file inside a single ```vhdl ... ``` block.\n"
                        "- Zero inferred latches (assign defaults to every variable/signal in combinational processes).\n"
                        "- Preserve exact `entity cpu` ports and 100% ISA correctness.\n"
                    )},
                ],
            )
            novo_vhdl = extrair_vhdl(resp)
            if not novo_vhdl or novo_vhdl.strip() == snapshot[alvo].strip():
                falha_reescrita = True
                relatar(f"  reescrita vazia/identica para {alvo}; abortando rodada")
                break
            (pasta_destino / alvo).write_text(novo_vhdl, encoding="utf-8")
            modificados[alvo] = novo_vhdl

        def _rollback() -> None:
            for k, conteudo in snapshot.items():
                (pasta_destino / k).write_text(conteudo, encoding="utf-8")

        if falha_reescrita:
            _rollback()
            historico.append({"iteracao": it, "status": "rejeitado_vazio", "target_files": alvos,
                              "strategy": estrategia, "motivo": "VHDL vazio ou identico", "metricas": {}})
            continue

        # 3. Portão (a): spec-riscv-test (48/48)
        ex_of = executor.rodar(
            pasta_destino,
            json_saida=sessao / "spec-riscv-test" / f"opt-it{it:02d}" / "report.json",
            workdir=sessao / "sim" / f"opt-it{it:02d}-oficial",
            build_root=sessao / "build",
            etapa=isa,
        )
        p_of = placar_de(ex_of)
        relatar(f"  spec-riscv-test : {p_of.texto()} ({ex_of.segundos} s)")
        if p_of.veredito != "aprovado":
            _rollback()
            motivo = f"spec-riscv-test regrediu ({p_of.texto()})"
            relatar(f"  ROLLBACK: {motivo}")
            historico.append({"iteracao": it, "status": "rollback_spec_riscv_test",
                              "target_files": alvos, "strategy": estrategia,
                              "motivo": motivo, "metricas": {}})
            continue

        # 4. Portão (b): ACT4 (se configurado)
        if act_elfs is not None:
            ex_act = executor.rodar_act(
                pasta_destino, act_elfs=act_elfs,
                json_saida=sessao / "spec-riscv-act" / f"opt-it{it:02d}" / "report.json",
                workdir=sessao / "sim" / f"opt-it{it:02d}-act4",
                build_root=sessao / "build",
                extensoes=act_extensoes,
            )
            p_act = placar_de(ex_act)
            relatar(f"  ACT4            : {p_act.texto()} ({ex_act.segundos} s)")
            if p_act.veredito != "aprovado":
                falhas_a = [r for r in (ex_act.relatorio or {}).get("results", [])
                            if r.get("status") != "passed"]
                detalhe_a = ""
                if falhas_a:
                    f0 = falhas_a[0]
                    af = f0.get("act_failure") or {}
                    detalhe_a = f" (ex: {f0.get('test')} obs={af.get('observed')} exp={af.get('expected')})"
                _rollback()
                motivo = f"ACT4 regrediu ({p_act.texto()}){detalhe_a}"
                relatar(f"  ROLLBACK: {motivo}")
                historico.append({"iteracao": it, "status": "rollback_act4",
                                  "target_files": alvos, "strategy": estrategia,
                                  "motivo": motivo, "metricas": {}})
                continue

        # 5. Portão (c): Quartus 25.1 (Fit + STA + Power + Top-8 Critical Paths)
        relatar(f"  Quartus ({dispositivo}): sintese + Fitter + STA ...")
        t_q = time.monotonic()
        rel_q_novo = executor.rodar_quartus(
            pasta_destino, saida_dir=sessao / "quartus" / f"opt-it{it:02d}",
            dispositivo=dispositivo)
        relatar(f"  Quartus         : {'ok' if (rel_q_novo.get('compiles') or rel_q_novo.get('status') == 'passed') else 'FALHOU'} ({round(time.monotonic() - t_q, 1)} s)")
        if not (rel_q_novo.get("compiles") or rel_q_novo.get("status") == "passed"):
            erros_q = rel_q_novo.get("errors") or []
            res_q = f"{erros_q[0].get('etapa')}:{erros_q[0].get('id')} {erros_q[0].get('mensagem', '')[:100]}" if erros_q else "fit falhou"
            _rollback()
            motivo = f"Quartus falhou ({res_q})"
            relatar(f"  ROLLBACK: {motivo}")
            historico.append({"iteracao": it, "status": "rollback_quartus",
                              "target_files": alvos, "strategy": estrategia,
                              "motivo": motivo, "metricas": {}})
            continue

        # 6. Portão (d): CoreMark (se configurado)
        cm_novo: dict[str, Any] | None = None
        if coremark_elf is not None:
            relatar("  CoreMark        : executando simulacao ...")
            t_cm = time.monotonic()
            cm_novo = cm_runner(
                pasta_destino, coremark_elf, sessao / "coremark" / f"opt-it{it:02d}",
                rel_q_novo.get("fmax_mhz"))
            relatar(f"  CoreMark        : {cm_novo.get('status')} ({round(time.monotonic() - t_cm, 1)} s)")
            if cm_novo.get("status") != "passed":
                _rollback()
                motivo = f"CoreMark falhou ({cm_novo.get('message', '')[:100]})"
                relatar(f"  ROLLBACK: {motivo}")
                historico.append({"iteracao": it, "status": "rollback_coremark",
                                  "target_files": alvos, "strategy": estrategia,
                                  "motivo": motivo, "metricas": {}})
                continue

        # 7. Critério hill-climbing PPA
        metricas_novo = extrair_metricas_ppa(rel_q_novo, cm_novo)
        ok_ppa, motivo_ppa = melhorou_ppa(objetivo, metricas_novo, metricas_best)
        relatar(
            f"  PPA candidato   : Fmax={metricas_novo['fmax_mhz']} MHz | "
            f"ALMs={metricas_novo['alms']} | Latches={metricas_novo['latches']}"
            + (f" | CoreMark@Fmax={metricas_novo['coremark_at_fmax']}"
               if metricas_novo.get("coremark_at_fmax") is not None else "")
        )
        if ok_ppa:
            aceitas += 1
            rel_q_best = rel_q_novo
            cm_best = cm_novo
            metricas_best = metricas_novo
            ckpt = opt_dir / f"checkpoint-it{it:02d}"
            shutil.copytree(pasta_destino / "src", ckpt)
            relatar(f"  ACEITO: {motivo_ppa}")
            status_it = "aceito"
        else:
            _rollback()
            relatar(f"  ROLLBACK (sem ganho PPA): {motivo_ppa}")
            status_it = "rollback_ppa"

        registro = {
            "iteracao": it,
            "status": status_it,
            "target_files": alvos,
            "strategy": estrategia,
            "rationale": racional,
            "motivo": motivo_ppa,
            "metricas": metricas_novo,
        }
        historico.append(registro)
        _log({"evento": "rodada_otimizacao", **registro})

    segundos = round(time.monotonic() - inicio, 1)
    hist_path = opt_dir / "historico.json"
    rel_md = opt_dir / "relatorio.md"
    payload = {
        "origem": str(pasta_origem),
        "destino": str(pasta_destino),
        "objetivo": objetivo,
        "modelo": cliente.modelo,
        "isa": isa,
        "microarquitetura": microarquitetura,
        "dispositivo": dispositivo,
        "baseline": metricas_baseline,
        "melhor": metricas_best,
        "iteracoes": iteracoes,
        "aceitas": aceitas,
        "chamadas": chamadas,
        "tokens_entrada": tokens_in,
        "tokens_saida": tokens_out,
        "segundos": segundos,
        "historico": historico,
    }
    hist_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    _escrever_relatorio_md(
        rel_md, objetivo=objetivo, modelo=cliente.modelo,
        baseline=metricas_baseline, melhor=metricas_best, historico=historico,
        chamadas=chamadas, tokens_in=tokens_in, tokens_out=tokens_out, segundos=segundos,
    )
    _log({"evento": "fim_otimizacao", "aceitas": aceitas, "baseline": metricas_baseline,
          "melhor": metricas_best, "segundos": segundos})

    return ResultadoOtimizacao(
        pasta=pasta_destino, sessao=sessao, objetivo=objetivo,
        baseline=metricas_baseline, melhor=metricas_best,
        iteracoes_executadas=iteracoes, aceitas=aceitas,
        chamadas=chamadas, tokens_entrada=tokens_in, tokens_saida=tokens_out,
        segundos=segundos, relatorio_md=rel_md, historico_json=hist_path,
        historico=historico,
    )
