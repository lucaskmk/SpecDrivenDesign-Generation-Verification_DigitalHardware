#!/usr/bin/env python3
"""O contrato fixo da CPU gerada e o `cpu.toml` dela.

Aqui ficam as ISAs aceitas e o contrato determinístico. A ideia central:
tudo o que NAO precisa de IA nao passa por IA. O modelo so escreve VHDL.
O top-level, os nomes que o testbench le por hierarquia e o manifesto sao
fixados aqui -- o mesmo contrato que um aluno recebe em
`entregas/README.md`, com os nomes escolhidos de antemao. Assim o `cpu.toml`
sai sempre certo, e o modelo nao gasta iteracao adivinhando caminho de
observacao.

As interfaces de suporte ainda são lidas para testes isolados de componentes.
"""

from __future__ import annotations

import os
import re
from pathlib import Path, PurePosixPath

from rvverify.memmap import RAM_BASE, RAM_BYTES

from .config import REPO_ROOT

__all__ = [
    "ErroContrato",
    "ISAS",
    "INTERFACES",
    "TOP",
    "FORNECIDOS",
    "FORNECIDOS_DIR",
    "ENTIDADES_RESERVADAS",
    "VAR_SPECS",
    "pasta_specs",
    "pasta_specs_alterada",
    "descrever_pasta_specs",
    "validar_isa",
    "validar_interface",
    "declaracoes_de_entidade",
    "verificar_contrato",
    "interfaces_fornecidas",
    "texto_do_contrato",
    "texto_de_testes",
    "renderizar_cpu_toml",
    "ler_configuracao_cpu",
    "instrucoes_da_isa",
    "arquivos_da_isa",
    "descrever_isa",
    "isa_do_juiz",
    "PROGRAMAS_DO_JUIZ",
]

TOP = "cpu"
ISAS = ("rv32i", "rv32im", "rv32imb_zicond", "rv32imcb_zicond_zicsr", "rv32imfcb_zicond_zicsr", "rv32imafcb_zicond_zicsr")
INTERFACES = ("legacy", "avalon_mm")

FORNECIDOS_DIR = REPO_ROOT / "cpus" / "rv32i_pipeline" / "src"
# Caminhos padrao (specs/ da raiz). O que o rvgen le de fato vem de
# pasta_specs(), que respeita RVGEN_SPECS_DIR.
SPECS_DIR = REPO_ROOT / "specs"
VHDL_SPEC = SPECS_DIR / "vhdl.md"
CPU_SPEC = SPECS_DIR / "cpu.md"
RV32I_SPEC = SPECS_DIR / "riscv-rv32i.md"
RV32M_SPEC = SPECS_DIR / "riscv-rv32m.md"
TESTES_SPEC = SPECS_DIR / "testes.md"
VAR_SPECS = "RVGEN_SPECS_DIR"
_ISA_CPU_RE = re.compile(r"\bRV32I(?:MAFCB_ZICOND_ZICSR|MFCB_ZICOND_ZICSR|MCB_ZICOND_ZICSR|MB_ZICOND|M)?\b", re.IGNORECASE)
_MICROARQUITETURAS_CPU_RE = {
    "monociclo": re.compile(r"\bsingle[- ]cycle\b", re.IGNORECASE),
    "multiciclo": re.compile(r"\bmulticycle\b", re.IGNORECASE),
    "pipeline": re.compile(r"\bpipeline\b", re.IGNORECASE),
}
# Ordem de ANALISE: pacotes antes de quem os usa (a mesma de entregas/_modelo).
FORNECIDOS = (
    "cpu_package.vhd",
    "memory_package.vhd",
    "data_ram.vhd",
    "data_rom.vhd",
    "data_memory.vhd",
    "instruction_memory.vhd",
)
# Nomes que o modelo nao pode reusar: ja existem na biblioteca `work`.
ENTIDADES_RESERVADAS = frozenset({
    "cpu_package", "memory_package", "data_ram", "data_rom",
    "data_memory", "instruction_memory",
})


class ErroContrato(ValueError):
    """ISA ou contrato fora do escopo do validador oficial."""


def validar_isa(isa: str) -> None:
    """Recusa uma ISA que ``spec-riscv-test`` ainda não sabe validar."""
    if isa not in ISAS:
        raise ErroContrato(
            f"ISA {isa!r} nao e julgada pelo spec-riscv-test; aceitas: {', '.join(ISAS)}. "
            f"Outra extensao exige primeiro estender o validador (spec, modelo "
            f"de referencia, montador e casos)."
        )


def validar_interface(interface: str) -> None:
    """Recusa um perfil de barramento de memoria desconhecido."""
    if interface not in INTERFACES:
        raise ErroContrato(
            f"interface {interface!r} desconhecida; aceitas: {', '.join(INTERFACES)}."
        )


