"""Linha de base: a CPU inteira num pedido so, sem o fluxo do rvgen.

Mesmo contrato, mesmo cliente e mesmo juiz do `rvgen gerar`; sem decomposicao,
revisao, testes nem correcao. Da raiz do repositorio:

    python -m experimentos.linha_de_base.gerar claude-opus-5-6 claude-sonnet-5-6 --rodadas 5

Outra etapa: RVGEN_SPECS_DIR=iteracoes/etapa-5-rv32imfcb/specs e --prefixo v5_. CPU grande pede
CLAUDE_CODE_MAX_OUTPUT_TOKENS=128000, senao a resposta e cortada.
"""

import argparse
import dataclasses
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from rvgen import contrato as ct
from rvgen.config import ler_config
from rvgen.llm import ClienteClaudeCode, ErroLLM, extrair_vhdl

PEDIDO = ("Write the complete CPU described in the contract as ONE self-contained VHDL file, "
          "src/cpu.vhd, with every entity it needs. Reply with only that file in a ```vhdl block.")


def rodar(modelo: str, n: int, prefixo: str = "") -> str:
    pasta = Path(__file__).parent / f"{prefixo}{modelo.replace('claude-', '')}_{n}"
    if (pasta / "resposta.json").exists():
        return f"{pasta.name}: ja existe"
    cpu, cfg = ct.ler_configuracao_cpu(), ler_config()
    cliente = ClienteClaudeCode(modelo, binario=cfg.claude_bin, effort=cfg.claude_effort, timeout=3600)
    try:
        r = cliente.conversar([
            {"role": "system", "content": ct.texto_do_contrato(cpu["microarquitetura"], cpu["isa"])},
            {"role": "user", "content": PEDIDO}])
    except ErroLLM as e:
        # a tentativa que falhou tambem conta: sem registro ela sumiria do denominador
        with open(Path(__file__).parent / "erros.jsonl", "a", encoding="utf-8", newline="\n") as f:
            f.write(json.dumps({"cpu": pasta.name, "erro": str(e)}, ensure_ascii=False) + "\n")
        return f"{pasta.name}: ERRO {e}"
    (pasta / "src").mkdir(parents=True, exist_ok=True)
    vhdl = extrair_vhdl(r.texto)
    if vhdl:
        (pasta / "src" / "cpu.vhd").write_text(vhdl, encoding="utf-8", newline="\n")
    (pasta / "resposta.json").write_text(json.dumps(
        {"effort": cfg.claude_effort, "isa": cpu["isa"], "pedido": PEDIDO, **dataclasses.asdict(r)},
        ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
    return (f"{pasta.name}: vhdl={'sim' if vhdl else 'NAO'} linhas={len((vhdl or '').splitlines())} "
            f"entrada={r.tokens_entrada} saida={r.tokens_saida} {r.segundos}s {r.modelo} {r.motivo_finalizacao}")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("modelos", nargs="+")
    p.add_argument("--rodadas", type=int, default=5)
    p.add_argument("--prefixo", default="")
    a = p.parse_args()
    with ThreadPoolExecutor(4) as fila:
        for linha in fila.map(lambda t: rodar(*t, a.prefixo), [(m, n) for n in range(1, a.rodadas + 1) for m in a.modelos]):
            print(linha, flush=True)
