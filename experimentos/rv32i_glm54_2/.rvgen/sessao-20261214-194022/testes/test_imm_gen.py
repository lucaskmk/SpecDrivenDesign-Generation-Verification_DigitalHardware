"""Minimal smoke test for the imm_gen immediate extractor.

Drives one directed instruction word (0xAA600C80, the non-uniform
distinguishability exemplar from the contract) and checks all five
immediate-format outputs against the expected golden tuple with a single
assertion. The entity is purely combinational and clockless, so the test
only waits for combinational settling after driving the input.
"""

import cocotb
from cocotb.triggers import Timer

EXPECTED = (0xFFFFFAA6, 0xFFFFFAB9, 0xFFFFFAB8, 0xAA600000, 0xFFF002A6)


@cocotb.test()
async def imm_gen_smoke(dut):
    """One input word -> all five immediate views (single golden vector)."""
    dut.instr.value = 0xAA600C80
    await Timer(1, unit="ns")

    observed = (
        int(dut.imm_i.value),
        int(dut.imm_s.value),
        int(dut.imm_b.value),
        int(dut.imm_u.value),
        int(dut.imm_j.value),
    )
    assert observed == EXPECTED, (
        "instr=0xAA600C80: expected (imm_i, imm_s, imm_b, imm_u, imm_j) = ("
        + ", ".join(f"0x{v:08X}" for v in EXPECTED)
        + "), observed ("
        + ", ".join(f"0x{v:08X}" for v in observed)
        + ")"
    )
