"""Montagem restrita de estímulos RISC-V para testbenches Cocotb.

A LLM pode descrever assembly, mas nunca deve calcular os campos binários de
uma instrução. Este módulo usa o GNU assembler como autoridade externa e
retorna uma imagem de memória de instruções indexada por PC.
"""

from __future__ import annotations

import re
import shutil
import subprocess
import tempfile
from pathlib import Path


class ErroAssemblyRV32I(ValueError):
    """Assembly não é um programa RV32I mínimo e seguro para um teste."""


_MNEMONICOS_RV32I = {
    "lui", "auipc", "jal", "jalr",
    "beq", "bne", "blt", "bge", "bltu", "bgeu",
    "lb", "lh", "lw", "lbu", "lhu", "sb", "sh", "sw",
    "addi", "slti", "sltiu", "xori", "ori", "andi", "slli", "srli", "srai",
    "add", "sub", "sll", "slt", "sltu", "xor", "srl", "sra", "or", "and",
    "fence", "fence.i", "ecall", "ebreak",
}
_MNEMONICOS_RV32M = {"mul", "mulh", "mulhsu", "mulhu", "div", "divu", "rem", "remu"}
_MNEMONICOS_RV32B = {
    "sh1add", "sh2add", "sh3add",
    "andn", "orn", "xnor", "min", "minu", "max", "maxu", "zext.h", "rol", "ror",
    "clz", "ctz", "cpop", "sext.b", "sext.h", "rori", "orc.b", "rev8",
    "bclr", "bclri", "bext", "bexti", "binv", "binvi", "bset", "bseti",
}
_MNEMONICOS_ZICOND = {"czero.eqz", "czero.nez"}
_MNEMONICOS_RV32C = {
    "c.addi4spn", "c.lw", "c.sw",
    "c.nop", "c.addi", "c.jal", "c.li", "c.addi16sp", "c.lui", "c.srli", "c.srai", "c.andi",
    "c.sub", "c.xor", "c.or", "c.and", "c.j", "c.beqz", "c.bnez",
    "c.slli", "c.lwsp", "c.jr", "c.mv", "c.ebreak", "c.jalr", "c.add", "c.swsp",
}
_MNEMONICOS_ZICSR = {
    "csrrw", "csrrs", "csrrc", "csrrwi", "csrrsi", "csrrci",
    "ecall", "ebreak", "mret", "wfi",
}
_MNEMONICOS_RV32A = {
    "lr.w", "sc.w",
    "amoswap.w", "amoadd.w", "amoxor.w", "amoand.w", "amoor.w",
    "amomin.w", "amomax.w", "amominu.w", "amomaxu.w",
}
_MNEMONICOS_RV32F = {
    "flw", "fsw", "fmadd.s", "fmsub.s", "fnmsub.s", "fnmadd.s",
    "fadd.s", "fsub.s", "fmul.s", "fdiv.s", "fsqrt.s",
    "fsgnj.s", "fsgnjn.s", "fsgnjx.s", "fmin.s", "fmax.s",
    "feq.s", "flt.s", "fle.s", "fcvt.w.s", "fcvt.wu.s", "fcvt.s.w", "fcvt.s.wu",
    "fmv.x.w", "fmv.w.x", "fclass.s",
    "c.flw", "c.fsw", "c.flwsp", "c.fswsp",
}
_MARCH_POR_ISA = {
    "rv32i": "rv32i",
    "rv32im": "rv32im",
    "rv32imb_zicond": "rv32im_zba_zbb_zbs_zicond",
    "rv32imcb_zicond_zicsr": "rv32imc_zba_zbb_zbs_zicond_zicsr",
    "rv32imfcb_zicond_zicsr": "rv32imfc_zba_zbb_zbs_zicond_zicsr",
    "rv32imafcb_zicond_zicsr": "rv32imafc_zba_zbb_zbs_zicond_zicsr_zifencei",
}
_ISAS_COM_RVC = {"rv32imcb_zicond_zicsr", "rv32imfcb_zicond_zicsr", "rv32imafcb_zicond_zicsr"}
_ROTULO = re.compile(r"[A-Za-z_.$][A-Za-z0-9_.$]*:")
_ALVO_NUMERICO = re.compile(r"[-+]?(?:0x[0-9a-fA-F]+|\d+)$")


def _ferramenta(nome: str) -> str:
    for prefixo in ("riscv64-unknown-elf", "riscv32-unknown-elf"):
        if caminho := shutil.which(f"{prefixo}-{nome}"):
            return caminho
    raise ErroAssemblyRV32I(
        "binutils RISC-V ausente: instale riscv64-unknown-elf-as/objcopy "
        "ou use a imagem spechdl-toolchain")


