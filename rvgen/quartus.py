#!/usr/bin/env python3
"""Integração nativa do Quartus Prime Lite (síntese, Fitter, Timing e Power) para o rvgen."""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

from .config import REPO_ROOT

QUARTUS_BIN_PADRAO = Path("/opt/intelFPGA_lite/25.1std/quartus/bin")
ANALYZE_PY_PADRAO = REPO_ROOT / "docker" / "quartus-lite" / "quartus_analyzer" / "analyze.py"
FAMILIA_PADRAO = "Cyclone V"
DISPOSITIVO_PADRAO = "5CEBA4F23C7"
PERIODO_NS_PADRAO = 20.0  # 50 MHz (referência DE0-CV)


def _quartus_bin() -> Path | None:
    env_bin = os.environ.get("RVGEN_QUARTUS_BIN")
    if env_bin:
        p = Path(env_bin)
        if (p / "quartus_sh").is_file():
            return p
    # Prefere Quartus Prime Lite (gratuito, sem FLEXlm) sobre Standard no PATH.
    if (QUARTUS_BIN_PADRAO / "quartus_sh").is_file():
        return QUARTUS_BIN_PADRAO
    found = shutil.which("quartus_sh")
    if found:
        return Path(found).parent
    return None


def quartus_disponivel() -> tuple[bool, str]:
    qbin = _quartus_bin()
    if qbin is None:
        return False, f"quartus_sh nao encontrado no PATH nem em {QUARTUS_BIN_PADRAO}"
    if not ANALYZE_PY_PADRAO.is_file():
        return False, f"analyze.py ausente em {ANALYZE_PY_PADRAO}"
    return True, f"Quartus nativo em {qbin}"


def parse_erros_quartus(log_texto: str) -> list[dict[str, Any]]:
    """Extrai erros estruturados (etapa, id, mensagem) do compile.log do Quartus."""
    erros: list[dict[str, Any]] = []
    etapa = "Quartus"
    for linha in log_texto.splitlines():
        l = linha.strip()
        if "Running Quartus Prime Analysis & Synthesis" in l:
            etapa = "Analysis & Synthesis"
        elif "Running Quartus Prime Fitter" in l:
            etapa = "Fitter"
        elif "Running Quartus Prime Timing Analyzer" in l:
            etapa = "Timing Analyzer"
        elif "Running Quartus Prime Assembler" in l:
            etapa = "Assembler"
        m = re.match(r"^Error\s*\((\d+)\):\s*(.+)$", l)
        if m:
            erros.append({
                "id": m.group(1),
                "etapa": etapa,
                "mensagem": m.group(2).strip(),
                "detalhe": False,
            })
        else:
            m2 = re.match(r"^Error:\s*(.+)$", l)
            if m2 and not any(e["mensagem"] == m2.group(1).strip() for e in erros):
                erros.append({
                    "id": "",
                    "etapa": etapa,
                    "mensagem": m2.group(1).strip(),
                    "detalhe": False,
                })
    return erros


def parse_recursos_por_entidade(fit_rpt_texto: str) -> list[dict[str, Any]]:
    """Extrai a tabela 'Fitter Resource Utilization by Entity' do padrao.fit.rpt."""
    linhas = fit_rpt_texto.splitlines()
    inicio = None
    for i, ln in enumerate(linhas):
        if "; Fitter Resource Utilization by Entity" in ln:
            inicio = i
            break
    if inicio is None:
        return []

    entidades: list[dict[str, Any]] = []
    # Encontra cabecalho e corpo da tabela
    sep_count = 0
    for ln in linhas[inicio + 1:]:
        s = ln.strip()
        if s.startswith("+---"):
            sep_count += 1
            if sep_count >= 3:
                break
            continue
        if sep_count == 2 and s.startswith(";"):
            cols = [c.strip() for c in s.strip(";").split(";")]
            if len(cols) < 16:
                continue
            hier = cols[0]
            # Extrai valor total e local "(self)" de colunas como "6823.6 (1935.1)"
            def _num(cell: str) -> float:
                m = re.match(r"([\d,.]+)", cell)
                return float(m.group(1).replace(",", "")) if m else 0.0

            def _self_num(cell: str) -> float:
                m = re.search(r"\(([\d,.]+)\)", cell)
                return float(m.group(1).replace(",", "")) if m else _num(cell)

            ent_name = cols[15] if len(cols) > 15 else hier.strip("|")
            entidades.append({
                "hierarchy": hier,
                "entity": ent_name,
                "alms_total": round(_num(cols[1]), 1),
                "alms_self": round(_self_num(cols[1]), 1),
                "aluts_total": int(_num(cols[6])),
                "aluts_self": int(_self_num(cols[6])),
                "registers_total": int(_num(cols[7])),
                "registers_self": int(_self_num(cols[7])),
                "m10k": int(_num(cols[10])),
                "dsp_blocks": int(_num(cols[11])),
            })
    return entidades