def pasta_specs() -> Path:
    """A pasta dos .md que o rvgen le, resolvida a cada chamada.

    ``RVGEN_SPECS_DIR`` (absoluta ou relativa a raiz do repositorio) troca
    ``specs/`` por outra pasta, por exemplo uma iteracao em
    ``iteracoes/it-002/specs``. Sem a variavel, vale ``specs/``. Com a
    variavel apontando para uma pasta que nao existe, levanta ErroContrato.
    """
    valor = os.environ.get(VAR_SPECS, "").strip()
    if not valor:
        return SPECS_DIR
    pasta = Path(valor)
    if not pasta.is_absolute():
        pasta = REPO_ROOT / pasta
    pasta = pasta.resolve()
    if not pasta.is_dir():
        raise ErroContrato(f"{VAR_SPECS}={valor!r}: a pasta {pasta} nao existe "
                           f"(corrija ou remova a variavel para usar specs/)")
    return pasta


def pasta_specs_alterada() -> bool:
    """True quando ``RVGEN_SPECS_DIR`` esta definida (nao vazia)."""
    return bool(os.environ.get(VAR_SPECS, "").strip())


def descrever_pasta_specs() -> str:
    """``pasta_specs()`` relativa a raiz (POSIX) quando estiver dentro dela."""
    pasta = pasta_specs()
    try:
        return pasta.resolve().relative_to(REPO_ROOT.resolve()).as_posix()
    except ValueError:
        return str(pasta)


def _arquivo_spec(nome: str, pasta: Path | None) -> Path:
    return Path(pasta if pasta is not None else pasta_specs()) / nome


def ler_configuracao_cpu(caminho: Path | None = None, *, pasta: Path | None = None) -> dict:
    """Infere ISA e microarquitetura do texto em ``specs/cpu.md``.

    Sem ``caminho``, le o ``cpu.md`` de ``pasta`` (ou de ``pasta_specs()``).
    """
    if caminho is None:
        caminho = _arquivo_spec("cpu.md", pasta)
    try:
        texto = caminho.read_text(encoding="utf-8")
    except OSError as e:
        raise ErroContrato(f"nao foi possivel ler a especificacao da CPU {caminho}: {e}") from e
    # A declaracao e a linha que traz ISA e microarquitetura juntas
    # ("- RV32IM single cycle"). Lida dela, uma mencao solta a "RV32I" no
    # resto do texto nao torna uma CPU RV32IM ambigua. Sem uma linha assim
    # (ou com mais de uma), vale o texto inteiro, como antes.
    declaracoes = [ln for ln in texto.splitlines()
                   if _ISA_CPU_RE.search(ln)
                   and any(p.search(ln) for p in _MICROARQUITETURAS_CPU_RE.values())]
    if len(declaracoes) == 1:
        texto = declaracoes[0]
    isas = {m.group(0).lower() for m in _ISA_CPU_RE.finditer(texto)}
    microarquiteturas = {nome for nome, padrao in _MICROARQUITETURAS_CPU_RE.items()
              if padrao.search(texto)}
    if len(isas) != 1:
        raise ErroContrato(
            f"{caminho}: declare exatamente uma ISA reconhecida "
            "(RV32I, RV32IM, RV32IMB_Zicond, RV32IMCB_Zicond_Zicsr ou RV32IMFCB_Zicond_Zicsr)"
        )
    if len(microarquiteturas) != 1:
        raise ErroContrato(
            f"{caminho}: declare exatamente uma microarquitetura reconhecida "
            "(single cycle, multicycle ou pipeline)"
        )
    isa, microarquitetura = isas.pop(), microarquiteturas.pop()
    validar_isa(isa)
    return {"microarquitetura": microarquitetura, "isa": isa, "descricao": None}


# --------------------------------------------------------------------------
# o que o modelo le
# --------------------------------------------------------------------------

_ENTIDADE_RE = re.compile(r"^[ \t]*entity\s+(\w+)\s+is\b.*?^[ \t]*end\b[^;]*;",
                          re.IGNORECASE | re.MULTILINE | re.DOTALL)


def declaracoes_de_entidade(texto: str) -> list[str]:
    """Os blocos `entity ... end ...;` de um texto VHDL."""
    return [m.group(0).strip() for m in _ENTIDADE_RE.finditer(texto)]


def _sem_comentarios(texto: str) -> str:
    linhas = [ln.rstrip() for ln in texto.splitlines()
              if ln.strip() and not ln.strip().startswith("--")]
    return "\n".join(linhas)