def _mnemonicos_da_isa(isa: str) -> set[str]:
    if isa == "rv32i":
        return _MNEMONICOS_RV32I
    if isa == "rv32im":
        return _MNEMONICOS_RV32I | _MNEMONICOS_RV32M
    if isa == "rv32imb_zicond":
        return _MNEMONICOS_RV32I | _MNEMONICOS_RV32M | _MNEMONICOS_RV32B | _MNEMONICOS_ZICOND
    if isa == "rv32imcb_zicond_zicsr":
        return (_MNEMONICOS_RV32I | _MNEMONICOS_RV32M | _MNEMONICOS_RV32B
                | _MNEMONICOS_ZICOND | _MNEMONICOS_RV32C | _MNEMONICOS_ZICSR)
    if isa == "rv32imfcb_zicond_zicsr":
        return (_MNEMONICOS_RV32I | _MNEMONICOS_RV32M | _MNEMONICOS_RV32B
                | _MNEMONICOS_ZICOND | _MNEMONICOS_RV32C | _MNEMONICOS_ZICSR
                | _MNEMONICOS_RV32F)
    if isa == "rv32imafcb_zicond_zicsr":
        return (_MNEMONICOS_RV32I | _MNEMONICOS_RV32M | _MNEMONICOS_RV32A
                | _MNEMONICOS_RV32B | _MNEMONICOS_ZICOND | _MNEMONICOS_RV32C
                | _MNEMONICOS_ZICSR | _MNEMONICOS_RV32F)
    raise ErroAssemblyRV32I(f"ISA sem capacidade de assembly configurada: {isa}")


def _preparar_fonte_rvc(fonte: str) -> str:
    """Alterna `.option rvc`/`.option norvc` por instrução para preservar larguras exatas.

    Instruções `c.*` montam em 16 bits; mnemônicos de 32 bits não são
    comprimidos silenciosamente pelo GNU assembler.
    """
    linhas_out = [".option norelax", ".text"]
    rvc_ativo = False
    linhas_out.append(".option norvc")
    for bruta in fonte.splitlines():
        sem_com = bruta.split("#", 1)[0].strip()
        if not sem_com:
            continue
        rotulos: list[str] = []
        resto = sem_com
        while (m := _ROTULO.match(resto)):
            rotulos.append(m.group(0))
            resto = resto[m.end():].strip()
        for rot in rotulos:
            linhas_out.append(rot)
        if not resto:
            continue
        mnemonic = resto.split(None, 1)[0].lower()
        quer_rvc = mnemonic.startswith("c.")
        if quer_rvc != rvc_ativo:
            linhas_out.append(".option rvc" if quer_rvc else ".option norvc")
            rvc_ativo = quer_rvc
        linhas_out.append(resto)
    return "\n".join(linhas_out) + "\n"


def validar_assembly_riscv(fonte: str, *, isa: str = "rv32i",
                           exigir_labels_controle: bool = False) -> None:
    """Aceita labels locais e mnemonics reais do perfil RISC-V configurado."""
    mnemonicos = _mnemonicos_da_isa(isa)
    for numero, bruta in enumerate(fonte.splitlines(), 1):
        linha = bruta.split("#", 1)[0].strip()
        if not linha:
            continue
        while (m := _ROTULO.match(linha)):
            linha = linha[m.end():].strip()
        if not linha:
            continue
        if linha.startswith("."):
            raise ErroAssemblyRV32I(f"linha {numero}: diretivas assembly não são permitidas")
        mnemonic = linha.split(None, 1)[0].lower()
        if mnemonic not in mnemonicos:
            raise ErroAssemblyRV32I(
                f"linha {numero}: {mnemonic!r} não é uma instrução {isa.upper()} permitida")
        if exigir_labels_controle and mnemonic in {
            "jal", "beq", "bne", "blt", "bge", "bltu", "bgeu",
            "c.j", "c.jal", "c.beqz", "c.bnez",
        }:
            operandos = [p.strip() for p in linha[len(mnemonic):].split(",")]
            if operandos and _ALVO_NUMERICO.fullmatch(operandos[-1]):
                raise ErroAssemblyRV32I(
                    f"linha {numero}: use um label como alvo de {mnemonic}, não deslocamento numérico")


