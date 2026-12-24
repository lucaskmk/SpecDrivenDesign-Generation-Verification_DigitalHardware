from collections.abc import Mapping

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, RisingEdge, Timer

from rvgen.riscv_asm import assemble_rv32imfcb_zicond_zicsr


def build_compressed_fetch_word():
    """Assemble two legal compressed instructions into one fetch word."""
    units = assemble_rv32imfcb_zicond_zicsr(
        """
        c.addi x10, 1
        c.addi x11, 3
        """
    )
    # A mapping result is not indexed by position: order its values by key
    # (program order).
    if isinstance(units, Mapping):
        units = [units[key] for key in sorted(units)]
    # Accept either one packed 32-bit word or two separate 16-bit parcels.
    if len(units) == 1:
        word = int(units[0])
    else:
        assert len(units) == 2, f"expected 1 word or 2 parcels, got {units}"
        word = (int(units[0]) & 0xFFFF) | ((int(units[1]) & 0xFFFF) << 16)

    word &= 0xFFFFFFFF
    assert (word & 0x3) != 0x3, f"low parcel is not compressed: 0x{word:08X}"
    assert (word >> 16) != 0, f"upper half must be non-zero: 0x{word:08X}"
    return word


@cocotb.test()
async def compressed_advance_moves_pc_by_two(dut):
    """A normal advance on a compressed instruction moves the PC by two."""
    fetch_word = build_compressed_fetch_word()

    dut.rst.value = 1
    dut.stall.value = 0
    dut.redirect.value = 0
    dut.redirect_pc.value = 0xCAFEBAB0
    dut.instr_data.value = fetch_word
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    await RisingEdge(dut.clk)
    await FallingEdge(dut.clk)
    dut.rst.value = 0
    await Timer(1, unit="ns")
    start_pc = int(dut.instr_addr.value)
    assert start_pc == 0x00000000, (
        f"starting PC: expected 0x00000000, observed 0x{start_pc:08X}"
    )

    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    expected_addr = (start_pc + 2) & 0xFFFFFFFF
    observed_addr = int(dut.instr_addr.value)
    assert observed_addr == expected_addr, (
        f"instr_addr: expected 0x{expected_addr:08X}, "
        f"observed 0x{observed_addr:08X}"
    )
    observed_valid = int(dut.id_valid.value)
    assert observed_valid == 1, f"id_valid: expected 1, observed {observed_valid}"
    observed_pc = int(dut.id_pc.value)
    assert observed_pc == start_pc, (
        f"id_pc: expected 0x{start_pc:08X}, observed 0x{observed_pc:08X}"
    )
    observed_raw = int(dut.id_raw.value)
    assert observed_raw == fetch_word, (
        f"id_raw: expected 0x{fetch_word:08X}, observed 0x{observed_raw:08X}"
    )
