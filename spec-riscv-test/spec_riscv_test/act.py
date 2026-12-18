"""ACT4 (riscv-arch-test) runner over the same Cocotb virtual ROM/RAM as spec-riscv-test.

Executa ELFs pré-compilados pelo framework ACT4 (auto-verificáveis via `tohost`
e/ou com comparação de assinatura `begin_signature`..`end_signature` contra
arquivos de referência Sail) sem alterar o `spec-riscv-test`.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
from pathlib import Path

from .cli import _errors, _json
from .contract import sources_for, validate_top
from .elf import ElfError, load

_REF_SUFFIXES = (".reference_output", ".sig", ".signature.output", ".ref")


def _safe_label(elf_path: Path, root: Path) -> str:
    """Stable identifier for a discovered ACT4 ELF relative to its root."""
    rel = elf_path.relative_to(root).with_suffix("")
    raw = "__".join(rel.parts)
    return re.sub(r"[^A-Za-z0-9_.-]+", "_", raw).strip("_") or elf_path.stem


def _matches_extension(elf_path: Path, root: Path, extensions: set[str]) -> bool:
    if not extensions:
        return True
    rel_parts = [p.lower() for p in elf_path.relative_to(root).parts]
    stem = elf_path.stem.lower()
    for ext in extensions:
        if ext in rel_parts:
            return True
        if stem.startswith(f"{ext}-") or stem.startswith(f"{ext}_") or f"-{ext}-" in stem:
            return True
        if any(p.startswith(f"rv32{ext}") or p == f"rv32{ext}" for p in rel_parts):
            return True
    return False


def discover_elfs(act_elfs_dir: Path, *, extensions: list[str] | None = None,
                  tests: list[str] | None = None) -> list[Path]:
    """Find compiled ACT4 ELF files under `act_elfs_dir`, sorted deterministically."""
    root = act_elfs_dir.resolve()
    if not root.is_dir():
        return []
    exts = {e.strip().lower() for e in (extensions or []) if e.strip()}
    wanted = {t.strip().lower() for t in (tests or []) if t.strip()}
    found: list[Path] = []
    for path in sorted(root.rglob("*")):
        if not path.is_file():
            continue
        if path.suffix.lower() not in (".elf", ""):
            continue
        if path.suffix == "":
            try:
                if path.read_bytes()[:4] != b"\x7fELF":
                    continue
            except OSError:
                continue
        if not _matches_extension(path, root, exts):
            continue
        if wanted:
            label = _safe_label(path, root).lower()
            stem = path.stem.lower()
            if stem not in wanted and label not in wanted:
                continue
        found.append(path)
    return found


def find_reference_signature(elf_path: Path, root: Path,
                             reference_dir: Path | None = None) -> Path | None:
    """Locate a Sail reference signature matching `elf_path`, if present."""
    candidates: list[Path] = []
    for suf in _REF_SUFFIXES:
        candidates.append(elf_path.with_suffix(suf))
        candidates.append(Path(f"{elf_path}{suf}"))
    if reference_dir is not None:
        rel = elf_path.relative_to(root)
        for suf in _REF_SUFFIXES:
            candidates.append(reference_dir / rel.with_suffix(suf))
            candidates.append(reference_dir / f"{rel}{suf}")
            candidates.append(reference_dir / f"{elf_path.stem}{suf}")
    for cand in candidates:
        if cand.is_file():
            return cand
    return None


def _normalize_sig_lines(path: Path) -> list[str]:
    return [ln.strip().lower() for ln in path.read_text(encoding="utf-8", errors="replace").splitlines()
            if ln.strip()]


def compare_signature(actual: Path, reference: Path) -> tuple[bool, str]:
    """Compare DUT signature dump against Sail reference word-by-word."""
    got = _normalize_sig_lines(actual)
    exp = _normalize_sig_lines(reference)
    if got == exp:
        return True, f"assinatura confere ({len(got)} palavras)"
    for idx, (g, e) in enumerate(zip(got, exp)):
        if g != e:
            return False, (f"divergencia na assinatura na palavra {idx}: "
                           f"observado 0x{g}, esperado 0x{e}")
    return False, f"tamanho da assinatura difere: observado {len(got)} palavras, esperado {len(exp)}"


def _disasm_around(program: Path, pc_hex: str) -> str | None:
    """Best-effort compact disassembly snippet around a failing ACT4 PC."""
    objdump = shutil.which("riscv64-unknown-elf-objdump") or shutil.which("riscv32-unknown-elf-objdump")
    if not objdump:
        return None
    try:
        pc = int(pc_hex, 16)
    except (TypeError, ValueError):
        return None
    start = max(0, pc - 16)
    stop = pc + 24
    try:
        proc = subprocess.run(
            [objdump, "-d", f"--start-address=0x{start:x}", f"--stop-address=0x{stop:x}", str(program)],
            capture_output=True, text=True, timeout=10, check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    if proc.returncode != 0:
        return None
    lines = [ln for ln in proc.stdout.splitlines() if ":" in ln or ln.endswith(">:")]
    return "\n".join(lines[:14]) if lines else None


def _run_one(runner, program: Path, name: str, out: Path, max_cycles: int,
             *, reference: Path | None = None, waves: bool = False,
             full_trace: bool = False) -> dict:
    case_dir = out / name
    case_dir.mkdir(parents=True, exist_ok=True)
    report = case_dir / "report.json"
    log = case_dir / "sim.log"
    config = case_dir / "config.json"
    trace = case_dir / "trace.json"
    vcd = case_dir / "wave.vcd"
    sig = case_dir / "dut.signature"
    _json(config, {
        "elf": str(program),
        "test": name,
        "max_cycles": max_cycles,
        "report": str(report),
        "trace": str(trace) if full_trace else None,
        "signature_out": str(sig),
        "allow_halt_without_tohost": reference is not None,
    })
    env = dict(os.environ)
    project_root = str(Path(__file__).resolve().parent.parent)
    env["PYTHONPATH"] = project_root + (os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")
    try:
        runner.test(hdl_toplevel="cpu", hdl_toplevel_lang="vhdl",
                    test_module="spec_riscv_test.tb_riscv",
                    build_dir=out / "build", test_args=["--std=08"],
                    plusargs=[f"--vcd={vcd}"] if waves else [],
                    extra_env={**env, "SPEC_RISCV_TEST_CONFIG": str(config)},
                    log_file=log)
    except BaseException as error:
        if not report.exists():
            return {"status": "failed", "test": name, "kind": "simulation_error",
                    "message": str(error), "log": str(log)}
    if not report.exists():
        return {"status": "failed", "test": name, "kind": "missing_report",
                "message": "a simulação terminou sem report.json; trate como reprovação",
                "log": str(log)}
    data = json.loads(report.read_text(encoding="utf-8"))
    data["kind"] = "program" if data["status"] == "failed" else "pass"
    data["log"] = str(log)
    if data["status"] == "failed" and isinstance(data.get("act_failure"), dict):
        snippet = _disasm_around(program, str(data["act_failure"].get("pc", "")))
        if snippet:
            data["act_failure"]["disasm"] = snippet
    if reference is not None and data["status"] == "passed":
        if not sig.is_file():
            data["status"] = "failed"
            data["kind"] = "signature_missing"
            data["message"] = "ELF nao exportou assinatura (begin_signature/end_signature ausentes)"
        else:
            ok, msg = compare_signature(sig, reference)
            data["reference_signature"] = str(reference)
            data["signature_check"] = msg
            if not ok:
                data["status"] = "failed"
                data["kind"] = "signature_mismatch"
                data["message"] = msg
    if full_trace and trace.exists():
        data["trace_file"] = str(trace)
    if waves and vcd.exists():
        data["vcd"] = str(vcd)
    return data


def run(args: argparse.Namespace) -> dict:
    cpu = Path(args.cpu).resolve()
    act_elfs = Path(args.act_elfs).resolve()
    out = Path(args.out).resolve()
    ref_dir = Path(args.reference_dir).resolve() if args.reference_dir else None
    report_path = out / "report.json"

    try:
        validate_top(cpu)
        sources = sources_for(cpu)
    except ValueError as error:
        result = {"status": "failed", "kind": "cpu_contract", "message": str(error),
                  "fix": "Ajuste src/cpu.vhd para specs/cpu.md."}
        _json(report_path, result)
        return result

    if not act_elfs.is_dir():
        result = {"status": "failed", "kind": "environment",
                  "message": f"diretorio de ELFs ACT4 nao encontrado: {act_elfs}",
                  "fix": "Compile os ELFs do ACT4 (ver spec-riscv-test/act4/README.md) "
                         "e informe --act-elfs."}
        _json(report_path, result)
        return result

    extensions = ([x.strip() for x in args.extensions.split(",") if x.strip()]
                  if args.extensions else None)
    tests = ([x.strip() for x in args.tests.split(",") if x.strip()]
             if args.tests else None)
    elfs = discover_elfs(act_elfs, extensions=extensions, tests=tests)
    if not elfs:
        result = {"status": "failed", "kind": "selection",
                  "message": f"nenhum ELF ACT4 encontrado em {act_elfs}",
                  "extensions": extensions or [],
                  "fix": "Confira --act-elfs e --extensions."}
        _json(report_path, result)
        return result

    validated: list[tuple[str, Path, Path | None]] = []
    for elf_path in elfs:
        label = _safe_label(elf_path, act_elfs)
        ref = find_reference_signature(elf_path, act_elfs, ref_dir)
        try:
            image = load(elf_path)
        except ElfError as error:
            result = {"status": "failed", "kind": "elf", "test": label, "message": str(error)}
            _json(report_path, result)
            return result
        has_sig = (("begin_signature" in image.symbols and "end_signature" in image.symbols) or
                   ("rvtest_sig_begin" in image.symbols and "rvtest_sig_end" in image.symbols))
        if image.entry != 0 or ("tohost" not in image.symbols and not (ref is not None and has_sig)):
            result = {"status": "failed", "kind": "elf_contract", "test": label,
                      "message": "ELF ACT4 incompativel: entrada deve ser 0 e deve definir "
                                 "`tohost` (ou assinatura com referencia)",
                      "entry": hex(image.entry), "symbols": sorted(image.symbols)[:30]}
            _json(report_path, result)
            return result
        validated.append((label, elf_path, ref))

    try:
        from cocotb_tools.runner import VHDL, get_runner
        runner = get_runner("ghdl")
        runner.build(sources=[VHDL(source) for source in sources], hdl_toplevel="cpu",
                     build_dir=out / "build", always=True, build_args=["--std=08"],
                     log_file=out / "compile.log")
    except BaseException as error:
        compile_log = out / "compile.log"
        text = compile_log.read_text(encoding="utf-8", errors="replace") if compile_log.exists() else str(error)
        result = {"status": "failed", "kind": "vhdl_compile", "message": "GHDL não compilou a CPU",
                  "errors": _errors(text), "log": str(compile_log),
                  "fix": "Corrija primeiro os erros de sintaxe/tipo apontados em errors."}
        _json(report_path, result)
        return result

    outcomes = []
    for label, elf_path, ref in validated:
        outcomes.append(_run_one(runner, elf_path, label, out, args.max_cycles,
                                 reference=ref, waves=args.waves, full_trace=args.full_trace))

    failed = [item for item in outcomes if item["status"] != "passed"]
    result = {
        "status": "passed" if not failed else "failed",
        "suite": "riscv-arch-test act4",
        "extensions": extensions or [],
        "cpu": str(cpu),
        "act_elfs": str(act_elfs),
        "executed": len(outcomes),
        "passed": len(outcomes) - len(failed),
        "failed": len(failed),
        "results": outcomes,
        "next_action": ("A CPU passou todos os programas ACT4 selecionados."
                        if not failed else
                        "Inspecione o primeiro teste ACT4 reprovado; PC, ciclo e assinatura "
                        "estão registrados em results."),
    }
    _json(report_path, result)
    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Executa ELFs do riscv-arch-test (ACT4) numa CPU que segue specs/cpu.md"
    )
    parser.add_argument("--cpu", required=True, help="diretório da CPU, com src/cpu.vhd")
    parser.add_argument("--act-elfs", required=True,
                        help="diretório com os ELFs compilados pelo ACT4")
    parser.add_argument("--out", default="spec-riscv-test/out-act",
                        help="diretório de relatórios")
    parser.add_argument("--extensions", default=None,
                        help="lista CSV de extensões ACT4 para filtrar (ex.: I,M)")
    parser.add_argument("--tests", default=None,
                        help="lista CSV de nomes/stems específicos de ELFs")
    parser.add_argument("--reference-dir", default=None,
                        help="diretório opcional com assinaturas Sail (.reference_output/.sig)")
    parser.add_argument("--max-cycles", type=int, default=100_000,
                        help="limite de ciclos por ELF ACT4 (padrao: 100000)")
    parser.add_argument("--waves", action="store_true",
                        help="grava VCD da execução Cocotb")
    parser.add_argument("--full-trace", action="store_true",
                        help="grava traço público completo por ciclo")
    args = parser.parse_args(argv)
    result = run(args)
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0 if result["status"] == "passed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
