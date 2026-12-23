"""Checks the public HDL contract before starting a costly simulation."""
from __future__ import annotations

import re
from pathlib import Path


REQUIRED_PORTS = {
    "clk": "in std_logic",
    "rst": "in std_logic",
    "instr_addr": "out std_logic_vector(31 downto 0)",
    "instr_data": "in std_logic_vector(31 downto 0)",
    "data_addr": "out std_logic_vector(31 downto 0)",
    "data_write": "out std_logic",
    "data_width": "out std_logic_vector(1 downto 0)",
    "data_write_data": "out std_logic_vector(31 downto 0)",
    "data_read_data": "in std_logic_vector(31 downto 0)",
}

AVALON_MM_PORTS = {
    "clk": "in std_logic",
    "rst": "in std_logic",
    "imm_address": "out std_logic_vector(31 downto 0)",
    "imm_read": "out std_logic",
    "imm_byteenable": "out std_logic_vector(3 downto 0)",
    "imm_waitrequest": "in std_logic",
    "imm_readdata": "in std_logic_vector(31 downto 0)",
    "imm_readdatavalid": "in std_logic",
    "imm_response": "in std_logic_vector(1 downto 0)",
    "dmm_address": "out std_logic_vector(31 downto 0)",
    "dmm_read": "out std_logic",
    "dmm_write": "out std_logic",
    "dmm_byteenable": "out std_logic_vector(3 downto 0)",
    "dmm_writedata": "out std_logic_vector(31 downto 0)",
    "dmm_waitrequest": "in std_logic",
    "dmm_readdata": "in std_logic_vector(31 downto 0)",
    "dmm_readdatavalid": "in std_logic",
    "dmm_response": "in std_logic_vector(1 downto 0)",
}

INTERFACE_PORTS = {
    "legacy": REQUIRED_PORTS,
    "avalon_mm": AVALON_MM_PORTS,
}


def sources_for(cpu: Path) -> list[Path]:
    src = cpu / "src"
    sources = sorted(src.glob("*.vhd")) + sorted(src.glob("*.vhdl"))
    if not (src / "cpu.vhd").is_file():
        raise ValueError(f"{cpu}: falta src/cpu.vhd")
    if not sources:
        raise ValueError(f"{cpu}: não há fontes VHDL em src/")
    return sources


def validate_top(cpu: Path, interface: str = "legacy") -> Path:
    if interface not in INTERFACE_PORTS:
        raise ValueError(
            f"interface {interface!r} desconhecida; aceitas: {', '.join(sorted(INTERFACE_PORTS))}"
        )
    expected = INTERFACE_PORTS[interface]
    top = cpu / "src" / "cpu.vhd"
    cleaned = re.sub(r"--.*$", "", top.read_text(encoding="utf-8", errors="replace"), flags=re.M)
    entity = re.search(r"entity\s+cpu\s+is\s*port\s*\((.*?)\)\s*;?\s*end", cleaned,
                       flags=re.I | re.S)
    if not entity:
        raise ValueError(f"{top}: a entidade pública deve ser exatamente `cpu`")
    normal = re.sub(r"\s+", " ", entity.group(1)).lower()
    missing = [f"{name}: {kind}" for name, kind in expected.items()
               if f"{name} : {kind}" not in normal]
    if missing:
        spec_ref = "specs/avalon-mm.md" if interface == "avalon_mm" else "specs/cpu.md"
        raise ValueError(f"{top}: contrato de {spec_ref} incompatível; faltam/alteram: "
                         + ", ".join(missing))
    return top