def interfaces_fornecidas(diretorio: Path = FORNECIDOS_DIR) -> str:
    """O pacote de tipos inteiro, as constantes do mapa de memoria e as
    entidades fornecidas -- tudo lido dos arquivos reais."""
    partes = ["-- cpu_package.vhd (types and constants you must use)",
              _sem_comentarios((diretorio / "cpu_package.vhd").read_text(encoding="utf-8"))]
    mem = (diretorio / "memory_package.vhd").read_text(encoding="utf-8")
    constantes = [ln.strip() for ln in mem.splitlines()
                  if re.match(r"\s*constant\s+\w+\s*:\s*integer", ln, re.IGNORECASE)]
    partes += ["-- memory_package.vhd (integer constants of the memory map)",
               "\n".join(constantes)]
    for arquivo in ("instruction_memory.vhd", "data_memory.vhd"):
        texto = (diretorio / arquivo).read_text(encoding="utf-8")
        for decl in declaracoes_de_entidade(texto):
            partes += [f"-- {arquivo}", decl]
    return "\n\n".join(partes)


_RV32I = ("lui auipc jal jalr beq bne blt bge bltu bgeu lb lh lw lbu lhu sb sh sw "
          "addi slti sltiu xori ori andi slli srli srai "
          "add sub sll slt sltu xor srl sra or and")
_RV32M = "mul mulh mulhsu mulhu div divu rem remu"
_RV32B = ("sh1add sh2add sh3add "
          "andn orn xnor min minu max maxu zext.h rol ror "
          "clz ctz cpop sext.b sext.h rori orc.b rev8 "
          "bclr bclri bext bexti binv binvi bset bseti")
_ZICOND = "czero.eqz czero.nez"
_RV32C = ("c.addi4spn c.lw c.sw "
          "c.nop c.addi c.jal c.li c.addi16sp c.lui c.srli c.srai c.andi "
          "c.sub c.xor c.or c.and c.j c.beqz c.bnez "
          "c.slli c.lwsp c.jr c.mv c.ebreak c.jalr c.add c.swsp")
_ZICSR = "csrrw csrrs csrrc csrrwi csrrsi csrrci ecall ebreak mret"
_RV32F = ("flw fsw fmadd.s fmsub.s fnmsub.s fnmadd.s "
          "fadd.s fsub.s fmul.s fdiv.s fsqrt.s "
          "fsgnj.s fsgnjn.s fsgnjx.s fmin.s fmax.s "
          "feq.s flt.s fle.s fcvt.w.s fcvt.wu.s fcvt.s.w fcvt.s.wu "
          "fmv.x.w fmv.w.x fclass.s "
          "c.flw c.fsw c.flwsp c.fswsp")
_RV32A = ("lr.w sc.w amoswap.w amoadd.w amoxor.w amoand.w amoor.w "
          "amomin.w amomax.w amominu.w amomaxu.w")
_LINUX_SYS = "fence fence.i wfi"


def instrucoes_da_isa(isa: str) -> tuple[str, ...]:
    """Mnemônicos que a arquitetura deve documentar e implementar."""
    validar_isa(isa)
    base = tuple(_RV32I.split())
    if isa == "rv32im":
        return base + tuple(_RV32M.split())
    if isa == "rv32imb_zicond":
        return base + tuple(_RV32M.split()) + tuple(_RV32B.split()) + tuple(_ZICOND.split())
    if isa == "rv32imcb_zicond_zicsr":
        return (base + tuple(_RV32M.split()) + tuple(_RV32B.split())
                + tuple(_ZICOND.split()) + tuple(_RV32C.split()) + tuple(_ZICSR.split()))
    if isa == "rv32imfcb_zicond_zicsr":
        return (base + tuple(_RV32M.split()) + tuple(_RV32B.split())
                + tuple(_ZICOND.split()) + tuple(_RV32C.split())
                + tuple(_ZICSR.split()) + tuple(_RV32F.split()))
    if isa == "rv32imafcb_zicond_zicsr":
        return (base + tuple(_RV32M.split()) + tuple(_RV32A.split())
                + tuple(_RV32B.split()) + tuple(_ZICOND.split())
                + tuple(_RV32C.split()) + tuple(_ZICSR.split())
                + tuple(_RV32F.split()) + tuple(_LINUX_SYS.split()))
    return base


# Arquivos de referencia de cada ISA.
_ARQUIVOS_ISA = {
    "rv32i": ("riscv-rv32i.md",),
    "rv32im": ("riscv-rv32i.md", "riscv-rv32m.md"),
    "rv32imb_zicond": ("riscv-rv32i.md", "riscv-rv32m.md", "riscv-rv32b.md", "riscv-zicond.md"),
    "rv32imcb_zicond_zicsr": (
        "riscv-rv32i.md", "riscv-rv32m.md", "riscv-rv32b.md",
        "riscv-zicond.md", "riscv-rv32c.md", "riscv-zicsr.md",
    ),
    "rv32imfcb_zicond_zicsr": (
        "riscv-rv32i.md", "riscv-rv32m.md", "riscv-rv32b.md",
        "riscv-zicond.md", "riscv-rv32c.md", "riscv-zicsr.md", "riscv-rv32f.md",
    ),
    "rv32imafcb_zicond_zicsr": (
        "riscv-rv32i.md", "riscv-rv32m.md", "riscv-rv32a.md", "riscv-rv32b.md",
        "riscv-zicond.md", "riscv-rv32c.md", "riscv-zicsr.md", "riscv-rv32f.md",
        "riscv-linux-nommu.md",
    ),
}
# Programas riscv-tests que o spec-riscv-test roda em cada perfil (--isa);
# conferido contra spec-riscv-test/spec_riscv_test/cli.py nos testes.
PROGRAMAS_DO_JUIZ = {"rv32i": 40, "rv32im": 48, "rv32ima": 58}


