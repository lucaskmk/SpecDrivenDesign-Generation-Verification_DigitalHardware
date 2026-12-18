#!/usr/bin/env python3
"""Contrato do montador determinístico usado pelos testes Cocotb RV32I."""

from __future__ import annotations

import unittest

from rvgen.riscv_asm import (ErroAssemblyRV32I, _ferramenta, assemble_rv32i, assemble_rv32im,
                             assemble_rv32imb_zicond, assemble_rv32imcb_zicond_zicsr,
                             assemble_rv32imfcb_zicond_zicsr,
                             validar_assembly_rv32i, validar_assembly_rv32im,
                             validar_assembly_rv32imb_zicond,
                             validar_assembly_rv32imcb_zicond_zicsr,
                             validar_assembly_rv32imfcb_zicond_zicsr)


def _binutils_ausente() -> bool:
    try:
        _ferramenta("as"), _ferramenta("objcopy")
    except ErroAssemblyRV32I:
        return True
    return False


# montar de verdade exige o GNU assembler RISC-V; a validacao do texto nao
SEM_BINUTILS = unittest.skipIf(_binutils_ausente(),
                               "binutils RISC-V ausente (riscv64-unknown-elf-as/objcopy)")


class TestAssemblyRV32I(unittest.TestCase):
    @SEM_BINUTILS
    def test_monta_instrucoes_e_resolve_label(self):
        programa = assemble_rv32i("""
            lui x1, 1
            addi x1, x1, -1
            sw x1, 0(x1)
        halt:
            jal x0, halt
        """)
        self.assertEqual(programa, {
            0x00: 0x000010B7,
            0x04: 0xFFF08093,
            0x08: 0x0010A023,
            0x0C: 0x0000006F,
        })

    def test_recusa_pseudoinstrucao_e_diretiva(self):
        with self.assertRaisesRegex(ErroAssemblyRV32I, "instrução RV32I permitida"):
            validar_assembly_rv32i("li x1, 1")
        with self.assertRaisesRegex(ErroAssemblyRV32I, "diretivas"):
            validar_assembly_rv32i(".include \"estranho.s\"")

    def test_recusa_extensao_fora_do_rv32i(self):
        with self.assertRaisesRegex(ErroAssemblyRV32I, "instrução RV32I permitida"):
            validar_assembly_rv32i("mul x1, x2, x3")

    def test_jumps_exigem_labels_para_nao_ambiguidade_endereco_deslocamento(self):
        with self.assertRaisesRegex(ErroAssemblyRV32I, "use um label"):
            validar_assembly_rv32i("jal x1, 8", exigir_labels_controle=True)
        validar_assembly_rv32i("jal x1, -8")
        validar_assembly_rv32i("jal x1, alvo\nalvo: jal x0, alvo",
                               exigir_labels_controle=True)

    @SEM_BINUTILS
    def test_rv32im_adiciona_mas_nao_altera_perfil_rv32i(self):
        with self.assertRaisesRegex(ErroAssemblyRV32I, "RV32I permitida"):
            validar_assembly_rv32i("mul x1, x2, x3")
        validar_assembly_rv32im("mul x1, x2, x3")
        self.assertEqual(assemble_rv32im("mul x1, x2, x3")[0] & 0x7F, 0x33)

    @SEM_BINUTILS
    def test_rv32imb_zicond_monta_m_zba_zbb_zbs_e_zicond(self):
        fonte = """
            mul x1, x2, x3
            sh2add x4, x1, x2
            clz x5, x4
            rev8 x6, x5
            bset x7, x6, x1
            czero.eqz x8, x7, x2
            czero.nez x9, x8, x3
        """
        validar_assembly_rv32imb_zicond(fonte)
        palavras = assemble_rv32imb_zicond(fonte)
        self.assertEqual(len(palavras), 7)
        # REV8 em RV32 deve codificar imm=0x698 (bits 31:20 = 0x698), nao 0x6B8.
        self.assertEqual((palavras[12] >> 20) & 0xFFF, 0x698)

    @SEM_BINUTILS
    def test_rv32imcb_zicond_zicsr_monta_misto_16_e_32_bits_e_csrs(self):
        fonte = """
            c.addi x10, 1
            addi x1, x0, 5
            c.beqz x10, fim
            csrrw x2, mscratch, x1
        fim:
            c.j fim
        """
        validar_assembly_rv32imcb_zicond_zicsr(fonte, exigir_labels_controle=True)
        rom = assemble_rv32imcb_zicond_zicsr(fonte, exigir_labels_controle=True)
        # c.addi (0x0505) em 0x00, addi 32b (0x00500093) em 0x02, c.beqz em 0x06, csrrw em 0x08, c.j (0xa001) em 0x0c
        self.assertEqual(rom[0] & 0xFFFF, 0x0505)
        self.assertEqual(rom[2], 0x00500093)
        self.assertEqual(rom[8] & 0x7F, 0x73)
        self.assertEqual(rom[12] & 0xFFFF, 0xA001)
        with self.assertRaisesRegex(ErroAssemblyRV32I, "use um label"):
            validar_assembly_rv32imcb_zicond_zicsr("c.j 4", exigir_labels_controle=True)

    @SEM_BINUTILS
    def test_rv32imfcb_zicond_zicsr_monta_f_zcf_e_csrs(self):
        fonte = """
            flw f1, 0(x10)
            c.flw f8, 4(x10)
            fmadd.s f2, f1, f8, f3, rne
            fdiv.s f4, f2, f1, rtz
            fsqrt.s f9, f4, dyn
            fclass.s x11, f9
            csrrs x12, fcsr, x0
            c.fsw f9, 8(x10)
        fim:
            c.j fim
        """
        validar_assembly_rv32imfcb_zicond_zicsr(fonte, exigir_labels_controle=True)
        rom = assemble_rv32imfcb_zicond_zicsr(fonte, exigir_labels_controle=True)
        self.assertEqual(rom[0] & 0x7F, 0x07)  # flw
        self.assertEqual(rom[4] & 0x3, 0x0)    # c.flw (quadrante 0, 16 bits)
        self.assertEqual(rom[6] & 0x7F, 0x43)  # fmadd.s
        # Instrução única de 32 bits não deve gerar chave espúria em pc=2
        unica_32 = assemble_rv32imfcb_zicond_zicsr("lui x1, 1")
        self.assertEqual(unica_32, {0: 0x000010B7})
        unica_16 = assemble_rv32imfcb_zicond_zicsr("c.addi x10, 1")
        self.assertEqual(unica_16, {0: 0x00000505})


if __name__ == "__main__":
    unittest.main()
