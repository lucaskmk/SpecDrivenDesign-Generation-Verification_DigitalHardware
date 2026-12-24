"""Julga CPUs com o spec-riscv-test do repositorio, varias ao mesmo tempo.

`--etapa v5` acrescenta aos 48 programas RV32IM os riscv-tests oficiais de F, C,
Zba, Zbb, Zbs e Zicond (91 no total). NAO substitui os 194 do ACT4: aqui nao ha
testes de CSR nem de trap.

    python -m experimentos.linha_de_base.julgar CPU... --etapa rv32i --saida resultado.json
"""

import argparse
import json
import os
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
EXTRAS = {"rv32uf": "rv32imf_zicsr", "rv32uc": "rv32imc_zicsr", "rv32uzba": "rv32im_zba",
          "rv32uzbb": "rv32im_zbb", "rv32uzbs": "rv32im_zbs", "rv32uzicond": "rv32im_zicond"}


def julgar_uma(cpu: str, etapa: str, testes: str, out: str) -> dict:
    sys.path.insert(0, str(RAIZ / "spec-riscv-test"))
    from spec_riscv_test import cli
    if etapa == "v5":
        oficiais = [(s, f.stem) for s in EXTRAS for f in sorted((Path(testes) / "isa" / s).glob("*.S"))]
        # O nome do teste escolhe o programa; `cli` nao distingue a suite, e nao ha nome repetido.
        cli.ISA_PROFILES["v5"] = cli.ISA_PROFILES["rv32im"] + oficiais
        if len(cli.ISA_PROFILES["v5"]) != 91:
            raise SystemExit("riscv-tests incompleto: a etapa v5 precisa de 91 programas")
        original = cli._build_program

        def montar(fonte, raiz, destino, compilador, _isa):
            suite = fonte.parent.name
            if suite not in EXTRAS:
                return original(fonte, raiz, destino, compilador, "rv32im")
            r = subprocess.run(
                [compilador, f"-march={EXTRAS[suite]}", "-mabi=ilp32", "-static", "-nostdlib", "-nostartfiles",
                 f"-I{Path(__file__).parent / 'env'}", f"-I{raiz / 'isa' / 'macros' / 'scalar'}",
                 f"-T{RAIZ / 'spec-riscv-test' / 'link-zero.ld'}", str(fonte), "-o", str(destino)],
                text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
            return r.returncode == 0, r.stdout

        cli._build_program = montar
    return cli.run(argparse.Namespace(cpu=cpu, riscv_tests=testes, out=out, tests=None, isa=etapa,
                                      interface="legacy", max_cycles=20_000, waves=False, full_trace=False))


def em_processo(cpu: Path, etapa: str, testes: str, limite: float) -> dict:
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as out:
        try:
            subprocess.run([sys.executable, "-m", "experimentos.linha_de_base.julgar", "--uma", str(cpu),
                            "--etapa", etapa, "--riscv-tests", testes, "--out", out],
                           cwd=RAIZ, capture_output=True, timeout=limite)
        except subprocess.TimeoutExpired:
            return {"cpu": cpu.name, "status": "failed", "kind": "tempo_esgotado"}
        rel = Path(out) / "report.json"
        if not rel.is_file():
            return {"cpu": cpu.name, "status": "failed", "kind": "sem_relatorio"}
        r = json.loads(rel.read_text(encoding="utf-8"))
        falhas = [i["test"] for i in r.get("results", []) if i["status"] != "passed"]
        return {"cpu": cpu.name, "status": r["status"], "kind": r.get("kind"), "passou": r.get("passed"),
                "total": r.get("executed"), "falhas": falhas, "erros": r.get("errors", [])[:3],
                "mensagem": r.get("message")}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("cpus", nargs="*", type=Path)
    p.add_argument("--etapa", choices=("rv32i", "rv32im", "v5"), default="rv32i")
    p.add_argument("--riscv-tests", default=os.environ.get("RVGEN_RISCV_TESTS"))
    p.add_argument("--saida", type=Path)
    p.add_argument("--processos", type=int, default=4)
    p.add_argument("--limite", type=float, default=1800)
    p.add_argument("--uma", help=argparse.SUPPRESS)
    p.add_argument("--out", help=argparse.SUPPRESS)
    a = p.parse_args()
    if a.uma:
        julgar_uma(a.uma, a.etapa, a.riscv_tests, a.out)
        raise SystemExit
    with ThreadPoolExecutor(a.processos) as fila:
        todos = []
        for r in fila.map(lambda c: em_processo(c.resolve(), a.etapa, a.riscv_tests, a.limite), a.cpus):
            todos.append(r)
            print(f"{r['cpu']}: {r['status']} {r.get('passou')}/{r.get('total')} {r.get('kind') or ''} "
                  f"{' '.join(r.get('falhas') or [])}", flush=True)
    if a.saida:
        a.saida.write_text(json.dumps(todos, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