def isa_do_juiz(isa: str) -> str:
    """Perfil `--isa` correspondente no spec-riscv-test (rv32i, rv32im ou rv32ima)."""
    validar_isa(isa)
    if isa == "rv32imafcb_zicond_zicsr":
        return "rv32ima"
    return (
        "rv32im"
        if isa in ("rv32im", "rv32imb_zicond", "rv32imcb_zicond_zicsr", "rv32imfcb_zicond_zicsr")
        else "rv32i"
    )


def arquivos_da_isa(isa: str) -> tuple[str, ...]:
    """Os .md de referencia que vao para a IA nesta ISA."""
    validar_isa(isa)
    return _ARQUIVOS_ISA[isa]


def descrever_isa(isa: str) -> str:
    """Uma linha para o terminal: o que a ISA inclui e o que o juiz vai rodar."""
    validar_isa(isa)
    if isa == "rv32imafcb_zicond_zicsr":
        return (f"{isa.upper()} = RV32I + M + A (Zalrsc+Zaamo) + F (IEEE-754) + C (Zca+Zcf) + B + Zicond + Zicsr/M-mode Linux NOMMU "
                f"(156 instrucoes); spec-riscv-test roda {PROGRAMAS_DO_JUIZ[isa_do_juiz(isa)]} "
                f"programas (rv32ui + rv32um + rv32ua)")
    if isa == "rv32imfcb_zicond_zicsr":
        return (f"{isa.upper()} = RV32I + M + F (IEEE-754) + C (Zca+Zcf) + B (Zba, Zbb, Zbs) + Zicond + Zicsr/M-mode "
                f"(142 instrucoes); spec-riscv-test roda {PROGRAMAS_DO_JUIZ[isa_do_juiz(isa)]} "
                f"programas (rv32ui + rv32um) e ACT4 julga I, M, F, Zca, Zcf, Zba, Zbb, Zbs, Zicond e Zicsr")
    if isa == "rv32imcb_zicond_zicsr":
        return (f"{isa.upper()} = RV32I + M + C (Zca) + B (Zba, Zbb, Zbs) + Zicond + Zicsr/M-mode "
                f"(112 instrucoes); spec-riscv-test roda {PROGRAMAS_DO_JUIZ[isa_do_juiz(isa)]} "
                f"programas (rv32ui + rv32um) e ACT4 julga I, M, Zca, Zba, Zbb, Zbs, Zicond e Zicsr")
    if isa == "rv32imb_zicond":
        return (f"{isa.upper()} = RV32I + M + B (Zba, Zbb, Zbs) + Zicond "
                f"(76 instrucoes); spec-riscv-test roda {PROGRAMAS_DO_JUIZ[isa_do_juiz(isa)]} "
                f"programas (rv32ui + rv32um) e ACT4 julga I, M, Zba, Zbb, Zbs e Zicond")
    if isa == "rv32im":
        partes = "RV32I (riscv-rv32i.md) + M (riscv-rv32m.md)"
        suites = "rv32ui + rv32um"
    else:
        partes = "so a base I (riscv-rv32i.md), sem M"
        suites = "rv32ui"
    return (f"{isa.upper()} = {partes}; o juiz roda {PROGRAMAS_DO_JUIZ[isa]} "
            f"programas riscv-tests ({suites})")