def assemble_riscv(fonte: str, *, isa: str = "rv32i",
                    exigir_labels_controle: bool = False) -> dict[int, int]:
    """Monta ``fonte`` RV32I e devolve ``{pc: palavra_uint32}``.

    Labels são resolvidos pelo assembler. Diretivas e pseudoinstruções são
    rejeitadas deliberadamente: cada linha não-vazia deve representar uma
    instrução RV32I real, mantendo o programa de teste pequeno e auditável.
    """
    validar_assembly_riscv(fonte, isa=isa, exigir_labels_controle=exigir_labels_controle)
    assembler, objcopy = _ferramenta("as"), _ferramenta("objcopy")
    com_rvc = isa in _ISAS_COM_RVC
    with tempfile.TemporaryDirectory(prefix="rvgen-rv32i-") as temporario:
        raiz = Path(temporario)
        src, obj, binario = raiz / "programa.s", raiz / "programa.o", raiz / "programa.bin"
        if com_rvc:
            src.write_text(_preparar_fonte_rvc(fonte), encoding="utf-8")
        else:
            src.write_text(".option norvc\n.option norelax\n.text\n" + fonte + "\n", encoding="utf-8")
        march = _MARCH_POR_ISA.get(isa, isa)
        try:
            subprocess.run([assembler, f"-march={march}", "-mabi=ilp32", "-o", str(obj), str(src)],
                           check=True, text=True, capture_output=True, timeout=10)
            subprocess.run([objcopy, "-O", "binary", "--only-section=.text", str(obj), str(binario)],
                           check=True, text=True, capture_output=True, timeout=10)
        except subprocess.CalledProcessError as e:
            texto = (e.stderr or e.stdout or "erro desconhecido").strip()
            raise ErroAssemblyRV32I(f"GNU assembler recusou o programa {isa.upper()}: {texto}") from e
        dados = binario.read_bytes()
    if com_rvc:
        if not dados or len(dados) % 2:
            raise ErroAssemblyRV32I(f"programa {isa.upper()} não produziu meias-palavras de 16 bits")
        preenchido = dados + b"\x00\x00"
        rom: dict[int, int] = {}
        pc = 0
        while pc < len(dados):
            rom[pc] = int.from_bytes(preenchido[pc:pc + 4], "little")
            passo = 4 if (dados[pc] & 0x3) == 0x3 else 2
            pc += passo
        return rom
    if not dados or len(dados) % 4:
        raise ErroAssemblyRV32I("programa RV32I não produziu palavras de 32 bits")
    return {pc: int.from_bytes(dados[pc:pc + 4], "little")
            for pc in range(0, len(dados), 4)}


def validar_assembly_rv32i(fonte: str, *, exigir_labels_controle: bool = False) -> None:
    """Compatibilidade para o perfil RV32I."""
    validar_assembly_riscv(fonte, isa="rv32i", exigir_labels_controle=exigir_labels_controle)


def validar_assembly_rv32im(fonte: str, *, exigir_labels_controle: bool = False) -> None:
    """Valida estímulos RV32IM, incluindo a extensão M."""
    validar_assembly_riscv(fonte, isa="rv32im", exigir_labels_controle=exigir_labels_controle)


def assemble_rv32i(fonte: str, *, exigir_labels_controle: bool = False) -> dict[int, int]:
    return assemble_riscv(fonte, isa="rv32i", exigir_labels_controle=exigir_labels_controle)


def assemble_rv32im(fonte: str, *, exigir_labels_controle: bool = False) -> dict[int, int]:
    return assemble_riscv(fonte, isa="rv32im", exigir_labels_controle=exigir_labels_controle)


def validar_assembly_rv32imb_zicond(fonte: str, *, exigir_labels_controle: bool = False) -> None:
    """Valida estímulos RV32IMB_Zicond (I + M + Zba/Zbb/Zbs + Zicond)."""
    validar_assembly_riscv(fonte, isa="rv32imb_zicond", exigir_labels_controle=exigir_labels_controle)


def assemble_rv32imb_zicond(fonte: str, *, exigir_labels_controle: bool = False) -> dict[int, int]:
    return assemble_riscv(fonte, isa="rv32imb_zicond", exigir_labels_controle=exigir_labels_controle)


def validar_assembly_rv32imcb_zicond_zicsr(fonte: str, *, exigir_labels_controle: bool = False) -> None:
    """Valida estímulos RV32IMCB_Zicond_Zicsr (I + M + C/Zca + B + Zicond + Zicsr/M-mode)."""
    validar_assembly_riscv(fonte, isa="rv32imcb_zicond_zicsr",
                           exigir_labels_controle=exigir_labels_controle)


def assemble_rv32imcb_zicond_zicsr(fonte: str, *, exigir_labels_controle: bool = False) -> dict[int, int]:
    return assemble_riscv(fonte, isa="rv32imcb_zicond_zicsr",
                          exigir_labels_controle=exigir_labels_controle)


def validar_assembly_rv32imfcb_zicond_zicsr(fonte: str, *, exigir_labels_controle: bool = False) -> None:
    """Valida estímulos RV32IMFCB_Zicond_Zicsr (I + M + F + C/Zca + B + Zicond + Zicsr/M-mode)."""
    validar_assembly_riscv(fonte, isa="rv32imfcb_zicond_zicsr",
                           exigir_labels_controle=exigir_labels_controle)


def assemble_rv32imfcb_zicond_zicsr(fonte: str, *, exigir_labels_controle: bool = False) -> dict[int, int]:
    return assemble_riscv(fonte, isa="rv32imfcb_zicond_zicsr",
                          exigir_labels_controle=exigir_labels_controle)


def validar_assembly_rv32imafcb_zicond_zicsr(fonte: str, *, exigir_labels_controle: bool = False) -> None:
    """Valida estímulos RV32IMAFCB_Zicond_Zicsr (I + M + A + F + C/Zca + B + Zicond + Zicsr/M+U)."""
    validar_assembly_riscv(fonte, isa="rv32imafcb_zicond_zicsr",
                           exigir_labels_controle=exigir_labels_controle)


def assemble_rv32imafcb_zicond_zicsr(fonte: str, *, exigir_labels_controle: bool = False) -> dict[int, int]:
    return assemble_riscv(fonte, isa="rv32imafcb_zicond_zicsr",
                          exigir_labels_controle=exigir_labels_controle)
