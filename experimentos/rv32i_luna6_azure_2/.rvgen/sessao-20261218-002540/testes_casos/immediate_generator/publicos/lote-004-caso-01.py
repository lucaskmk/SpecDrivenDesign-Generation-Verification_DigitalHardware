import re

import cocotb
from cocotb.triggers import Timer


def assemble_rv32i(source):
    """Assemble the ADDI source used by this test into an RV32I instruction."""
    match = re.fullmatch(
        r"\s*addi\s+x(\d+)\s*,\s*x(\d+)\s*,\s*(-?(?:0[xX][0-9a-fA-F]+|\d+))\s*",
        source,
    )
    if match is None:
        raise ValueError(f"unsupported RV32I source: {source!r}")

    rd = int(match.group(1))
    rs1 = int(match.group(2))
    immediate = int(match.group(3), 0)

    if not 0 <= rd < 32 or not 0 <= rs1 < 32:
        raise ValueError("register index is outside x0 through x31")
    if not -2048 <= immediate <= 2047:
        raise ValueError("ADDI immediate is outside the signed 12-bit range")

    return (
        ((immediate & 0xFFF) << 20)
        | (rs1 << 15)
        | (0x0 << 12)
        | (rd << 7)
        | 0x13
    )


@cocotb.test()
async def test_positive_addi_immediate_routing(dut):
    instruction = assemble_rv32i("addi x5, x6, 1443")
    dut.instr.value = instruction
    await Timer(1, unit="ns")

    expected = 0x000005A3
    observed = int(dut.imm_i.value)
    assert observed == expected, (
        f"expected imm_i=0x{expected:08X}, observed 0x{observed:08X}"
    )