def texto_do_contrato(microarquitetura: str, isa: str, pasta: Path | None = None,
                      *, interface: str = "legacy") -> str:
    """O prompt de sistema: o contrato inteiro, em ingles.

    Le cpu.md, vhdl.md e riscv-rv32i.md de ``pasta`` (ou de ``pasta_specs()``);
    carrega tambem as referencias das extensoes declaradas na ISA e, quando
    ``interface="avalon_mm"``, inclui ``avalon-mm.md`` substituindo as portas
    de memoria legadas.
    """
    validar_interface(interface)
    vhdl_spec = _arquivo_spec("vhdl.md", pasta)
    rv32i_spec = _arquivo_spec("riscv-rv32i.md", pasta)
    cpu_spec_arq = _arquivo_spec("cpu.md", pasta)
    referencia_rv32m = ""
    referencia_rv32b = ""
    referencia_zicond = ""
    referencia_rv32c = ""
    referencia_zicsr = ""
    referencia_rv32f = ""
    referencia_rv32a = ""
    referencia_linux = ""
    if isa in ("rv32im", "rv32imb_zicond", "rv32imcb_zicond_zicsr", "rv32imfcb_zicond_zicsr", "rv32imafcb_zicond_zicsr"):
        rv32m_spec = _arquivo_spec("riscv-rv32m.md", pasta)
        try:
            referencia_rv32m = rv32m_spec.read_text(encoding="utf-8").strip()
        except OSError as e:
            raise ErroContrato(
                f"cpu.md declara {isa.upper()}, mas a referencia do M {rv32m_spec} nao pode ser "
                f"lida: {e}") from e
    if isa in ("rv32imb_zicond", "rv32imcb_zicond_zicsr", "rv32imfcb_zicond_zicsr", "rv32imafcb_zicond_zicsr"):
        rv32b_spec = _arquivo_spec("riscv-rv32b.md", pasta)
        zicond_spec = _arquivo_spec("riscv-zicond.md", pasta)
        try:
            referencia_rv32b = rv32b_spec.read_text(encoding="utf-8").strip()
        except OSError as e:
            raise ErroContrato(
                f"cpu.md declara {isa.upper()}, mas a referencia de B {rv32b_spec} nao pode ser "
                f"lida: {e}") from e
        try:
            referencia_zicond = zicond_spec.read_text(encoding="utf-8").strip()
        except OSError as e:
            raise ErroContrato(
                f"cpu.md declara {isa.upper()}, mas a referencia de Zicond {zicond_spec} nao pode ser "
                f"lida: {e}") from e
    if isa in ("rv32imcb_zicond_zicsr", "rv32imfcb_zicond_zicsr", "rv32imafcb_zicond_zicsr"):
        rv32c_spec = _arquivo_spec("riscv-rv32c.md", pasta)
        zicsr_spec = _arquivo_spec("riscv-zicsr.md", pasta)
        try:
            referencia_rv32c = rv32c_spec.read_text(encoding="utf-8").strip()
        except OSError as e:
            raise ErroContrato(
                f"cpu.md declara {isa.upper()}, mas a referencia de C {rv32c_spec} nao pode ser "
                f"lida: {e}") from e
        try:
            referencia_zicsr = zicsr_spec.read_text(encoding="utf-8").strip()
        except OSError as e:
            raise ErroContrato(
                f"cpu.md declara {isa.upper()}, mas a referencia de Zicsr {zicsr_spec} nao pode ser "
                f"lida: {e}") from e
    if isa in ("rv32imfcb_zicond_zicsr", "rv32imafcb_zicond_zicsr"):
        rv32f_spec = _arquivo_spec("riscv-rv32f.md", pasta)
        try:
            referencia_rv32f = rv32f_spec.read_text(encoding="utf-8").strip()
        except OSError as e:
            raise ErroContrato(
                f"cpu.md declara {isa.upper()}, mas a referencia de F {rv32f_spec} nao pode ser "
                f"lida: {e}") from e
    if isa == "rv32imafcb_zicond_zicsr":
        rv32a_spec = _arquivo_spec("riscv-rv32a.md", pasta)
        linux_spec = _arquivo_spec("riscv-linux-nommu.md", pasta)
        try:
            referencia_rv32a = rv32a_spec.read_text(encoding="utf-8").strip()
        except OSError as e:
            raise ErroContrato(
                f"cpu.md declara RV32IMAFCB_Zicond_Zicsr, mas {rv32a_spec} nao pode ser lido: {e}") from e
        try:
            referencia_linux = linux_spec.read_text(encoding="utf-8").strip()
        except OSError as e:
            raise ErroContrato(
                f"cpu.md declara RV32IMAFCB_Zicond_Zicsr, mas {linux_spec} nao pode ser lido: {e}") from e
        extensao = (
            f"RV32M ({_RV32M}), RV32A / Zalrsc+Zaamo ({_RV32A}), RV32F / IEEE-754 + Zcf ({_RV32F}), "
            f"RV32B / Zba+Zbb+Zbs ({_RV32B}), Zicond ({_ZICOND}), RV32C / Zca ({_RV32C}), "
            f"Zicsr + full M-mode Linux NOMMU ({_ZICSR}, {_LINUX_SYS}, interrupts irq_timer/irq_software/irq_external) "
            f"are ALL required. Implement all 156 instructions, 2-cycle MEM-stage AMO state machine, "
            f"LR/SC reservation registers, full M-mode CSR/interrupt/trap handling strictly as specified below. "
            f"The entity `cpu` has no generics."
        )
    elif isa == "rv32imfcb_zicond_zicsr":
        extensao = (
            f"RV32M ({_RV32M}), RV32F / IEEE-754 binary32 + Zcf ({_RV32F}), RV32B / Zba+Zbb+Zbs ({_RV32B}), "
            f"Zicond ({_ZICOND}), RV32C / Zca ({_RV32C}), and Zicsr + M-mode minimal ({_ZICSR}) "
            f"are ALL required. Implement all 142 instructions, the 32x32-bit floating-point register file "
            f"(f0..f31, where f0 is writable), fcsr/frm/fflags CSRs, IALIGN=16, and the minimal M-mode "
            f"CSR/exception contract strictly as specified in the Implementation References below. "
            f"The entity `cpu` has no generics: the ISA is fixed by specs/cpu.md."
        )
    elif isa == "rv32imcb_zicond_zicsr":
        extensao = (
            f"RV32M ({_RV32M}), RV32B / Zba+Zbb+Zbs ({_RV32B}), Zicond ({_ZICOND}), "
            f"RV32C / Zca ({_RV32C}), and Zicsr + M-mode minimal ({_ZICSR}) are ALL required. "
            f"Implement all 112 instructions, IALIGN=16 (pc+2 for 16-bit compressed instructions), "
            f"and the minimal M-mode CSR/exception contract strictly as specified in the Implementation "
            f"References below. The entity `cpu` has no generics: the ISA is fixed by specs/cpu.md."
        )
    elif isa == "rv32imb_zicond":
        extensao = (
            f"RV32M ({_RV32M}), RV32B / Zba+Zbb+Zbs ({_RV32B}), and Zicond ({_ZICOND}) "
            f"are ALL required. Implement all 76 instructions in generated VHDL strictly "
            f"as specified in the Implementation References below. "
            f"The entity `cpu` has no generics: the ISA is fixed by specs/cpu.md."
        )
    elif isa == "rv32im":
        # O comportamento das operacoes (inclusive casos especiais como
        # divisao por zero) vem so de riscv-rv32m.md: uma dica escrita aqui
        # entraria no prompt mesmo com a spec reduzida e contaminaria a
        # ablacao da injecao de conhecimento (docs/artigo.md).
        extensao = (
            f"RV32M ({_RV32M}) is required: decode opcode 0110011 with "
            f"funct7 = 0000001. Implement these operations in generated VHDL "
            f"as specified in the RV32M Implementation Reference below. "
            f"The entity `cpu` has no generics: the ISA is fixed by "
            f"specs/cpu.md, so the CPU always implements the M instructions."
        )
    else:
        extensao = ("RV32M is NOT required, and the entity `cpu` has no "
                     "generics: do not add one.")
    try:
        regras_vhdl = vhdl_spec.read_text(encoding="utf-8").strip()
    except OSError as e:
        raise ErroContrato(f"nao foi possivel ler a especificacao VHDL {vhdl_spec}: {e}") from e
    try:
        referencia_rv32i = rv32i_spec.read_text(encoding="utf-8").strip()
    except OSError as e:
        raise ErroContrato(f"nao foi possivel ler a referencia RV32I {rv32i_spec}: {e}") from e
    try:
        cpu_spec = cpu_spec_arq.read_text(encoding="utf-8").strip()
    except OSError as e:
        raise ErroContrato(f"nao foi possivel ler a especificacao da CPU {cpu_spec_arq}: {e}") from e
    valores = {
        "{{PROVIDED_FILES}}": ", ".join(FORNECIDOS),
        "{{TOP}}": TOP,
        "{{PROVIDED_DECLARATIONS}}": interfaces_fornecidas(),
    }
    for marcador, valor in valores.items():
        cpu_spec = cpu_spec.replace(marcador, valor)
    secoes_ext = ""
    if referencia_rv32m:
        secoes_ext += f"\n# RV32M Implementation Reference\n{referencia_rv32m}\n"
    if referencia_rv32b:
        secoes_ext += f"\n# RV32B (Zba, Zbb, Zbs) Implementation Reference\n{referencia_rv32b}\n"
    if referencia_zicond:
        secoes_ext += f"\n# Zicond Implementation Reference\n{referencia_zicond}\n"
    if referencia_rv32c:
        secoes_ext += f"\n# RV32C (Zca) Implementation Reference\n{referencia_rv32c}\n"
    if referencia_zicsr:
        secoes_ext += f"\n# Zicsr + M-mode Implementation Reference\n{referencia_zicsr}\n"
    if referencia_rv32f:
        secoes_ext += f"\n# RV32F (IEEE 754 binary32) Implementation Reference\n{referencia_rv32f}\n"
    if referencia_rv32a:
        secoes_ext += f"\n# RV32A (Zalrsc + Zaamo) Implementation Reference\n{referencia_rv32a}\n"
    if referencia_linux:
        secoes_ext += f"\n# Linux NOMMU M-Mode System & Interrupts Reference\n{referencia_linux}\n"
    secao_interface = ""
    if interface == "avalon_mm":
        avalon_spec = _arquivo_spec("avalon-mm.md", pasta)
        try:
            texto_avalon = avalon_spec.read_text(encoding="utf-8").strip()
        except OSError as e:
            raise ErroContrato(
                f"interface avalon_mm selecionada, mas {avalon_spec} nao pode ser lido: {e}") from e
        # Replace legacy `entity cpu is ... end cpu;` in cpu_spec so the LLM
        # never sees two conflicting port declarations in the same prompt.
        irq_ports = ""
        if isa == "rv32imafcb_zicond_zicsr":
            irq_ports = (
                "        irq_timer         : in  std_logic := '0';\n"
                "        irq_software      : in  std_logic := '0';\n"
                "        irq_external      : in  std_logic := '0';\n"
            )
        avalon_entity = (
            "entity cpu is\n"
            "    port(\n"
            "        clk               : in  std_logic;\n"
            "        rst               : in  std_logic;\n"
            "        imm_address       : out std_logic_vector(31 downto 0);\n"
            "        imm_read          : out std_logic;\n"
            "        imm_byteenable    : out std_logic_vector(3 downto 0);\n"
            "        imm_waitrequest   : in  std_logic;\n"
            "        imm_readdata      : in  std_logic_vector(31 downto 0);\n"
            "        imm_readdatavalid : in  std_logic;\n"
            "        imm_response      : in  std_logic_vector(1 downto 0);\n"
            "        dmm_address       : out std_logic_vector(31 downto 0);\n"
            "        dmm_read          : out std_logic;\n"
            "        dmm_write         : out std_logic;\n"
            "        dmm_byteenable    : out std_logic_vector(3 downto 0);\n"
            "        dmm_writedata     : out std_logic_vector(31 downto 0);\n"
            "        dmm_waitrequest   : in  std_logic;\n"
            "        dmm_readdata      : in  std_logic_vector(31 downto 0);\n"
            "        dmm_readdatavalid : in  std_logic;\n"
            "        dmm_response      : in  std_logic_vector(1 downto 0)"
            + (";\n" + irq_ports.rstrip(";\n") if irq_ports else "")
            + "\n    );\n"
            "end cpu;"
        )
        cpu_spec = re.sub(
            r"entity\s+cpu\s+is\s*port\s*\(.*?\)\s*;?\s*end\s+(?:entity\s+)?cpu\s*;",
            avalon_entity,
            cpu_spec,
            flags=re.IGNORECASE | re.DOTALL,
        )
        secao_interface = (
            "\n# Memory Interface Override: Avalon-MM\n"
            "This Avalon-MM interface REPLACES the legacy `instr_*` and `data_*` ports "
            "from `specs/cpu.md`; expose ONLY `clk`, `rst`, `imm_*`, and `dmm_*` "
            "(plus any optional IRQ ports defined by the selected CPU spec).\n\n"
            f"{texto_avalon}\n"
        )
    detalhes_derivados = f"""# Requirements derived from the CPU declaration
ISA base: RV32I ({_RV32I}).
{extensao}
Microarchitecture declared in specs/cpu.md: {microarquitetura}.
Memory interface profile: {interface}.
"""
    return f"""You write VHDL for a RISC-V CPU that an automatic conformance suite
    (GHDL + cocotb, the `spec-riscv-test` validator and ACT4) will judge by running
    official real RISC-V programs. Follow this
contract exactly: a CPU that deviates from it cannot be observed and fails.

# CPU Specification
{cpu_spec}

{detalhes_derivados}
{secao_interface}
# RV32I Implementation Reference
{referencia_rv32i}
{secoes_ext}
# Essential VHDL Generation Specification
You MUST follow this specification.
{regras_vhdl}
"""