def parse_alertas_estruturais(compile_log: str, fmax_log: str = "") -> list[dict[str, str]]:
    """Extrai latches inferidos, clocks derivados e alertas estruturais relevantes para PPA."""
    texto = compile_log + "\n" + fmax_log
    alertas: list[dict[str, str]] = []
    vistos: set[str] = set()
    padroes = (
        ("latch", r"(?:Warning|Info)\s*\((10631|13012|13166|332060)\):\s*(.+)"),
        ("comb_loop", r"(?:Warning|Critical Warning)\s*\((332126)\):\s*(.+)"),
        ("timing_warn", r"Critical Warning\s*\((332148|332012)\):\s*(.+)"),
    )
    for ln in texto.splitlines():
        s = ln.strip()
        for tipo, pat in padroes:
            m = re.search(pat, s)
            if m:
                chave = f"{m.group(1)}:{m.group(2)[:120]}"
                if chave not in vistos:
                    vistos.add(chave)
                    alertas.append({
                        "tipo": tipo,
                        "id": m.group(1),
                        "mensagem": m.group(2).strip(),
                    })
                break
    return alertas[:25]


def extrair_caminhos_criticos_sta(proj_dir: Path, nome: str, *,
                                  qbin: Path | None = None,
                                  npaths: int = 8) -> list[dict[str, Any]]:
    """Executa um script Tcl rapido em quartus_sta para extrair os Top-N caminhos criticos."""
    qbin = qbin or _quartus_bin()
    if qbin is None or not (qbin / "quartus_sta").is_file():
        return []
    proj_dir = Path(proj_dir).resolve()
    if not (proj_dir / "padrao.qsf").is_file():
        return []

    tcl_script = proj_dir / "_rvgen_top_paths.tcl"
    tcl_script.write_text(
        f'project_open "{nome}" -revision padrao\n'
        'create_timing_netlist\n'
        'read_sdc\n'
        'update_timing_netlist\n'
        'set_operating_conditions -model slow -temperature 85 -voltage 1100\n'
        'update_timing_netlist\n'
        f'set paths [get_timing_paths -setup -npaths {int(npaths)} -pairs_only -detail full_path]\n'
        'foreach_in_collection p $paths {\n'
        '    set slk [get_path_info -slack $p]\n'
        '    set src [get_node_info -name [get_path_info -from $p]]\n'
        '    set dst [get_node_info -name [get_path_info -to $p]]\n'
        '    set dd  [get_path_info -data_delay $p]\n'
        '    set lvl [get_path_info -num_logic_levels $p]\n'
        '    set ents {}\n'
        '    catch {\n'
        '        foreach_in_collection pt [get_path_info -arrival_points $p] {\n'
        '            set nm [get_node_info -name [get_point_info -node $pt]]\n'
        '            if {[regexp {([A-Za-z0-9_]+):[A-Za-z0-9_]+\\|} $nm -> en]} {\n'
        '                if {[lsearch -exact $ents $en] < 0} { lappend ents $en }\n'
        '            }\n'
        '        }\n'
        '    }\n'
        '    set ent_str [join $ents ","]\n'
        '    puts "RVGEN_PATH|$slk|$dd|$lvl|$ent_str|$src|$dst"\n'
        '}\n'
        'delete_timing_netlist\n'
        'project_close\n',
        encoding="utf-8",
    )

    env = dict(os.environ)
    env.pop("LM_LICENSE_FILE", None)
    env.pop("ALTERAD_LICENSE_FILE", None)
    env["QUARTUS_ROOTDIR"] = str(qbin.parent)
    env["PATH"] = f"{qbin}:{env.get('PATH', '')}"
    try:
        proc = subprocess.run(
            [str(qbin / "quartus_sta"), "-t", str(tcl_script)],
            cwd=str(proj_dir), env=env, capture_output=True, text=True, timeout=60, check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return []

    caminhos: list[dict[str, Any]] = []
    for ln in proc.stdout.splitlines():
        if not ln.startswith("RVGEN_PATH|"):
            continue
        partes = ln.split("|")
        if len(partes) < 7:
            continue
        def _flt(x: str) -> float | None:
            try:
                return round(float(x), 3)
            except ValueError:
                return None

        caminhos.append({
            "slack_ns": _flt(partes[1]),
            "data_delay_ns": _flt(partes[2]),
            "logic_levels": int(partes[3]) if partes[3].isdigit() else None,
            "entities": [e for e in partes[4].split(",") if e],
            "from_node": partes[5].strip(),
            "to_node": partes[6].strip(),
        })
    return caminhos


def extrair_telemetria_ppa(proj_dir: Path, nome: str, *, qbin: Path | None = None) -> dict[str, Any]:
    """Extrai pacote PPA completo (caminhos criticos STA + recursos por entidade + alertas)."""
    proj_dir = Path(proj_dir).resolve()
    out_dir = proj_dir / "quartus_output_padrao"
    compile_log_p = out_dir / "compilation" / "compile.log"
    fmax_log_p = out_dir / "compilation" / "fmax.log"
    fit_rpt_p = proj_dir / "output_files" / "padrao.fit.rpt"

    comp_txt = compile_log_p.read_text(encoding="utf-8", errors="replace") if compile_log_p.is_file() else ""
    fmax_txt = fmax_log_p.read_text(encoding="utf-8", errors="replace") if fmax_log_p.is_file() else ""
    fit_txt = fit_rpt_p.read_text(encoding="utf-8", errors="replace") if fit_rpt_p.is_file() else ""

    return {
        "critical_paths": extrair_caminhos_criticos_sta(proj_dir, nome, qbin=qbin, npaths=8),
        "resources_by_entity": parse_recursos_por_entidade(fit_txt),
        "structural_warnings": parse_alertas_estruturais(comp_txt, fmax_txt),
    }


def preparar_projeto(pasta_cpu: Path, proj_dir: Path, *, nome: str,
                     familia: str = FAMILIA_PADRAO,
                     dispositivo: str = DISPOSITIVO_PADRAO,
                     periodo_ns: float = PERIODO_NS_PADRAO,
                     jobs: int = 4) -> Path:
    """Cria projeto Quartus isolado com cópia dos arquivos `src/*.vhd`."""
    if proj_dir.exists():
        shutil.rmtree(proj_dir)
    src_dst = proj_dir / "src"
    src_dst.mkdir(parents=True, exist_ok=True)

    fontes = sorted((pasta_cpu / "src").glob("*.vhd"))
    if not fontes:
        raise RuntimeError(f"nenhum arquivo VHDL encontrado em {pasta_cpu / 'src'}")
    copiados: list[str] = []
    for src in fontes:
        shutil.copy2(src, src_dst / src.name)
        copiados.append(src.name)

    sdc_name = f"{nome}.sdc"
    (proj_dir / sdc_name).write_text(
        f"create_clock -name {{clk}} -period {periodo_ns:.3f} [get_ports {{clk}}]\n"
        "derive_clock_uncertainty\n",
        encoding="utf-8",
    )
    comum = [
        f'set_global_assignment -name FAMILY "{familia}"',
        f"set_global_assignment -name DEVICE {dispositivo}",
        "set_global_assignment -name TOP_LEVEL_ENTITY cpu",
        "set_global_assignment -name PROJECT_OUTPUT_DIRECTORY output_files",
        "set_global_assignment -name MIN_CORE_JUNCTION_TEMP 0",
        "set_global_assignment -name MAX_CORE_JUNCTION_TEMP 85",
        "set_global_assignment -name VHDL_INPUT_VERSION VHDL_2008",
        "set_global_assignment -name VHDL_SHOW_LMF_MAPPING_MESSAGES OFF",
        f"set_global_assignment -name NUM_PARALLEL_PROCESSORS {max(1, int(jobs))}",
        *[f"set_global_assignment -name VHDL_FILE src/{f}" for f in copiados],
        f"set_global_assignment -name SDC_FILE {sdc_name}",
    ]
    (proj_dir / "comum.tcl").write_text("\n".join(comum) + "\n", encoding="utf-8")
    (proj_dir / "padrao.qsf").write_text(
        "set_global_assignment -name SOURCE_TCL_SCRIPT_FILE comum.tcl\n",
        encoding="utf-8",
    )
    (proj_dir / f"{nome}.qpf").write_text(
        'QUARTUS_VERSION = "25.1"\n\n# Revisions\n\nPROJECT_REVISION = "padrao"\n',
        encoding="utf-8",
    )
    return proj_dir


def rodar_quartus(pasta_cpu: Path, *, saida_dir: Path,
                  familia: str = FAMILIA_PADRAO,
                  dispositivo: str = DISPOSITIVO_PADRAO,
                  periodo_ns: float = PERIODO_NS_PADRAO,
                  jobs: int = 4,
                  timeout: float = 1800.0) -> dict[str, Any]:
    """Executa compilação completa (Síntese + Fitter + Timing + Power) no Quartus nativo."""
    ok_env, msg_env = quartus_disponivel()
    if not ok_env:
        raise RuntimeError(f"Quartus indisponivel: {msg_env}")
    qbin = _quartus_bin()
    assert qbin is not None

    pasta_cpu = Path(pasta_cpu).resolve()
    saida_dir = Path(saida_dir).resolve()
    saida_dir.mkdir(parents=True, exist_ok=True)
    nome = re.sub(r"[^A-Za-z0-9_]", "_", pasta_cpu.name) or "cpu_proj"
    proj_dir = saida_dir / "projeto"
    out_dir = proj_dir / "quartus_output_padrao"
    preparar_projeto(pasta_cpu, proj_dir, nome=nome, familia=familia,
                     dispositivo=dispositivo, periodo_ns=periodo_ns, jobs=jobs)

    env = dict(os.environ)
    # Quartus Prime Lite nao usa servidor FLEXlm; fixa QUARTUS_ROOTDIR para o Lite.
    env.pop("LM_LICENSE_FILE", None)
    env.pop("ALTERAD_LICENSE_FILE", None)
    env["QUARTUS_ROOTDIR"] = str(qbin.parent)
    env["PATH"] = f"{qbin}:{env.get('PATH', '')}"
    t0 = time.monotonic()
    proc = subprocess.run(
        [
            sys.executable,
            str(ANALYZE_PY_PADRAO),
            "--project", nome,
            "--revision", "padrao",
            "--workdir", str(proj_dir),
            "--output", str(out_dir),
        ],
        env=env,
        capture_output=True,
        text=True,
        timeout=timeout,
    )
    elapsed = round(time.monotonic() - t0, 1)

    summary_path = out_dir / "reports" / "summary.json"
    summary = json.loads(summary_path.read_text(encoding="utf-8")) if summary_path.exists() else {}
    compile_log = out_dir / "compilation" / "compile.log"
    comp_text = compile_log.read_text(encoding="utf-8", errors="replace") if compile_log.exists() else ""
    erros = parse_erros_quartus(comp_text)

    compiles = bool(summary.get("compilation", {}).get("success"))
    fit = summary.get("fit") or {}
    timing = summary.get("timing") or {}
    power = summary.get("power") or {}
    ppa = extrair_telemetria_ppa(proj_dir, nome, qbin=qbin) if compiles else {
        "critical_paths": [],
        "resources_by_entity": [],
        "structural_warnings": parse_alertas_estruturais(comp_text),
    }
    report_path = saida_dir / "report.json"

    resultado: dict[str, Any] = {
        "status": "passed" if compiles else "failed",
        "compiles": compiles,
        "returncode": proc.returncode,
        "elapsed_s": elapsed,
        "family": familia,
        "device": dispositivo,
        "period_ns": periodo_ns,
        "fit": fit or None,
        "timing": timing or None,
        "power": power or None,
        "fmax_mhz": timing.get("fmax_mhz"),
        "worst_setup_slack_ns": timing.get("worst_setup_slack_ns"),
        "alms": fit.get("logic_alms_used"),
        "alms_total": fit.get("logic_alms_total"),
        "alms_percent": fit.get("logic_utilization_percent"),
        "registers": fit.get("registers"),
        "dsp_blocks": fit.get("dsp_blocks_used"),
        "total_mw": power.get("total_mw"),
        "core_dynamic_mw": power.get("core_dynamic_mw"),
        "critical_paths": ppa["critical_paths"],
        "resources_by_entity": ppa["resources_by_entity"],
        "structural_warnings": ppa["structural_warnings"],
        "errors": erros[:15],
        "compile_log": str(compile_log) if compile_log.exists() else None,
        "stderr": proc.stderr[-800:] if proc.stderr else "",
        "report": str(report_path),
    }
    report_path.write_text(json.dumps(resultado, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return resultado
