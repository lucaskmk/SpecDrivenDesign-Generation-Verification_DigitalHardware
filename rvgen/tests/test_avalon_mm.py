"""Tests for Avalon-MM memory interface profile in rvgen and spec-riscv-test."""
from __future__ import annotations

from pathlib import Path
import pytest

from rvgen import contrato as ct
from spec_riscv_test.contract import validate_top

VALID_AVALON_ENTITY = """
library ieee;
use ieee.std_logic_1164.all;

entity cpu is
    port(
        clk               : in  std_logic;
        rst               : in  std_logic;
        imm_address       : out std_logic_vector(31 downto 0);
        imm_read          : out std_logic;
        imm_byteenable    : out std_logic_vector(3 downto 0);
        imm_waitrequest   : in  std_logic;
        imm_readdata      : in  std_logic_vector(31 downto 0);
        imm_readdatavalid : in  std_logic;
        imm_response      : in  std_logic_vector(1 downto 0);
        dmm_address       : out std_logic_vector(31 downto 0);
        dmm_read          : out std_logic;
        dmm_write         : out std_logic;
        dmm_byteenable    : out std_logic_vector(3 downto 0);
        dmm_writedata     : out std_logic_vector(31 downto 0);
        dmm_waitrequest   : in  std_logic;
        dmm_readdata      : in  std_logic_vector(31 downto 0);
        dmm_readdatavalid : in  std_logic;
        dmm_response      : in  std_logic_vector(1 downto 0)
    );
end cpu;
"""


def test_interfaces_and_validation() -> None:
    assert "legacy" in ct.INTERFACES
    assert "avalon_mm" in ct.INTERFACES
    ct.validar_interface("legacy")
    ct.validar_interface("avalon_mm")
    with pytest.raises(ct.ErroContrato):
        ct.validar_interface("axi4_fake")


def test_texto_do_contrato_avalon_mm_includes_spec() -> None:
    txt_legacy = ct.texto_do_contrato("monociclo", "rv32i")
    assert "Memory Interface Override: Avalon-MM" not in txt_legacy

    txt_avalon = ct.texto_do_contrato("pipeline 5 estagios", "rv32i", interface="avalon_mm")
    assert "Memory Interface Override: Avalon-MM" in txt_avalon
    assert "imm_readdatavalid" in txt_avalon
    assert "dmm_waitrequest" in txt_avalon
    assert "dmm_response" in txt_avalon


def test_verificar_contrato_avalon_mm() -> None:
    assert ct.verificar_contrato({"src/cpu.vhd": VALID_AVALON_ENTITY}, interface="avalon_mm") == []
    broken = VALID_AVALON_ENTITY.replace("dmm_response", "dmm_resp_bad")
    avisos = ct.verificar_contrato({"src/cpu.vhd": broken}, interface="avalon_mm")
    assert any("dmm_response" in msg for _, msg in avisos)


def test_renderizar_cpu_toml_avalon_mm(tmp_path: Path) -> None:
    toml_legacy = ct.renderizar_cpu_toml("demo", tmp_path, "rv32i", ["src/cpu.vhd"])
    assert "[interface]" not in toml_legacy
    assert 'pc = "instr_addr"' in toml_legacy

    toml_avalon = ct.renderizar_cpu_toml("demo", tmp_path, "rv32i", ["src/cpu.vhd"], interface="avalon_mm")
    assert 'memoria = "avalon_mm"' in toml_avalon
    assert 'pc = "imm_address"' in toml_avalon


def test_spec_riscv_test_validate_top_avalon_mm(tmp_path: Path) -> None:
    cpu_dir = tmp_path / "cpu"
    src_dir = cpu_dir / "src"
    src_dir.mkdir(parents=True)
    (src_dir / "cpu.vhd").write_text(VALID_AVALON_ENTITY, encoding="utf-8")

    assert validate_top(cpu_dir, interface="avalon_mm") == src_dir / "cpu.vhd"
    with pytest.raises(ValueError, match="specs/cpu.md"):
        validate_top(cpu_dir, interface="legacy")

    (src_dir / "cpu.vhd").write_text(
        VALID_AVALON_ENTITY.replace("imm_readdatavalid", "imm_rvalid"), encoding="utf-8"
    )
    with pytest.raises(ValueError, match="specs/avalon-mm.md"):
        validate_top(cpu_dir, interface="avalon_mm")