def texto_de_testes(pasta: Path | None = None) -> str:
    """Regras versionadas para as chamadas que escrevem Cocotb, somente."""
    testes_spec = _arquivo_spec("testes.md", pasta)
    try:
        return testes_spec.read_text(encoding="utf-8").strip()
    except OSError as e:
        raise ErroContrato(f"nao foi possivel ler as regras de teste {testes_spec}: {e}") from e


_PORTAS_CPU = ("clk", "rst", "instr_addr", "instr_data", "data_addr", "data_write",
               "data_width", "data_write_data", "data_read_data")

_PORTAS_CPU_AVALON_MM = (
    "clk", "rst",
    "imm_address", "imm_read", "imm_byteenable",
    "imm_waitrequest", "imm_readdata", "imm_readdatavalid", "imm_response",
    "dmm_address", "dmm_read", "dmm_write", "dmm_byteenable", "dmm_writedata",
    "dmm_waitrequest", "dmm_readdata", "dmm_readdatavalid", "dmm_response",
)

_PORTAS_POR_INTERFACE = {
    "legacy": _PORTAS_CPU,
    "avalon_mm": _PORTAS_CPU_AVALON_MM,
}


def _sem_comentarios_vhdl(texto: str) -> str:
    return "\n".join(ln.split("--", 1)[0] for ln in texto.splitlines())


