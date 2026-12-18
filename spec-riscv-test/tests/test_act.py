"""Testes unitários do runner ACT4 (`spec_riscv_test.act`), sem GHDL/Cocotb."""
from __future__ import annotations

import argparse
import struct
import tempfile
import unittest
from pathlib import Path

from spec_riscv_test import act


def _fake_elf_bytes(*, entry: int = 0, machine: int = 243) -> bytes:
    """Minimal valid ELF32 header (enough for elf.load() without symbols)."""
    e_ident = b"\x7fELF\x01\x01\x01" + b"\x00" * 9
    return struct.pack(
        "<16sHHIIIIIHHHHHH",
        e_ident, 2, machine, 1, entry, 0, 0, 0, 52, 32, 0, 40, 0, 0,
    )


class TestActRunner(unittest.TestCase):

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def test_discover_elfs_filtra_por_extensao_e_nome(self):
        elfs = self.root / "elfs"
        (elfs / "I").mkdir(parents=True)
        (elfs / "M").mkdir(parents=True)
        (elfs / "I" / "add-01.elf").write_bytes(_fake_elf_bytes())
        (elfs / "I" / "sub-01.elf").write_bytes(_fake_elf_bytes())
        (elfs / "M" / "mul-01.elf").write_bytes(_fake_elf_bytes())
        (elfs / "M" / "notes.txt").write_text("ignorar", encoding="utf-8")

        todos = act.discover_elfs(elfs)
        self.assertEqual([p.name for p in todos], ["add-01.elf", "sub-01.elf", "mul-01.elf"])

        so_m = act.discover_elfs(elfs, extensions=["M"])
        self.assertEqual([p.name for p in so_m], ["mul-01.elf"])

        so_add = act.discover_elfs(elfs, tests=["add-01"])
        self.assertEqual([p.name for p in so_add], ["add-01.elf"])

    def test_find_and_compare_signature(self):
        elfs = self.root / "elfs"
        (elfs / "I").mkdir(parents=True)
        elf = elfs / "I" / "add-01.elf"
        elf.write_bytes(_fake_elf_bytes())
        ref = elfs / "I" / "add-01.reference_output"
        ref.write_text("00000001\nDEADBEEF\n", encoding="utf-8")

        achado = act.find_reference_signature(elf, elfs)
        self.assertEqual(achado, ref)

        igual = self.root / "dut_ok.sig"
        igual.write_text("00000001\ndeadbeef\n", encoding="utf-8")
        ok, msg = act.compare_signature(igual, ref)
        self.assertTrue(ok)
        self.assertIn("2 palavras", msg)

        diferente = self.root / "dut_bad.sig"
        diferente.write_text("00000001\ncafebabe\n", encoding="utf-8")
        ok2, msg2 = act.compare_signature(diferente, ref)
        self.assertFalse(ok2)
        self.assertIn("palavra 1", msg2)

        curta = self.root / "dut_short.sig"
        curta.write_text("00000001\n", encoding="utf-8")
        ok3, msg3 = act.compare_signature(curta, ref)
        self.assertFalse(ok3)
        self.assertIn("tamanho", msg3)

    def test_run_reporta_erro_de_ambiente_quando_diretorio_act_nao_existe(self):
        cpu = self.root / "cpu"
        (cpu / "src").mkdir(parents=True)
        (cpu / "src" / "cpu.vhd").write_text(
            "entity cpu is\n"
            "  port(\n"
            "    clk : in std_logic;\n"
            "    rst : in std_logic;\n"
            "    instr_addr : out std_logic_vector(31 downto 0);\n"
            "    instr_data : in std_logic_vector(31 downto 0);\n"
            "    data_addr : out std_logic_vector(31 downto 0);\n"
            "    data_write : out std_logic;\n"
            "    data_width : out std_logic_vector(1 downto 0);\n"
            "    data_write_data : out std_logic_vector(31 downto 0);\n"
            "    data_read_data : in std_logic_vector(31 downto 0)\n"
            "  );\n"
            "end cpu;\n",
            encoding="utf-8",
        )
        out = self.root / "out"
        args = argparse.Namespace(
            cpu=str(cpu), act_elfs=str(self.root / "nao_existe"),
            out=str(out), extensions=None, tests=None, reference_dir=None,
            max_cycles=1000, waves=False, full_trace=False,
        )
        res = act.run(args)
        self.assertEqual(res["status"], "failed")
        self.assertEqual(res["kind"], "environment")
        self.assertTrue((out / "report.json").is_file())


if __name__ == "__main__":
    unittest.main()