def _instancias(texto: str) -> dict[str, str]:
    """{rotulo: entidade} das instancias `rotulo : entity work.x` e de componente."""
    out: dict[str, str] = {}
    for m in re.finditer(r"(?im)^\s*(\w+)\s*:\s*entity\s+\w+\.(\w+)", texto):
        out[m.group(1).lower()] = m.group(2).lower()
    for m in re.finditer(r"(?is)(?:^|\n)\s*(\w+)\s*:\s*(\w+)\s+(?:generic|port)\s+map", texto):
        if m.group(2).lower() not in ("entity", "in", "out", "inout", "buffer"):
            out.setdefault(m.group(1).lower(), m.group(2).lower())
    return out


def verificar_contrato(fontes: dict[str, str], *, interface: str = "legacy") -> list[tuple[str, str]]:
    """Divergencias do contrato visiveis no texto das fontes, antes do GHDL.

    Inspecao estatica por expressao regular, que alimenta o laco de correcao:
    aponta o que o GHDL ou o testbench vao reclamar depois -- um rotulo de
    instancia errado so aparece como "caminho de observacao inexistente"
    DEPOIS de compilar, e um acesso hierarquico da um erro de compilacao que
    o modelo local nao soube ler numa execucao real. Devolve (arquivo, aviso
    em ingles, para o prompt).
    E sugestao: nunca muda o veredito, que é só da suíte oficial.
    """
    validar_interface(interface)
    arq_top = f"src/{TOP}.vhd"
    top = _sem_comentarios_vhdl(fontes.get(arq_top, ""))
    avisos: list[tuple[str, str]] = []
    if not re.search(rf"(?i)\bentity\s+{TOP}\s+is\b", top):
        return [(arq_top, f"{arq_top} does not declare `entity {TOP}`.")]
    for porta in _PORTAS_POR_INTERFACE[interface]:
        if not re.search(rf"(?i)\b{porta}\s*:", top):
            avisos.append((arq_top, f"{TOP} must declare the port `{porta}`."))
    return avisos


# --------------------------------------------------------------------------
# o manifesto
# --------------------------------------------------------------------------

def _relativo(alvo: Path, pasta: Path) -> str:
    """Caminho de `alvo` visto de `pasta`, com barras POSIX (vale no Docker)."""
    try:
        rel = os.path.relpath(alvo.resolve(), pasta.resolve())
    except ValueError:                       # outra unidade no Windows
        return alvo.resolve().as_posix()
    return PurePosixPath(*Path(rel).parts).as_posix()


def _toml(valor: object) -> str:
    if isinstance(valor, bool):
        return "true" if valor else "false"
    if isinstance(valor, int):
        return str(valor)
    return '"' + str(valor).replace("\\", "\\\\").replace('"', '\\"') + '"'


def renderizar_cpu_toml(nome: str, pasta: Path, isa: str,
                        arquivos: list[str], *, interface: str = "legacy") -> str:
    """O `cpu.toml` da entrega. Nenhum campo vem do modelo."""
    validar_interface(interface)
    fontes = list(arquivos)
    linhas = [
        "# Manifesto gerado por rvgen: deterministico, a partir do contrato",
        "# fixo em rvgen/contrato.py. Nao foi escrito pelo modelo de",
        "# linguagem; so as fontes em src/ foram.",
        "",
        "[design]",
        f"name = {_toml(nome)}",
        f"top  = {_toml(TOP)}",
        'std  = "08"',
    ]
    if isa == "rv32im":
        linhas.append('rv32m_generic = "RV32M_ENABLE"')
    linhas.append("sources = [")
    linhas += [f"    {_toml(f)}," for f in fontes]
    linhas += [
        "]",
        "",
        "[clock]",
        'signal    = "clk"',
        "period_ns = 10",
        "",
        "[reset]",
        'signal = "rst"',
        'active = "high"',
        "cycles = 3",
        "",
        "[program]",
        'mode         = "virtual"',
        "size_words   = 1024",
        "",
        "[memory]",
        f"ram_base  = {RAM_BASE:#010x}",
        f"ram_bytes = {RAM_BYTES}",
        "",
        "[observe]",
        'ram       = "virtual"',
    ]
    if interface == "avalon_mm":
        linhas += ["", "[interface]", 'memoria = "avalon_mm"', "dados_bits = 32", 'enderecamento = "byte"']
        linhas += ["", "[halt]", 'mode = "fetch_pc"', 'pc = "imm_address"',
                   "stationary = 2", "drain = 2", "", "[metrics]"]
    else:
        linhas += ["", "[halt]", 'mode = "fetch_pc"', 'pc = "instr_addr"',
                   "stationary = 2", "drain = 2", "", "[metrics]"]
    return "\n".join(linhas) + "\n"
